#!/usr/bin/env python3
"""Trabajo que hay detrás de los botones "Armar" y "Procesar ZIP" de la página de aprobación. Genérico.

  python3 armar_todo.py armar <carpeta>   planos → imágenes web → fotos → clips por segmento (URL referente) → juez → relleno
  python3 armar_todo.py zip <carpeta>     último ZIP de Flow → harvester (descomprime y anima)

Estado en 05-montaje/estado_armar.json y estado_zip.json; log en logs/armar_<carpeta>.log. Nunca corren dos a la vez.
ARMAR_SIMULAR=1 no ejecuta nada (para probar los botones)."""
import fcntl, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, zipfile
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
SIMULAR = os.environ.get("ARMAR_SIMULAR") == "1"
MEDIA = (".jpg", ".jpeg", ".png", ".webp", ".mp4")


def estado(carpeta, modo, **datos):
    p = carpeta / "05-montaje" / f"estado_{modo}.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


def avisar(mensaje):
    """Notificación de macOS con sonido, para no tener que mirar la página."""
    print("🔔", mensaje, flush=True)
    if not SIMULAR:
        subprocess.run(["osascript", "-e", f'display notification {json.dumps(mensaje, ensure_ascii=False)} with title "Armado del video" sound name "Glass"'],
                       capture_output=True)


def correr(script, *args):
    cmd = [sys.executable, str(RAIZ / script), *map(str, args)]
    print("\n▶", " ".join(cmd), flush=True)
    if SIMULAR:
        return True
    return subprocess.run(cmd, cwd=RAIZ).returncode == 0


def meta(carpeta):
    p = carpeta / "metadata.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _hay_clips(d):
    return any(f for f in d.glob("*.mp4") if not f.name.startswith(("foto_", "source_", "collage_", "buscado_", "medida_")))


LINEA = "Línea de tiempo"
PRUEBA_SEG = 180      # en una prueba solo se usan los primeros 3 minutos del video de referencia


def es_prueba(carpeta):
    """Prueba = el audio de 5 min de la app (_modo_prueba_5min.json), la marca del video, o un audio de menos de 10 min."""
    m = meta(carpeta)
    if m.get("video_prueba") or m.get("prueba_corta") or (carpeta / "_modo_prueba_5min.json").exists():
        return True
    mp3 = next(carpeta.glob("*.mp3"), None)
    if not mp3:
        return False
    try:
        return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)])) < 600
    except Exception:
        return False


def clips_necesarios(carpeta):
    """Prueba corta: cuántos clips de YT piden los huecos del timeline (+ un margen para rechazar y cambiar). None = video normal (cortar todo)."""
    mp3 = next(carpeta.glob("*.mp3"), None)
    tl = carpeta / "05-montaje" / "timeline.json"
    if not mp3 or not tl.exists():
        return None
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)]))
    if not es_prueba(carpeta):
        return None
    import armar_relleno
    segs = json.loads(tl.read_text(encoding="utf-8"))["visual_timeline"]
    huecos = len(armar_relleno.casillas(carpeta, dur, [(s["start_seconds"], s["end_seconds"]) for s in segs]))
    return huecos + max(4, huecos // 4)


def clips_base(carpeta):
    """Corta el video de referencia en clips (el pool de relleno, sobre todo para después del min 15).
    Video normal: se corta entero (variedad). Prueba corta: solo los que piden los huecos. En un video normal el corte
    arranca solo al crear la carpeta (modo «cortar»); si sigue en marcha, este paso espera en el candado y lo encuentra hecho."""
    d = carpeta / "clips"
    if not SIMULAR:
        otra_referencia(carpeta)
        with open(carpeta / ".analisis.lock", "w") as espera:      # si aún se está mirando el video (o aplicando la casilla del filtro), se espera y se encuentra hecho
            fcntl.flock(espera, fcntl.LOCK_EX)
    if _hay_clips(d) or SIMULAR:
        return True
    d.mkdir(exist_ok=True)
    with open(carpeta / ".corte.lock", "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        if _hay_clips(d):
            return True
        n = clips_necesarios(carpeta)
        if n:
            print(f"Prueba corta: los huecos piden unos {n} clips de YT; solo se usan los primeros {PRUEBA_SEG} s del video.", flush=True)
            os.environ["CLIPS_HASTA"] = str(PRUEBA_SEG)
        elif (carpeta / "_proyecto.txt").exists():      # video de la app: el corte se adelantó al elegir la referencia (precorte.py); si sigue en marcha, se espera
            import precorte
            pid, refs = (carpeta / "_proyecto.txt").read_text(encoding="utf-8").strip(), sum(referencias(carpeta), [])
            if refs and precorte.cortar(pid, refs):
                return precorte.traer(carpeta, precorte.carpeta(pid, refs))
        try:
            return _cortar(carpeta, d, n or int(os.environ.get("CLIPS_TOTAL") or CLIPS_TOTAL))
        finally:
            os.environ.pop("CLIPS_MAX", None)
            os.environ.pop("CLIPS_HASTA", None)


CLIPS_TOTAL = 400      # tope de clips de la reserva por video, vengan de 1 o de 2 videos de referencia: más clips = más corte y más análisis


def _cortar(carpeta, d, total):
    locales, urls = referencias(carpeta)
    if not locales and not urls:
        raise RuntimeError("metadata.json no tiene ningún video de referencia")
    por_video = max(1, -(-total // (len(locales) + len(urls))))      # el tope se reparte entre los videos
    os.environ["CLIPS_MAX"] = str(por_video)
    print(f"Reserva de clips: tope {total} en total, {por_video} por cada uno de los {len(locales) + len(urls)} videos", flush=True)
    hechos = []
    if locales:
        import clips
        clips.check_tools()
        for k, mp4 in enumerate(locales, 1):        # cada video con su prefijo y todos barajados juntos
            clips.cut_clips(pathlib.Path(mp4), d, f"ref{k}")
            clips.trim_scene_cuts(d, f"ref{k}")
            hechos.append(clips.rename_sequential(d, f"ref{k}") > 0)
        clips.shuffle_clips(d)
    hechos += [correr("clips.py", u, carpeta) for u in urls]
    if all(hechos):
        (d / "_referencias.json").write_text(json.dumps(sorted(locales + urls), ensure_ascii=False), encoding="utf-8")
    return all(hechos)


def analizar_video(carpeta):
    """Adelanta, mientras se hace el guion, lo que el relleno mira del video de referencia: dónde sale el protagonista, letreros, televisores y lo que
    el usuario escribió en «Filtrar clips que contengan». Si falla, no pasa nada: se mira al armar. El filtro se aplica siempre en «Llenar huecos»."""
    import armar_relleno, letreros, tele_referencia, tramos_protagonista
    with open(carpeta / ".analisis.lock", "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        ref = tramos_protagonista._referencia(carpeta)
        if not ref or not armar_relleno.clips_elegidos(carpeta):
            return
        for mirar in (lambda: tramos_protagonista.filtrados(carpeta), lambda: tramos_protagonista.mirado(carpeta),
                      lambda: letreros.segundos(ref, carpeta), lambda: tele_referencia.segundos(ref, carpeta)):
            try:
                mirar()
            except (Exception, SystemExit) as e:
                print(f"  ⚠ análisis adelantado: {str(e)[:120]}; se hará al armar", flush=True)


def otra_referencia(carpeta):
    """Si los clips que hay se cortaron de otros videos de referencia (se quitó o cambió uno en la página), se apartan a _backup y se cortan de nuevo."""
    import shutil, time
    sello = carpeta / "clips" / "_referencias.json"
    if not sello.exists():
        return False
    locales, urls = referencias(carpeta)
    if json.loads(sello.read_text(encoding="utf-8")) == sorted(locales + urls) or not (locales or urls):
        return False
    dest = carpeta / "_backup" / f"clips_otra_referencia_{time.strftime('%Y%m%d_%H%M%S')}"
    clips = carpeta / "clips"
    mover = [f for f in clips.iterdir() if f.name != "fotos" and not f.name.startswith("foto_")] + list((clips / "fotos").glob("collage_*"))
    for f in [*mover, carpeta / "yt_busqueda", carpeta / "05-montaje" / "clips_en_planos.json"]:
        if f.exists():
            a = dest / f.relative_to(carpeta)
            a.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(a))
    print(f"El video de referencia cambió: los clips anteriores quedaron en {dest.relative_to(carpeta)} y se cortan de nuevo", flush=True)
    return True


def referencias(carpeta):
    """(archivos mp4, URLs) del video: «referencias» (varios) o los campos de siempre."""
    m = meta(carpeta)
    todas = m.get("referencias") or [x for x in (m.get("referencia_mp4"), m.get("referencia_url") or m.get("url_referencia")) if x]
    locales, urls = [], []
    for r in todas:
        if r.startswith("http"):
            urls.append(r)
            continue
        f = pathlib.Path(r) if pathlib.Path(r).is_absolute() else carpeta / r   # relativa: desde la carpeta del video
        if f.exists():
            locales.append(str(f.resolve()))
    return locales, urls


def clips_semanticos(carpeta):
    """Corta de los videos de referencia (archivos de iCloud o URLs) los tramos que piden los huecos, antes del min 15."""
    locales, urls = referencias(carpeta)
    if not locales and not urls:
        raise RuntimeError("metadata.json no tiene ningún video de referencia")
    base = ["--solo-fuentes", "--hasta", "900"]
    if es_prueba(carpeta):
        os.environ["CLIPS_HASTA"] = str(PRUEBA_SEG)      # el segundo proceso hereda el límite: recorta el video a los primeros 3 min
    with tempfile.TemporaryDirectory() as d:
        for mp4 in locales:          # nombre fijo por archivo: la caché de clips_buscados no confunde dos videos
            os.symlink(mp4, pathlib.Path(d) / f"r{hashlib.sha1(mp4.encode()).hexdigest()[:10]}.mp4")
        if locales:
            base += ["--videos-dir", d]
        if urls:
            base += ["--urls", *urls]
        try:
            return correr("clips_buscados.py", carpeta, *base)
        finally:
            os.environ.pop("CLIPS_HASTA", None)


def fotos_animadas(c):
    """Anima las fotos del protagonista SOLO si cambiaron (nombre, tamaño o fecha) desde la última vez; si no, se reusan las ya animadas."""
    fp = c / "fotos_protagonista"
    sello = hashlib.sha1(json.dumps(sorted((f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in fp.iterdir() if f.is_file()), ensure_ascii=False).encode()).hexdigest()
    marca = c / "clips" / "fotos" / "_sello_fotos.json"
    hay = any((c / "clips" / "fotos").glob("foto_[gc]_*.mp4"))
    if hay and marca.exists() and json.loads(marca.read_text(encoding="utf-8")).get("sello") == sello:
        print("  ✓ fotos del protagonista sin cambios: se reusan las ya animadas (no se vuelven a hacer)", flush=True)
        return True
    ok = correr("render_fotos_protagonista_v2.py", c)
    if ok and not SIMULAR:
        marca.parent.mkdir(parents=True, exist_ok=True)
        marca.write_text(json.dumps({"sello": sello}), encoding="utf-8")
    return ok


def vivo(c, modos="armar|todo|zip|flow"):
    """El programa que está armando este video a mano ahora mismo (su número), o None. modos="linea": el que solo hace su línea de tiempo."""
    r = subprocess.run(["pgrep", "-f", f"armar_todo.py ({modos}) {re.escape(str(pathlib.Path(c).resolve()))}$"], capture_output=True, text=True).stdout.split()
    return int(r[0]) if r else None


def lanzar(c, modo="todo"):
    """Arma en un proceso propio: sigue aunque se cierre la página o se reinicie la app."""
    (c / "05-montaje").mkdir(exist_ok=True)
    estado(c, "armar", corriendo=True, paso="Arrancando", hechos=0, total=1, fallos=[])
    log = RAIZ / "logs" / f"armar_{c.name}.log"
    log.parent.mkdir(exist_ok=True)
    with open(log, "w") as salida:
        subprocess.Popen([sys.executable, str(RAIZ / "armar_todo.py"), modo, str(c)], cwd=RAIZ, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)


def detener(c):
    """Para el armado de este video y lo que abrió. Lo que quedó a medias va a _backup; voz, tiempos y guion no se tocan."""
    import signal, time
    pid = vivo(c) or vivo(c, "linea")
    if not pid:
        return False
    hijos = {}
    for l in subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
        a, b = map(int, l.split())
        hijos.setdefault(b, []).append(a)
    todos = [pid]
    for p in todos:
        todos += hijos.get(p, [])
    for senal in (signal.SIGTERM, signal.SIGKILL):
        for p in todos:
            try:
                os.kill(p, senal)
            except ProcessLookupError:
                pass
        time.sleep(1)
    if linea_pendiente(c):
        apartar_linea(c)
    else:      # la línea de tiempo ya estaba: se queda; las imágenes y planos a medias se apartan para no usar archivos cortados
        apartar_generado(c, "armado_detenido")
    estado(c, "armar", corriendo=False, detenido=True, paso="Detenido por ti", hechos=0, total=1, fallos=[])
    return True


def apartar_generado(c, nombre):
    """Lo generado va a _backup. Los clips del video de referencia se quedan si su corte había terminado: volver a cortarlos son 10 minutos."""
    import desde_cero, time
    f = c / "05-montaje" / "estado_armar.json"
    tareas = dict(json.loads(f.read_text(encoding="utf-8")).get("tareas") or []) if f.exists() else {}
    dest = c / "_backup" / f"{nombre}_{time.strftime('%Y%m%d_%H%M%S')}"
    desde_cero.apartar(c, dest)
    if tareas.get("Cortar el video de referencia") == "listo" and (dest / "clips").is_dir():
        for x in list((dest / "clips").iterdir()):
            if x.is_file() and (x.name.startswith("clip_") or x.name in ("clips_sources.json", "_referencias.json")):
                shutil.move(str(x), str(c / "clips" / x.name))
    return dest


REPARTO = "Repartir planos"


def reasignar(c):
    """Reparte otra vez los planos sobre la línea de tiempo que ya existe (timeline_nuevo.reasignar). Los pasos siguientes reusan lo ya hecho."""
    ok = correr("timeline_nuevo.py", c.relative_to(RAIZ), "--reasignar")
    if ok:
        (c / "05-montaje" / ".reasignar").unlink(missing_ok=True)
    return ok


_WEB = {}


def adelantar_web(c):
    """Las fotos web se buscan y revisan desde el principio, a la vez que se corta el video y se hacen los planos."""
    if not SIMULAR:
        _WEB["p"] = subprocess.Popen([sys.executable, str(RAIZ / "agregar_imagenes.py"), str(c), "--adelantar"], cwd=RAIZ)
    return True


def esperar_web():
    """Si el adelanto falló no pasa nada: el paso normal busca lo que falte."""
    if p := _WEB.pop("p", None):
        if p.wait():
            print("  ⚠ el adelanto de fotos web falló: se buscan ahora", flush=True)
    return True


def linea_pendiente(c):
    """¿Falta la línea de tiempo, o quedó a medias?"""
    m = c / "05-montaje"
    return not (m / "timeline.json").exists() or (m / ".linea_a_medias").exists()


def apartar_linea(c):
    """Una línea de tiempo a medias no debe verse como lista: va a _backup. Se quedan los tiempos ya oídos y lo que elegiste (mezcla, estilo)."""
    import time
    m, dest = c / "05-montaje", c / "_backup" / f"linea_a_medias_{time.strftime('%Y%m%d_%H%M%S')}"
    quedan = ("whisper_palabras.json", "mezcla_relleno.json", "sin_estilo", "prueba_cola", "flow.zip", "estado_armar.json", "estado_corte.json", ".armar.lock")
    dest.mkdir(parents=True, exist_ok=True)
    for x in list(m.iterdir()):
        if x.name not in quedan:
            shutil.move(str(x), str(dest / x.name))


def lanzar_linea(c):
    """Al dejar un video en la cola: hace YA su línea de tiempo, en un proceso propio, para saber si lleva imágenes de Flow y tener sus prompts."""
    (c / "05-montaje").mkdir(exist_ok=True)
    with open(RAIZ / "logs" / f"linea_{c.name}.log", "w") as salida:
        subprocess.Popen([sys.executable, str(RAIZ / "armar_todo.py"), "linea", str(c)], cwd=RAIZ, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)


def solo_linea(c):
    """La línea de tiempo y nada más. Si falla no pasa nada: la hace la cola al procesar el video."""
    with open(c / "05-montaje" / ".armar.lock", "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        ok = not linea_pendiente(c) or linea_tiempo(c)
    import cola_noche
    n = cola_noche.pedidas_flow(c) if ok else 0
    avisar(f"⚠ {c.name}: la línea de tiempo no salió; se reintenta al procesar la cola" if not ok else
           f"🖼 {c.name} lleva {n} imágenes de Flow: copia sus prompts en la grilla de la cola" if n else f"✅ {c.name}: sin imágenes de Flow, listo para la cola")
    return ok


def linea_tiempo(c):
    """7.1: decide qué va en cada momento y escribe los prompts. No busca imágenes ni corta clips."""
    if not (c / f"{c.name}.srt").exists():
        raise RuntimeError("faltan los tiempos del audio (.srt): genera la voz en el paso 9")
    import motor_web, reglas_triggers
    arco = str(meta(c).get("arco", "")).split(" ")[0]
    if arco not in motor_web.GENERADORES:
        raise RuntimeError(f"el arco {arco or '(sin elegir)'} no tiene programa de línea de tiempo")
    m = c / "05-montaje"
    m.mkdir(exist_ok=True)
    if (m / ".linea_a_medias").exists():
        apartar_linea(c)
    (m / ".linea_a_medias").touch()
    # un arco con sus triggers de Flow CONFIRMADOS usa el generador nuevo; el resto, el suyo de siempre
    generador = "timeline_nuevo.py" if arco in reglas_triggers.CONFIRMADOS else f"generar_timeline_{motor_web.GENERADORES[arco]}.py"
    if not correr(generador, c.relative_to(RAIZ)) or not (SIMULAR or (m / "timeline.json").exists()):
        apartar_linea(c)
        return False
    correr("mejorar_prompts.py", c.relative_to(RAIZ))      # si fallan las mejoras se sigue con los prompts originales (6b)
    (m / ".linea_a_medias").unlink(missing_ok=True)
    if not SIMULAR:
        import cola_noche
        cola_noche.marcar(c, ("Armar la línea de tiempo",))
    return True


def flow_o_aviso(c):
    """Anima las imágenes de Flow si ya está su ZIP. Si no, no es un fallo: queda anotado que faltan."""
    if sin_flow(c) or flow_listo(c) or SIMULAR:
        return procesar_zip(c) if not SIMULAR else True
    import cola_noche
    ok, mensaje, pedidas, _ = cola_noche.revisar(c)
    if not ok:
        FALTA.update(n=cola_noche.pedidas_flow(c), mensaje=mensaje)
        print("⏸", mensaje, flush=True)
        return True
    os.environ["ARMAR_ZIP"] = str(c / "05-montaje" / "flow.zip")
    return procesar_zip(c)


FALTA = {}      # imágenes de Flow que todavía no están


def revisar_planos(c):
    """Mira cada plano ya hecho y cambia los que salieron mal, ANTES del render (revision_planos.py). Es una ayuda: si falla, el armado sigue."""
    if not correr("revision_planos.py", c, "--corregir"):
        print("  ⚠ no se pudieron revisar los planos; quedan como están")
    return True


REVISAR = "Revisar y corregir planos"


def pasos_armar(c):
    rel = c.relative_to(RAIZ)
    def seguidos(*pasos):  # una tarea de varios pasos, en orden
        return lambda: all([fn() for fn in pasos])

    # Cada elemento es una etapa; las tareas de una misma etapa corren a la vez.
    # Solo una tarea por etapa puede escribir timeline.json.
    def kit(accion):  # el kit es adorno: si falla se avisa y el armado sigue con los planos sin marco
        def paso():
            if not correr("kit_video.py", c, accion):
                print(f"  ⚠ kit visual: falló {accion}; los planos quedan sin marco")
            return True
        return paso
    return ([[(LINEA, lambda: linea_tiempo(c))]] if linea_pendiente(c) else [[(REPARTO, lambda: reasignar(c))]] if (c / "05-montaje" / ".reasignar").exists() else []) + [
        [("Quitar el kit anterior", seguidos(kit("--quitar"), lambda: adelantar_web(c)))],
        [("Fotos del personaje", lambda: (__import__("fotos_personaje").traer_fotos(c) or True) and (not (c / "fotos_protagonista").is_dir() or fotos_animadas(c)))],
        [("Cortar el video de referencia", lambda: clips_base(c))],
        [("Calcular huecos", lambda: correr("armar_relleno.py", c, "--propuesta"))],
        [("Fichas de datos", lambda: correr("fichas_datos.py", "colocar", c))],
        [("Clips de YT", seguidos(lambda: clips_semanticos(c),
                                  lambda: correr("juez_vision.py", c, "--solo-buscados", "--hasta", "900", "--aplicar"))),
         ("Imágenes de la web", seguidos(esperar_web, lambda: correr("agregar_imagenes.py", c, "--materializar"))),
         ("Planos animados", lambda: correr("generar_clips_remotion.py", rel))],
        [("Llenar huecos", lambda: correr("armar_relleno.py", c))],
        [("Kit visual del video", kit("--aplicar"))],
        [(REVISAR, lambda: revisar_planos(c))],
    ]


def buscar_zip():
    """SIEMPRE el ZIP más nuevo de veo-folder-1 o Descargas (no se salta ninguno). Devuelve (zip, imágenes que trae).
    Si el más nuevo no es el de Flow, el conteo no cuadra con la línea de tiempo y quien llama se detiene."""
    if propio := os.environ.get("ARMAR_ZIP"):      # la cola da a cada video su propio ZIP
        z = pathlib.Path(propio)
        return (z, _imagenes(z)) if z.exists() else (None, 0)
    casa = pathlib.Path.home() / "Downloads"
    zips = sorted([*casa.glob("veo-folder-1/*.zip"), *casa.glob("*.zip")], key=lambda p: p.stat().st_mtime, reverse=True)
    return (zips[0], _imagenes(zips[0])) if zips else (None, 0)


def _imagenes(z):
    try:
        return len([n for n in zipfile.ZipFile(z).namelist() if not n.endswith("/") and "__MACOSX" not in n and n.lower().endswith(MEDIA)])
    except zipfile.BadZipFile:
        return 0       # aún descargándose o dañado


def flow_listo(c):
    """¿Cada Flow de la línea de tiempo ya tiene su imagen animada en 03-imagenes? (p. ej. si después varios pasaron a imagen real)"""
    tl0 = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    flows = [s for s in tl0 if s.get("source") == "flow" and s.get("ia_prompt", "").strip()]
    return len(flows) if flows and all(list((c / "03-imagenes").glob(f"flow_{int(s['segment_id']):04d}_*.mp4")) for s in flows) else 0


def sin_flow(c):
    """True si la línea de tiempo no trae ninguna imagen de Flow (el timeline nuevo solo la pide para escenas muy específicas)."""
    tl0 = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    return not any(s.get("source") == "flow" and s.get("ia_prompt", "").strip() for s in tl0)


def procesar_zip(c):
    if sin_flow(c):
        print("Imágenes de Flow: este video NO tiene ninguna en la línea de tiempo; no hay prompts, ni ZIP, ni nada que animar.")
        return True
    ya = flow_listo(c)
    if ya:
        print(f"Imágenes de Flow: las {ya} ya están animadas; no hace falta otro ZIP.")
        return True
    z, n = buscar_zip()
    if not z:
        raise RuntimeError("no encontré ningún ZIP en Descargas")
    tl = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    pedidas = sum(1 for s in tl if s.get("source") == "flow" and s.get("ia_prompt", "").strip())
    if n != pedidas:
        cuando = __import__("datetime").datetime.fromtimestamp(z.stat().st_mtime).strftime("%d/%m %H:%M")
        raise RuntimeError(f"El último ZIP ({z.name}, {cuando}) trae {n} imágenes y la línea de tiempo pide {pedidas}. No lo proceso: descarga el ZIP de Flow de este video.")
    copia = pathlib.Path(tempfile.gettempdir()) / f"{c.name}_flow.zip"  # sin espacios: el harvester los rompe
    if not SIMULAR:
        shutil.copy(z, copia)
    ok = correr("harvester_timeline.py", c.relative_to(RAIZ), "--canal", __import__('nombres').nicho(c), "--zip", copia)
    if ok and not SIMULAR:
        try:      # la card del dashboard ya muestra la imagen en su marco, igual que saldrá en el render
            __import__("enmarcar_flow").enmarcar_flow_cards(c)
        except Exception as e:
            print(f"  ⚠ marco de Flow: {str(e)[:100]}")
    return ok


def main(modo, carpeta):
    c = pathlib.Path(carpeta).resolve()
    # «todo» (botón Aprobar y armar) = una sola lista: los pasos de armar y, al final, las imágenes de Flow; el estado va en estado_armar.json
    if modo == "todo":
        etapas = pasos_armar(c) + [[("Imágenes de Flow (ZIP)", lambda: flow_o_aviso(c))]]
        modo = "armar"
    elif modo == "flow":      # ya estaba todo armado: solo faltaban las imágenes de Flow
        etapas, modo = [[("Imágenes de Flow (ZIP)", lambda: flow_o_aviso(c))]], "armar"
    else:
        etapas = pasos_armar(c) if modo == "armar" else [[("Descomprimir y animar el ZIP", lambda: procesar_zip(c))]]
    total = sum(map(len, etapas))
    (c / "05-montaje").mkdir(exist_ok=True)
    estado(c, modo, corriendo=True, paso="Esperando turno", hechos=0, total=total, fallos=[])
    with open(c / "05-montaje" / ".armar.lock", "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        fallos, activos, hechos, cerrojo = [], [], [], threading.Lock()
        tiempos, reloj = {}, __import__("time").time      # paso -> [empezó, terminó]: la página muestra cuánto duró cada uno

        nombres = [n for etapa in etapas for n, _ in etapa]

        def tareas():
            mal = {f.split(":")[0] for f in fallos}
            return [[n, "falló" if n in mal else "listo" if n in hechos else "corriendo" if n in activos else "espera"] for n in nombres]

        def anotar():
            estado(c, modo, corriendo=True, paso=" + ".join(activos), hechos=len(hechos), total=total, fallos=fallos, tareas=tareas(), tiempos=tiempos)

        def una(tarea):
            nombre, fn = tarea
            with cerrojo:
                tiempos[nombre] = [reloj()]; activos.append(nombre); anotar()
            try:
                if not fn():
                    fallos.append(f"{nombre}: falló (ver log)")
            except Exception as e:
                fallos.append(f"{nombre}: {str(e)[:200]}")
                print("⚠", fallos[-1], flush=True)
            with cerrojo:
                tiempos[nombre].append(reloj()); activos.remove(nombre); hechos.append(nombre); anotar()
            avisar(f"{'⚠ Falló' if any(f.startswith(nombre + ':') for f in fallos) else '✅ Listo'}: {nombre} ({len(hechos)}/{total})")

        for etapa in etapas:
            with ThreadPoolExecutor(len(etapa)) as ex:
                list(ex.map(una, etapa))
            if etapa[0][0] == LINEA and fallos:      # sin línea de tiempo no hay nada que armar
                break
        if not SIMULAR:     # cada paso se marca si SU tarea salió bien: un fallo suelto no bloquea el render
            import cola_noche
            bien = {n for n in hechos if not any(f.startswith(n + ":") for f in fallos)}
            if modo == "armar":
                pasos = [("Aprobar la línea de tiempo", {LINEA} & set(nombres)), ("Fotos de tu carpeta", {"Fotos del personaje"}),
                         ("Imágenes web según el audio", {"Calcular huecos", "Imágenes de la web"}),
                         ("Cortar el video referente", {"Cortar el video de referencia", "Clips de YT"}), ("Fichas de datos del guion", {"Fichas de datos"})]
                cola_noche.marcar(c, tuple(p for p, necesita in pasos if necesita <= bien) + (("Imágenes de Flow",) if "Imágenes de Flow (ZIP)" in bien and not FALTA else ()))
            elif not fallos:
                cola_noche.marcar(c, ("Imágenes de Flow",))
        estado(c, modo, corriendo=False, paso="Terminado", hechos=len(hechos), total=total, fallos=fallos, tareas=tareas(), tiempos=tiempos, falta_flow=FALTA.get("n", 0))
        avisar(f"Terminado todo, con {len(fallos)} fallo(s). Mira la página." if fallos else f"Todo armado menos las {FALTA['n']} imágenes de Flow: descarga el ZIP y pulsa «Procesar ZIP»." if FALTA else
               "🎉 Todo armado. Abre el dashboard, revisa y renderiza.")
        if not fallos and not FALTA and not SIMULAR and os.environ.get("RELLENO_SEMANTICO") != "1":    # a mano (no la cola nocturna): se abre el dashboard solo, en Brave
            try:
                url = f"http://localhost:5001/aprobar/{c.relative_to(RAIZ)}/"
                import urllib.request
                urllib.request.urlopen("http://localhost:5001/", timeout=3)           # solo si el dashboard está encendido
                subprocess.Popen(["open", "-a", "Brave Browser", url])
            except Exception as e:
                print(f"  (no abrí el dashboard solo: {str(e)[:60]}; ábrelo con el botón)")


if __name__ == "__main__":
    import os, shutil, subprocess   # que el Mac no entre en reposo mientras trabaja
    if shutil.which("caffeinate"):
        __import__("despierto").mantener()
    if sys.argv[1] == "cortar":      # en segundo plano desde que se crea la carpeta (videos normales): corta el video de referencia mientras se hace el guion
        _c = pathlib.Path(sys.argv[2]).resolve()
        (_c / "05-montaje").mkdir(exist_ok=True)
        estado(_c, "corte", corriendo=True, paso="Cortando el video de referencia")
        _ok = False
        try:
            _ok = clips_base(_c)
            if _ok:
                estado(_c, "corte", corriendo=True, paso="Mirando qué sale en el video de referencia")
                analizar_video(_c)
            if _ok and (RAIZ / ".venv_clip").exists() and (os.environ.get("RELLENO_SEMANTICO") == "1" or meta(_c).get("relleno_semantico") is True):     # también deja listo el análisis de los clips (lo que más tarda en «Calcular huecos»)
                estado(_c, "corte", corriendo=True, paso="Analizando los clips")
                subprocess.run([str(RAIZ / ".venv_clip" / "bin" / "python"), str(RAIZ / "clip_semantico.py"), "indexar", str(_c)], cwd=RAIZ)
        finally:
            estado(_c, "corte", corriendo=False, paso="Terminado" if _ok else "Falló (se reintenta al armar)", ok=bool(_ok))
        sys.exit(0 if _ok else 1)
    if sys.argv[1] == "analizar":      # el usuario guardó la casilla «Filtrar clips que contengan»
        analizar_video(pathlib.Path(sys.argv[2]).resolve())
        sys.exit(0)
    if sys.argv[1] == "linea":
        sys.exit(0 if solo_linea(pathlib.Path(sys.argv[2]).resolve()) else 1)
    main(sys.argv[1], sys.argv[2])     # todo = botón «Aprobar y armar»: armar + imágenes de Flow en una sola lista

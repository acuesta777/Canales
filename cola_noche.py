#!/usr/bin/env python3
"""cola_noche.py — Deja videos aprobados y los hace seguidos cuando tú digas (gym, noche): armar (planos, imágenes, clips) →
ZIP de Flow → render (guarda también el proyecto de CapCut). Tú revisas el dashboard al volver.
  python3 cola_noche.py anadir <carpeta>   (o el botón «🌙 Dejar en cola» de la página de aprobación)
  python3 cola_noche.py correr             (o el botón de http://localhost:5097/cola)
  python3 cola_noche.py ver
No se salta el check list ni las aprobaciones: si algo lo frena, ese video queda «falló» con el motivo y sigue el siguiente."""
import fcntl, json, os, pathlib, re, shutil, subprocess, sys, time, zipfile

import armar_todo

RAIZ = pathlib.Path(__file__).resolve().parent
COLA = RAIZ / "config" / "cola_noche.json"
# pasos que la propia cola ejecuta: se marcan solo después de que salieron bien
DE_ARMAR = ("Fotos de tu carpeta", "Imágenes web según el audio", "Cortar el video referente", "Fichas de datos del guion")


def leer():
    if not COLA.exists():
        return []
    try:
        return json.loads(COLA.read_text(encoding="utf-8"))
    except ValueError:      # archivo dañado: se aparta (no se borra) y la cola arranca vacía
        COLA.replace(COLA.with_name(f"cola_noche.danado-{int(time.time())}.json"))
        return []


def guardar(cola):
    COLA.parent.mkdir(parents=True, exist_ok=True)
    tmp = COLA.with_suffix(".tmp")
    tmp.write_text(json.dumps(cola, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, COLA)


def poner(rel, **datos):
    cola = leer()
    for v in cola:
        if v["carpeta"] == rel:
            v.update(datos)
    guardar(cola)


def ruta_log(rel):
    return RAIZ / "logs" / f"cola_{rel.replace('/', '_')}.log"


def anotar(rel, texto):
    """El diario de cada fila: qué paso hizo, a qué hora y qué salió."""
    ruta_log(rel).parent.mkdir(exist_ok=True)
    with open(ruta_log(rel), "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%d-%m %H:%M:%S')}] {texto.rstrip()}\n")


def ejecutar(rel, titulo, orden, **extra):
    """Corre un paso escribiendo su salida en el log mientras avanza (si algo se corta, queda hasta donde llegó)."""
    anotar(rel, f"▶ {titulo}")
    with open(ruta_log(rel), "a", encoding="utf-8") as f:
        r = subprocess.run(orden, cwd=RAIZ, stdout=f, stderr=subprocess.STDOUT, env=dict(extra.get("env") or os.environ, PYTHONUNBUFFERED="1"))
    anotar(rel, f"{'✓' if not r.returncode else '✗ código ' + str(r.returncode)} {titulo}")
    return r.returncode


def cortadas():
    """Una fila «corriendo» sin cola activa es que se interrumpió (apagón, reinicio, proceso cerrado)."""
    if not any(v["estado"] == "corriendo" for v in leer()):
        return
    with open(COLA.with_suffix(".lock"), "w") as candado:
        try:
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        for v in leer():
            if v["estado"] == "corriendo":
                anotar(v["carpeta"], f"✗ Se interrumpió mientras hacía: {v['detalle']}")
                poner(v["carpeta"], estado="falló", detalle=f"Se interrumpió en: {v['detalle']}")


def pedidas_flow(c):
    tl = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    return sum(1 for s in tl if s.get("source") == "flow" and s.get("ia_prompt", "").strip())


class FaltaZip(Exception):
    """El video está bien, pero espera el ZIP de sus imágenes de Flow."""


def espera(c):
    """Qué le falta a un pendiente para poder procesarse: "linea" (se está haciendo su línea de tiempo), "zip" (imágenes de Flow),
    "falta" (otra cosa indispensable: está en rojo en el semáforo) o "" (nada)."""
    c = pathlib.Path(c).resolve()
    if armar_todo.vivo(c, "linea"):
        return "linea"
    if any(color == "rojo" for color, _ in material(c)):
        return "falta"
    try:
        if armar_todo.linea_pendiente(c) or not pedidas_flow(c) or armar_todo.flow_listo(c) or (c / "05-montaje" / "flow.zip").exists():
            return ""
    except (OSError, ValueError, KeyError):
        return ""
    return "zip"


def material(c):
    """Lo que el video necesita además de Flow, con las mismas reglas de revisar(). -> [(color, texto)]. Solo mira si los archivos están: es instantáneo."""
    import fotos_personaje
    c = pathlib.Path(c)
    try:
        m = json.loads((c / "metadata.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        m = {}
    L = []
    voz, tiempos = next(c.glob("*.mp3"), None), (c / f"{c.name}.srt").exists()
    L.append(("verde", "Voz lista") if voz and tiempos else ("rojo", "Falta la voz: genérala en el paso 9" if not voz else "Faltan los tiempos del audio (.srt): salen con «Generar voz»"))
    archivos = m.get("referencias") or ([m["referencia_mp4"]] if m.get("referencia_mp4") else [])
    locales = [a for a in archivos if not str(a).startswith("http")]
    perdidos = [pathlib.Path(a).name for a in locales if not ((c / a).is_file() and (c / a).stat().st_size)]
    if perdidos:
        L.append(("rojo", "No encuentro el video para los clips: " + ", ".join(perdidos)))
    elif m.get("referencia_url") or m.get("url_referencia") or (m.get("referencia_mp4") and (c / m["referencia_mp4"]).exists()):
        L.append(("verde", "Video para los clips"))
    else:
        L.append(("rojo", "Falta la URL o el archivo del video para los clips"))
    exts = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".avif")
    cuenta = lambda d: sum(1 for f in d.glob("*") if f.suffix.lower() in exts) if d and d.is_dir() else 0
    n = cuenta(c / "fotos_protagonista") or cuenta(fotos_personaje.origen(c))
    pasos_md = (c / "PASOS.md").read_text(encoding="utf-8") if (c / "PASOS.md").exists() else ""
    if n and (otra := fotos_personaje.dudosa(c)):
        L.append(("amarillo", f"Tomará las {n} fotos de tu carpeta «{otra.name}»: revisa que sea esta persona"))
    elif n >= 5:
        L.append(("verde", f"{n} fotos del personaje"))
    elif n:
        L.append(("amarillo", f"Solo {n} foto{'s' if n > 1 else ''} del personaje: con 5 o más lo reconoce mejor"))
    elif next((l for l in pasos_md.splitlines() if " 1.5 " in l), "").startswith("- [x]"):
        L.append(("rojo", "La carpeta de fotos del personaje está vacía"))
    else:
        L.append(("amarillo", "Sin carpeta de fotos del personaje: se buscarán en internet"))
    if (libre := shutil.disk_usage(c).free / 1e9) < 10:
        L.append(("rojo", f"Quedan solo {libre:.0f} GB libres en el disco (mínimo 10)"))
    return L


def semaforo(c):
    """Verde = listo para la cola · amarillo = falta algo que no es indispensable · rojo = falta algo y la cola se lo salta. -> {color, cosas}"""
    c = pathlib.Path(c).resolve()
    L = material(c)
    try:
        if armar_todo.vivo(c, "linea"):
            L.append(("amarillo", "Haciendo su línea de tiempo: al terminar se sabrá si lleva imágenes de Flow"))
        elif armar_todo.linea_pendiente(c):
            L.append(("amarillo", "Todavía no se sabe si lleva imágenes de Flow: sale al hacer su línea de tiempo"))
        elif not (n := pedidas_flow(c)):
            L.append(("verde", "No lleva imágenes de Flow"))
        elif armar_todo.flow_listo(c) or (c / "05-montaje" / "flow.zip").exists():
            L.append(("verde", f"ZIP de Flow listo ({n} imágenes)"))
        else:
            L.append(("rojo", f"Falta su ZIP de Flow ({n} imágenes)"))
    except (OSError, ValueError, KeyError):
        L.append(("rojo", "La línea de tiempo está dañada"))
    colores = [color for color, _ in L]
    return dict(color=next((x for x in ("rojo", "amarillo") if x in colores), "verde"), cosas=L)


def quitar(rel):
    """Saca de la cola un video que no se está procesando; si se estaba haciendo su línea de tiempo, la detiene."""
    cola = leer()
    if not any(v["carpeta"] == rel and v["estado"] != "corriendo" for v in cola):
        return False
    guardar([v for v in cola if v["carpeta"] != rel])
    if armar_todo.vivo(RAIZ / rel, "linea"):
        armar_todo.detener(RAIZ / rel)
    return True


def linea_vieja(c):
    """¿Se grabó otra voz después de hacer la línea de tiempo? Entonces ya no cuadra (tampoco sus prompts ni su ZIP)."""
    t, voz = c / "05-montaje" / "tramos.json", next((f for f in (c / f"{c.name}.mp3", *c.glob("*.mp3")) if f.exists()), None)
    return bool(t.exists() and voz and voz.stat().st_mtime > t.stat().st_mtime and not armar_todo.linea_pendiente(c))


def imagenes(z):
    return len([n for n in zipfile.ZipFile(z).namelist() if not n.endswith("/") and "__MACOSX" not in n])


def coinciden(z, c):
    """Cuántas imágenes del ZIP casan por nombre con un prompt de este video. Solo lee la lista de nombres: es instantáneo."""
    from emparejar_imagenes import palabras
    tl = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    pp = [palabras(s["ia_prompt"].split(", cinematic lighting")[0]) for s in tl if s.get("source") == "flow" and s.get("ia_prompt", "").strip()]
    nn = [palabras(pathlib.Path(n).name) for n in zipfile.ZipFile(z).namelist() if not n.endswith("/") and "__MACOSX" not in n]
    cand = sorted(((len(w & p) / max(1, len(w)), i, j) for i, w in enumerate(nn) for j, p in enumerate(pp)), reverse=True)
    imgs, usados = set(), set()
    for nota, i, j in cand:
        if nota >= 0.5 and i not in imgs and j not in usados:
            imgs.add(i)
            usados.add(j)
    return len(imgs), len(nn)


def revisar(carpeta, con_zip=True):
    """¿Está todo para armar este video? Aparta su ZIP de Flow en 05-montaje/flow.zip. -> (ok, mensaje, imágenes, certificado)"""
    c = pathlib.Path(carpeta).resolve()
    rel = str(c.relative_to(RAIZ))
    meta = c / "metadata.json"
    m = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    mp4 = m.get("referencia_mp4")
    if not (m.get("referencia_url") or m.get("url_referencia") or (mp4 and (c / mp4).exists())):
        return False, "Falta el video de referencia de este video (URL o archivo): sin él no se pueden cortar los clips. Dímelo en el chat y vuelve a pulsar.", 0, ""
    if not next(c.glob("*.mp3"), None):
        return False, "Falta la voz (el .mp3 del video): sin ella no hay línea de tiempo ni se pueden calcular los huecos. Genérala en el paso 9 y vuelve a pulsar.", 0, ""
    sin_linea = armar_todo.linea_pendiente(c)      # no pasa nada: la hace el propio armado, con los tiempos del audio
    if sin_linea and not (c / f"{c.name}.srt").exists():
        return False, "Faltan los tiempos del audio (.srt). Salen con «Generar voz» en el paso 9.", 0, ""
    try:        # las fotos del personaje (Downloads/Varios/personajes/<nombre>) se copian a la carpeta del video ANTES de armar
        import fotos_personaje
        if not fotos_personaje.traer_fotos(c):
            print("⚠ Sin fotos del personaje: ni en la carpeta del video ni en Downloads/Varios/personajes. Los planos con foto intentarán bajarlas de Brave.")
    except Exception as ex:
        print("⚠ No pude revisar las fotos del personaje:", str(ex)[:120])
    archivos = m.get("referencias") or ([mp4] if mp4 else [])
    perdidos = [pathlib.Path(a).name for a in archivos if not str(a).startswith("http") and not ((c / a).is_file() and (c / a).stat().st_size)]
    if perdidos:
        return False, "No encuentro el video de donde salen los clips: " + ", ".join(perdidos) + " (si está en iCloud, descárgalo) y vuelve a pulsar.", 0, ""
    pasos_md = (c / "PASOS.md").read_text(encoding="utf-8") if (c / "PASOS.md").exists() else ""
    linea_fotos = next((l for l in pasos_md.splitlines() if " 1.5 " in l), "")
    if linea_fotos.startswith("- [x]") and not any(f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".heic") for f in (c / "fotos_protagonista").glob("*")):
        return False, "La carpeta de fotos del personaje está vacía (fotos_protagonista). Pon las fotos y vuelve a pulsar.", 0, ""
    if sin_linea or not con_zip:
        return True, "", 0 if sin_linea else pedidas_flow(c), ""
    pedidas, zip_propio = pedidas_flow(c), c / "05-montaje" / "flow.zip"
    if pedidas and armar_todo.flow_listo(c):
        return True, "", pedidas, f", los {pedidas} Flow ya están animados (no hace falta ZIP)"
    if pedidas:
        z, n = armar_todo.buscar_zip()
        base = c / "05-montaje" / "timeline.antes-prompt-cine.json"      # nace con los prompts de este video
        if z and n == pedidas and base.exists() and z.stat().st_mtime < base.stat().st_mtime:
            return False, f"El último ZIP ({z.name}) es más viejo que los prompts de este video: es de otro. Descarga el de Flow y vuelve a pulsar.", 0, ""
        if z and n == pedidas:
            shutil.copy2(z, zip_propio)
        elif not (zip_propio.exists() and imagenes(zip_propio) == pedidas):
            return False, f"Falta el ZIP de Flow: la línea de tiempo pide {pedidas} imágenes y el último ZIP trae {n}. Descárgalo y vuelve a pulsar.", 0, ""
    certificado = ""
    if pedidas:
        bien, total = coinciden(zip_propio, c)
        if bien < 0.7 * total:      # con el ZIP correcto casan casi todas; con el de otro video, menos de un tercio
            zip_propio.unlink()
            return False, f"Ese ZIP no es de este video: solo {bien} de {total} nombres de imagen coinciden con sus prompts.", 0, ""
        certificado = f", {bien}/{total} coinciden por nombre"
    return True, "", pedidas, certificado


def segundos_de(archivo):
    """Duración de un audio o video según ffprobe; 0 si está dañado o no se puede leer."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(archivo)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def revisar_archivos(c):
    """Lo que haría fallar el render o la verificación horas después y ya se puede ver al encolar. -> lista de problemas"""
    from PIL import Image
    problemas = []
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        return ["no encuentro ffmpeg en este Mac"]
    libre = shutil.disk_usage(c).free / 1e9
    if libre < 10:
        problemas.append(f"quedan solo {libre:.0f} GB libres en el disco (mínimo 10)")
    audios = sorted((f for f in c.glob("*.mp3") if "_test" not in f.name and "_src" not in f.name and not f.name.startswith("_")),
                    key=lambda f: (f.stem != c.name, f.name))
    audio = segundos_de(audios[0]) if audios else 0.0
    if not audio:
        problemas.append("falta el audio de la voz (mp3) o está dañado")
    try:
        tl = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
        fin = max((float(x.get("start_seconds", 0)) + float(x.get("duration", 0)) for x in tl), default=0)
        if audio and fin > audio + 10:
            problemas.append(f"la línea de tiempo llega al segundo {fin:.0f} y el audio dura {audio:.0f}: son de versiones distintas")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        if not armar_todo.linea_pendiente(c):
            return problemas + ["la línea de tiempo (05-montaje/timeline.json) falta o está dañada"]
    meta = c / "metadata.json"
    m = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    for a in m.get("referencias") or ([m["referencia_mp4"]] if m.get("referencia_mp4") else []):
        if not str(a).startswith("http") and (c / a).is_file() and not segundos_de(c / a):
            problemas.append(f"el video de referencia {pathlib.Path(a).name} está dañado")
    for f in (c / "fotos_protagonista").glob("*"):
        if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            try:
                with Image.open(f) as img:
                    img.verify()
            except Exception:
                problemas.append(f"la foto {f.name} está dañada")
    z = c / "05-montaje" / "flow.zip"
    if z.exists():
        try:
            dañado = zipfile.ZipFile(z).testzip()
        except (zipfile.BadZipFile, OSError):
            dañado = z.name
        if dañado:
            problemas.append(f"el ZIP de Flow está dañado ({pathlib.Path(dañado).name}); descárgalo otra vez")
    return problemas


def resumen(carpeta):
    """Todo lo que se valida al dejar un video en cola, una línea por cosa (✅ bien · ⛔ mal). Solo lee: no cambia nada."""
    from PIL import Image
    c = pathlib.Path(carpeta).resolve()
    L = []
    bien = lambda t: L.append("✅ " + t)
    mal = lambda t: L.append("⛔ " + t)
    m = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    # referencia
    archivos = m.get("referencias") or ([m["referencia_mp4"]] if m.get("referencia_mp4") else [])
    urls = [m[k] for k in ("referencia_url", "url_referencia") if m.get(k)]
    locales = [a for a in archivos if not str(a).startswith("http")]
    if urls or any((c / a).is_file() and (c / a).stat().st_size for a in locales):
        mal_ref = [pathlib.Path(a).name for a in locales if not ((c / a).is_file() and segundos_de(c / a))]
        (mal if mal_ref else bien)("Video de referencia: " + (("dañado o sin descargar: " + ", ".join(mal_ref)) if mal_ref else f"{len(urls) + len(locales)} fuente(s) disponibles"))
    else:
        mal("Video de referencia: no hay URL ni archivo")
    # voz y línea de tiempo
    sin_linea = armar_todo.linea_pendiente(c)
    audios = sorted((f for f in c.glob("*.mp3") if "_test" not in f.name and "_src" not in f.name and not f.name.startswith("_")),
                    key=lambda f: (f.stem != c.name, f.name))
    audio = segundos_de(audios[0]) if audios else 0.0
    (bien if audio else mal)(f"Voz: {audios[0].name} · {int(audio // 60)}:{int(audio % 60):02d} min" if audio else "Voz: falta el mp3 o está dañado")
    import voz_rara
    if audio and (raro := voz_rara.aviso(c)):      # solo avisa: no impide dejarlo en cola
        L.append("⚠ " + raro)
    try:
        tl = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
        fin = max((float(x.get("start_seconds", 0)) + float(x.get("duration", 0)) for x in tl), default=0)
        if audio and fin > audio + 10:
            mal(f"Línea de tiempo: llega al segundo {fin:.0f} y el audio dura {audio:.0f} (son de versiones distintas)")
        else:
            bien(f"Línea de tiempo: {len(tl)} planos fijos (el relleno se reparte al armar), termina en {int(fin // 60)}:{int(fin % 60):02d} (coincide con el audio)")
    except Exception:
        (bien if sin_linea else mal)("Línea de tiempo: se está haciendo ahora, en segundo plano" if sin_linea else "Línea de tiempo: está dañada")
        tl = []
    if (c / f"{c.name}_final.mp4").exists():
        bien(f"Ya hay versión manual: no se toca. La cola hace la suya desde cero ({'línea de tiempo, ' if not pedidas_flow(c) else ''}fotos web, planos y clips) y la guarda como {c.name}_final_cola.mp4")
    # fotos del personaje
    fotos = [f for f in (c / "fotos_protagonista").glob("*") if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    rotas = []
    for f in fotos:
        try:
            with Image.open(f) as img:
                img.verify()
        except Exception:
            rotas.append(f.name)
    if rotas:
        mal("Fotos del personaje dañadas: " + ", ".join(rotas))
    elif fotos:
        bien(f"Fotos del personaje: {len(fotos)}, todas abren bien")
    else:
        L.append("⚠ Fotos del personaje: la carpeta está vacía; se buscarán en internet")
    # Flow
    pedidas = pedidas_flow(c) if tl else 0
    zip_propio = c / "05-montaje" / "flow.zip"
    if sin_linea:
        L.append("ℹ️ Imágenes de Flow: se sabrá al terminar la línea de tiempo. Si lleva, en la grilla salen los botones de prompts y ZIP")
    elif not pedidas:
        bien("Imágenes de Flow: este video no tiene, no hace falta ZIP")
    elif armar_todo.flow_listo(c):
        bien(f"Imágenes de Flow: las {pedidas} ya están animadas, no hace falta ZIP")
    elif zip_propio.exists():
        try:
            n = imagenes(zip_propio)
            casan, total = coinciden(zip_propio, c)
            dañado = zipfile.ZipFile(zip_propio).testzip()
            ok = n == pedidas and casan >= 0.7 * total and not dañado
            (bien if ok else mal)(f"ZIP de Flow: {n} imágenes (el timeline pide {pedidas}), {casan}/{total} casan por nombre con sus prompts" + (", dañado" if dañado else ""))
        except Exception as e:
            mal(f"ZIP de Flow: no se pudo leer ({str(e)[:60]})")
    else:
        L.append(f"⏳ ZIP de Flow: faltan {pedidas} imágenes. Copia los prompts en la grilla, genera las imágenes y pulsa «Procesar ZIP»")
    # el equipo
    libre = shutil.disk_usage(c).free / 1e9
    (bien if libre >= 10 else mal)(f"Disco: {libre:.0f} GB libres" + ("" if libre >= 10 else " (mínimo 10)"))
    (bien if shutil.which("ffmpeg") and shutil.which("ffprobe") else mal)("ffmpeg y ffprobe instalados")
    L.append("ℹ️ Al dejarlo en cola cuenta como tu aprobación de la línea de tiempo. El guion, los clips y el video final los revisas tú en el dashboard.")
    return L


def anadir(carpeta):
    """Deja el video pendiente en la cola (cada uno con su propio ZIP, así no se mezclan)."""
    c = pathlib.Path(carpeta).resolve()
    rel = str(c.relative_to(RAIZ))
    if armar_todo.vivo(c):
        return False, "Ese video se está armando ahora a mano: espera a que termine o detenlo."
    if any(v["carpeta"] == rel and v["estado"] == "corriendo" for v in leer()):
        return False, "Ese video se está procesando ahora mismo; no se vuelve a poner en cola."
    if linea_vieja(c):      # se cambió la voz después: línea, prompts y ZIP eran de la anterior (van a _backup)
        armar_todo.apartar_linea(c)
        if (z := c / "05-montaje" / "flow.zip").exists():
            z.replace(c / "_backup" / f"flow_{time.strftime('%Y%m%d_%H%M%S')}.zip")
    ok, mensaje, *resto = revisar(carpeta, con_zip=False)      # el ZIP de Flow puede llegar después, desde la grilla
    if not ok:
        return False, mensaje
    pedidas, certificado = resto
    sin_linea = armar_todo.linea_pendiente(c)
    if problemas := revisar_archivos(c):
        return False, "No lo dejo en cola, antes hay que arreglar: " + "; ".join(problemas) + "."
    cola = [v for v in leer() if v["carpeta"] != rel]
    cola.append({"carpeta": rel, "estado": "pendiente", "detalle": "Se hace todo: imágenes, clips, planos y render" + (f" · {pedidas} imágenes de Flow" if pedidas else ""), "agregado": time.strftime("%d-%m %H:%M")})
    guardar(cola)
    (c / "05-montaje").mkdir(exist_ok=True)
    if (c / f"{c.name}_final.mp4").exists():      # ya hay versión manual: la de la cola va aparte (…_final_cola.mp4) y se arma desde cero
        (c / "05-montaje" / "prueba_cola").touch()
    marcar(c, ("Aprobar la línea de tiempo",))      # dejarlo en cola es tu aprobación (7.2)
    anotar(rel, f"+ Puesto en cola ({pedidas} imágenes de Flow)")
    if sin_linea and not armar_todo.SIMULAR and not armar_todo.vivo(c, "linea"):
        armar_todo.lanzar_linea(c)
    falta = espera(c)
    return True, f"✅ {'Todo verificado. Ahora se hace su línea de tiempo (unos 10 min) para saber si lleva imágenes de Flow' if sin_linea else f'Lleva {pedidas} imágenes de Flow: copia sus prompts en la grilla y luego procesa el ZIP' if falta == 'zip' else 'Todo verificado, con sus imágenes de Flow' if pedidas else 'Todo verificado (sin Flow)'}. En cola ({len([v for v in cola if v['estado'] == 'pendiente'])} pendiente(s)). Cuando estén todos, pulsa «Procesar cola»."


def marcar(c, textos, nota=""):
    p = c / "PASOS.md"
    if not p.exists():
        return
    lineas = p.read_text(encoding="utf-8").splitlines()
    for i, l in enumerate(lineas):
        if l.startswith("- [ ]") and any(t in l for t in textos):
            lineas[i] = (l.replace("- [ ]", "- [-]", 1) + f" · no aplica: {nota}") if nota else l.replace("- [ ]", "- [x]", 1)
    p.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def etapa(c, modo, entorno):
    rel = str(c.relative_to(RAIZ))
    codigo = ejecutar(rel, {"armar": "Armar", "zip": "Imágenes de Flow (ZIP)"}[modo], [sys.executable, str(RAIZ / "armar_todo.py"), modo, str(c)], env=entorno)
    estado = c / "05-montaje" / f"estado_{modo}.json"
    fallos = json.loads(estado.read_text(encoding="utf-8")).get("fallos", []) if estado.exists() else []
    if codigo or fallos:
        raise RuntimeError("; ".join(fallos) or f"{modo} falló (mira el log)")


def aprobar(rel):
    """Lo mismo que «✓ Aprobar todos» del dashboard: aprueba lo pendiente y deja fijo el orden que armó la línea de tiempo."""
    from dashboard import app
    r = app.test_client().post(f"/api/cola_auto_approve/{rel}").get_json()
    if not r or not r.get("ok") or not r.get("clips_order"):
        raise RuntimeError("no pude aprobar el dashboard: no hay orden de clips")
    anotar(rel, f"✓ Dashboard aprobado y guardado: {r['clips_order']} clips en orden")


# lo que escriben verificar_render.py y validar_orden_render.py cuando el video NO pasa
NO_PASA = ("✗ VIDEO CON PROBLEMAS", "Video no encontrado o corrupto", "❌ ORDEN INCORRECTO", "El render no terminó", "clips_order vacío")


def no_paso(rel):
    """Los errores de la verificación del último render, o "" si pasó."""
    texto = ruta_log(rel).read_text(encoding="utf-8", errors="ignore") if ruta_log(rel).exists() else ""
    salida = re.sub(r"\x1b\[[0-9;]*m", "", texto.split("▶ Render")[-1])
    if not any(m in salida for m in NO_PASA):
        return ""
    if "── verificar_render.py ──" in salida:      # los ❌ del check list del guion salen antes y no son el motivo del fallo
        salida = "── verificar_render.py ──" + salida.split("── verificar_render.py ──", 1)[1]
    errores = [l.strip().lstrip("✗❌ ") for l in salida.splitlines() if l.strip().startswith(("✗", "❌")) or any(m in l for m in NO_PASA)]
    return "No pasó la verificación (el video sí se generó, revísalo): " + "; ".join(errores[:3])


def ya_armado(c):
    """¿La última pasada de la cola terminó de armar y se cayó DESPUÉS (ZIP de Flow, render)? Entonces se sigue desde ahí, sin repetir el armado."""
    rel, est = str(c.relative_to(RAIZ)), c / "05-montaje" / "estado_armar.json"
    texto = ruta_log(rel).read_text(encoding="utf-8", errors="ignore") if ruta_log(rel).exists() else ""
    ultimo = texto.split("▶ Armar\n")[-1] if "▶ Armar\n" in texto else ""
    if "✓ Armar\n" not in ultimo or "✓ PROCESADO" in ultimo or not est.exists() or armar_todo.linea_pendiente(c):
        return False
    m = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    if (m.get("filtrar_clips") or "") != m.get("filtro_usado", ""):      # cambió la casilla «Filtrar clips que contengan» después de armar
        return False
    e = json.loads(est.read_text(encoding="utf-8"))
    entradas = [*c.glob("*.mp3"), c / f"{c.name}.srt", c / f"{c.name}.txt"]      # si cambió la voz o el guion, se arma otra vez
    return (not e.get("corriendo") and not e.get("fallos") and e.get("hechos") == e.get("total")
            and all(f.stat().st_mtime < est.stat().st_mtime for f in entradas if f.exists()))


def hacer(rel):
    c = RAIZ / rel
    entorno = dict(os.environ, RELLENO_SEMANTICO="1")      # solo la cola nocturna analiza los clips de YT (lento); el proceso normal los pone al azar
    zip_propio = c / "05-montaje" / "flow.zip"
    sin_linea = armar_todo.linea_pendiente(c)
    if sin_linea and not (c / f"{c.name}.srt").exists():      # falla al momento, sin gastar minutos armando
        raise RuntimeError("Faltan los tiempos del audio (.srt)")
    poner(rel, estado="corriendo", detalle="Armando (línea de tiempo, planos, imágenes, clips)" if sin_linea else "Armando (planos, imágenes, clips)")
    seguir = ya_armado(c) and not armar_todo.SIMULAR
    if seguir:
        anotar(rel, "✓ Ya estaba armado en la pasada anterior: sigo desde ahí, no se repite")
    elif (c / "05-montaje" / "prueba_cola").exists() and (c / f"{c.name}_final.mp4").exists() and not armar_todo.SIMULAR:
        if not sin_linea and pedidas_flow(c) and not zip_propio.exists():      # sin el ZIP no se podrían volver a animar las imágenes de Flow
            anotar(rel, "⚠ No empiezo de cero: falta el ZIP de Flow; se reusan las imágenes ya animadas")
        else:      # comparar cola y manual: nada de lo que se hizo a mano
            import desde_cero
            dest = c / "_backup" / f"antes_cola_{time.strftime('%Y%m%d_%H%M%S')}"
            sin_flow = not sin_linea and not pedidas_flow(c)
            desde_cero.apartar(c, dest, extra=("web_candidatas",), quitar_meta=("footage",) if sin_flow else ())      # también las fotos web ya bajadas y juzgadas
            if sin_flow:      # la línea de tiempo también se hace otra vez, como en un video nuevo; con Flow se queda: su ZIP va con esos prompts
                armar_todo.apartar_linea(c)
                sin_linea = True
                poner(rel, detalle="Armando (línea de tiempo, planos, imágenes, clips)")
            anotar(rel, f"✓ Empiezo de cero: lo de la versión manual quedó en {dest.relative_to(c)}")
    if not seguir:
        etapa(c, "armar", entorno)
    marcar(c, DE_ARMAR)
    if pedidas_flow(c):
        if not zip_propio.exists() and not armar_todo.flow_listo(c):      # la línea de tiempo se hizo aquí y pidió imágenes de Flow
            ok, mensaje, *_ = revisar(c)
            if not ok:
                raise FaltaZip(f"Todo armado. Faltan sus {pedidas_flow(c)} imágenes de Flow: copia los prompts en la grilla y procesa el ZIP")
        poner(rel, detalle="Animando las imágenes de Flow")
        etapa(c, "zip", dict(entorno, ARMAR_ZIP=str(zip_propio)))
    marcar(c, ("Imágenes de Flow",))
    marcar(c, ("Dashboard, verificar clips",), nota="iba en la cola; el usuario revisa el dashboard después del render")
    if armar_todo.SIMULAR:
        return "Simulación: no se renderiza"
    poner(rel, detalle="Comprobando que no falte ningún plano")
    import armar_relleno
    if faltan := armar_relleno.completar_planos(c):      # el render se cae si falta el archivo de una sola card
        raise RuntimeError(f"Faltan {len(faltan)} plano(s) animado(s) que no pude dibujar: {faltan}")
    aprobar(rel)
    poner(rel, detalle="Renderizando")
    final, de_cola = c / f"{c.name}_final.mp4", c / f"{c.name.removesuffix('_cola')}_final_cola.mp4"
    prueba, aparte = (c / "05-montaje" / "prueba_cola").exists(), c / f"{c.name}_final.guardado.mp4"
    if prueba and final.exists():       # el del paso a paso se aparta para que no lo pise
        final.rename(aparte)
    try:
        codigo = ejecutar(rel, "Render", [sys.executable, str(RAIZ / "render.py"), str(c)])
        if prueba and not codigo and final.exists():
            if de_cola.exists():      # el video de una pasada anterior de la cola se guarda, no se pisa
                (c / "_backup").mkdir(exist_ok=True)
                de_cola.replace(c / "_backup" / f"{de_cola.stem}_{time.strftime('%Y%m%d_%H%M%S')}.mp4")
            final.replace(de_cola)
    finally:
        if aparte.exists():
            aparte.replace(final)
    if codigo or not (de_cola if prueba else final).exists():
        lineas = [l.strip() for l in ruta_log(rel).read_text(encoding="utf-8", errors="ignore").split("▶ Render")[-1].splitlines() if l.strip()]
        freno = next((i for i, l in enumerate(lineas) if "BLOQUEADO" in l or l.startswith(("⛔", "ERROR"))), None)
        raise RuntimeError(" ".join(lineas[freno:freno + 4] if freno is not None else lineas[-4:]))
    try:      # el validador visual solo avisa: pase lo que pase con él, el video sigue
        import validador_visual
        visto = validador_visual.leer_aviso(c)
    except Exception:
        visto = []
    n = sum(l.startswith("⚠") for l in visto)
    vista = f" · 👁 {n} aviso(s) visual(es)" if n else " · 👁 imagen revisada, sin avisos" if visto else " · 👁 imagen SIN revisar"
    if problema := no_paso(rel):
        raise RuntimeError(problema)
    poner(rel, detalle="Armando el pack de subida")
    try:
        import pack_subida
        pack_subida.generar(c)
        anotar(rel, "✓ Pack de subida guardado en la carpeta (upload_pack.md)")
    except Exception as e:      # el video ya está: un pack fallido no lo marca como malo
        anotar(rel, f"⚠ Sin pack de subida: {e}")
        return "Video final listo" + vista + ". El pack de subida falló: créalo desde la columna"
    return "Video final listo" + vista + ". Revisa el dashboard"


def duracion(segundos):
    h, resto = divmod(int(segundos), 3600)
    m, s = divmod(resto, 60)
    return f"{h} h {m} min" if h else f"{m} min {s} s"


def correr(solo=None):
    """Sin argumento: todos los pendientes, uno tras otro. Con `solo` (la carpeta de un registro): únicamente ese."""
    COLA.parent.mkdir(parents=True, exist_ok=True)
    with open(COLA.with_suffix(".lock"), "w") as candado:
        try:
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("La cola ya está corriendo")
            return
        if shutil.which("caffeinate") and not armar_todo.SIMULAR:   # que el Mac no se duerma mientras corre
            __import__("despierto").mantener()
        if solo and not any(v["carpeta"] == solo and v["estado"] == "pendiente" for v in leer()):
            print(f"{solo} no está pendiente en la cola")
            return
        for v in leer():          # quedó a medias en una corrida anterior
            if v["estado"] == "corriendo":
                anotar(v["carpeta"], f"✗ Se interrumpió mientras hacía: {v['detalle']}")
                poner(v["carpeta"], estado="falló", detalle=f"Se interrumpió en: {v['detalle']}")
        hechos = []
        while pend := [v for v in leer() if v["estado"] == "pendiente" and (not solo or v["carpeta"] == solo)]:
            faltas = [espera(RAIZ / v["carpeta"]) for v in pend]
            pendiente = next((v for v, f in zip(pend, faltas) if not f), None)      # el que espera su ZIP no detiene a los demás
            if not pendiente:
                if "linea" in faltas:      # se está haciendo su línea de tiempo: es cosa de minutos
                    time.sleep(15)
                    continue
                armar_todo.avisar(f"Cola: {len(pend)} video(s) en rojo. Mira en la grilla qué les falta y pulsa «Procesar cola»")
                break
            rel, t0 = pendiente["carpeta"], time.time()
            poner(rel, inicio=time.strftime("%d-%m %H:%M"), inicio_seg=t0, terminado="", duracion="")
            try:
                detalle = hacer(rel)
                poner(rel, estado="listo", detalle=detalle, terminado=time.strftime("%d-%m %H:%M"), duracion=duracion(time.time() - t0))
            except FaltaZip as e:      # no es un error: se queda pendiente y, con su ZIP, sigue desde donde iba
                anotar(rel, f"⏸ {e}")
                poner(rel, estado="pendiente", detalle=str(e), terminado="", duracion="")
            except Exception as e:
                anotar(rel, f"✗ FALLÓ: {e}")
                poner(rel, estado="falló", detalle=str(e)[:400], terminado=time.strftime("%d-%m %H:%M"), duracion=duracion(time.time() - t0))
            else:
                anotar(rel, "✓ PROCESADO")
            anotar(rel, f"⏱ Duró {duracion(time.time() - t0)}")
            hechos.append(rel)
            armar_todo.avisar(f"Cola: {rel} → {next(v['estado'] for v in leer() if v['carpeta'] == rel)}")
        print(f"✓ Cola terminada: {len(hechos)} video(s)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["anadir"]:
        print(anadir(sys.argv[2])[1])
    elif sys.argv[1:2] == ["correr"]:
        correr(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        print(json.dumps(leer(), ensure_ascii=False, indent=1))

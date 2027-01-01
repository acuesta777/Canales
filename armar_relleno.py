#!/usr/bin/env python3
"""Arma el relleno de los huecos del timeline: clip YT, foto animada, clip YT, foto...

Los segmentos del timeline (Flow y planos animados) van fijos en su inicio y fin;
el clips_order solo llena lo que queda libre. Uso: python3 armar_relleno.py <carpeta>
"""
import hashlib
import re
import json, os, pathlib, random, shutil, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))

RAIZ = pathlib.Path(__file__).parent


HUECO_MIN = 3.0  # un hueco menor no se rellena: el segmento anterior llega hasta el siguiente


def cerrar_huecos(carpeta):
    carpeta = pathlib.Path(carpeta)
    tl_p = carpeta / "05-montaje" / "timeline.json"
    if not tl_p.exists():
        return 0
    tl = json.loads(tl_p.read_text(encoding="utf-8"))
    segs = sorted(tl["visual_timeline"], key=lambda s: s["start_seconds"])
    cambiados = []
    # REGLA DURA: en un hueco < 3 s nunca va clip de YT. Con fotos del personaje, de 1 a 3 s lleva foto grande animada;
    # sin fotos (o si es < 1 s) el elemento anterior se alarga.
    hay_fotos = any((carpeta / "fotos_protagonista").glob("*"))
    minimo = 1.0 if hay_fotos else HUECO_MIN
    for a, b in zip(segs, segs[1:]):
        if 0 < b["start_seconds"] - a["end_seconds"] < minimo:
            a["end_seconds"] = b["start_seconds"]
            a["duration"] = round(a["end_seconds"] - a["start_seconds"], 3)
            cambiados.append(a)
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    for s in cambiados:  # las imágenes Flow se vuelven a animar con la duración nueva
        if s.get("type") in ("plano_animado", "imagen_web", "imagen_real_x"):
            continue
        n = f"flow_{int(s['segment_id']):04d}"
        img = next((carpeta / "imagenes_flow").glob(n + ".*"), None)
        if img:
            from zoompan_clip import make_zoompan
            make_zoompan(img, carpeta / "03-imagenes" / f"{n}_zp.mp4", s["duration"], direction="down")
    return len(cambiados)


def completar_planos(carpeta, recortados=()):
    """Todo plano animado de la línea de tiempo acaba con su clip: dibuja los que falten y los `recortados` (cambió su duración).
    El clip anterior se aparta y, si el nuevo no sale, vuelve: es más largo que el hueco y el render lo corta. Si no hay forma de dibujarlo, en su lugar va una foto del protagonista animada
    (marca .respaldo: la próxima vez que se pase por aquí se vuelve a intentar el plano). Devuelve los que siguen sin nada."""
    c = pathlib.Path(carpeta).resolve()
    segs = json.loads((c / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    mal = []
    for s in (x for x in segs if x.get("type") == "plano_animado"):
        sid = s["segment_id"]
        mp4 = pathlib.Path(s.get("clip_path") or c / "03-imagenes" / f"plano_animado_{int(sid):02d}.mp4")
        viejo = mp4.with_suffix(".mp4.anterior")
        marca = mp4.with_suffix(".respaldo")
        if mp4.exists() and not marca.exists() and (sid not in recortados or "ficha" in s):      # las fichas las dibuja fichas_datos.py; con la suya, más larga, basta
            continue
        if mp4.exists():
            mp4.replace(viejo)
        if "ficha" not in s:
            subprocess.run([sys.executable, str(RAIZ / "generar_clips_remotion.py"), str(c), "--seg", str(sid), "--workers", "1"], cwd=RAIZ, capture_output=True, text=True)
        nuevo = mp4.exists()
        if nuevo:
            marca.unlink(missing_ok=True)
        if viejo.exists() and not nuevo:
            viejo.replace(mp4)
        elif viejo.exists():
            (c / "_backup_planos").mkdir(exist_ok=True)
            viejo.replace(c / "_backup_planos" / f"{mp4.stem}_{int(__import__('time').time())}.mp4")
        print(f"  {'✓ plano dibujado de nuevo' if nuevo else '⚠ se queda el clip anterior' if mp4.exists() else '✗ sin clip'}: {sid}", flush=True)
        if not mp4.exists():
            try:      # un plano no puede parar el video entero
                foto = foto_a_medida(c, int(sid), 99000 + int(sid) / 10, float(s["duration"]))
                if foto:
                    mp4.parent.mkdir(exist_ok=True)
                    shutil.move(str(c / "clips" / foto), str(mp4))
                    marca.write_text("foto del protagonista en lugar del plano")
                    print(f"  ↪ {sid}: en su lugar va una foto del protagonista", flush=True)
            except Exception as e:
                print(f"  ⚠ {sid}: tampoco salió la foto de respaldo: {str(e)[:120]}", flush=True)
        if not mp4.exists():
            mal.append(sid)
    return mal


ALTERAR = "hflip,crop=iw*0.96:ih*0.96,scale=trunc(iw/0.96/2)*2:trunc(ih/0.96/2)*2,eq=saturation=1.06:brightness=0.02"
def alterar_para(clip):
    """ALTERAR, pero sin voltear el clip si trae texto (subtítulos): volteado se leería al revés."""
    try:
        import clip_texto
        if not clip_texto.puede_voltear(clip):
            return ALTERAR.replace("hflip,", "", 1)
    except Exception:
        pass
    return ALTERAR


FONDOS = ("#7c1f24", "#14304f", "#33204f", "#17161a", "#5a3a14")      # oscuros; nada de verde ni rosado


REPETIR_DESDE = 900  # s: antes del minuto 15 ninguna foto se repite
MAX_USOS_FOTO = 3  # una misma foto no se repite más de 3 veces en el video (evita la sensación de relleno repetido)


def semantico_yt(carpeta):
    """¿Los clips de YT se emparejan con lo que se narra (análisis CLIP de cada clip: lento)? Solo en la cola nocturna (RELLENO_SEMANTICO=1) o con "relleno_semantico": true en metadata.json; en el proceso normal NO: van al azar. Las fotos del personaje siempre se emparejan por frase (son pocas)."""
    if os.environ.get("RELLENO_SEMANTICO") == "1":
        return True
    try:
        return json.loads((pathlib.Path(carpeta) / "metadata.json").read_text(encoding="utf-8")).get("relleno_semantico") is True
    except Exception:
        return False


def puntuar_fotos(carpeta, textos, puntajes):
    """Añade a cada hueco la afinidad (CLIP) de cada foto del usuario con lo que se narra ahí."""
    carpeta = pathlib.Path(carpeta).resolve()
    if not (RAIZ / ".venv_clip").exists():
        return puntajes
    try:
        from variantes_foto import _fuentes
        from clip_semantico import matriz
        grandes, chicas = _fuentes(carpeta)
        nombres = [f"foto_g_{n:04d}.mp4" for n in range(len(grandes))] + [f"foto_{n:04d}.mp4" for n in range(len(chicas))]
        if not nombres:
            return puntajes
        m = matriz([t or "retrato" for t in textos], [str(f) for f in [*grandes, *chicas]])
        puntajes = puntajes or [{} for _ in textos]
        for j, fila in enumerate(m[:len(puntajes)]):
            puntajes[j].update(zip(nombres, fila))
    except Exception as e:
        print(f"  ⚠ fotos sin emparejar por segmento ({str(e)[:100]})")
    return puntajes


def a_medida(carpeta, j, inicio, dur):
    """Clip con el largo EXACTO de su hueco: el buscado por lo narrado o, si no hay, un tramo sin usar del video de referencia.
    Devuelve el nombre del archivo, o None si no hay video de referencia en disco."""
    reg = carpeta / "clips" / "google" / "_buscados.json"
    n = json.loads(reg.read_text(encoding="utf-8")).get(str(round(inicio))) if reg.exists() else None
    if n and (carpeta / "clips" / "google" / n).exists() and _segundos(carpeta / "clips" / "google" / n) >= dur - 0.3:
        return n
    meta = json.loads((carpeta / "metadata.json").read_text(encoding="utf-8")) if (carpeta / "metadata.json").exists() else {}
    ref = pathlib.Path(meta.get("referencia_mp4") or "")
    if not ref.is_file():
        ref = next(iter(sorted((carpeta / "yt_busqueda").glob("*_720.mp4"))), None)
    if not ref:
        return None
    salida = carpeta / "clips" / f"medida_{int(inicio * 10):06d}_{int(dur * 10):03d}.mp4"
    if not salida.exists():
        _tope = _segundos(ref)
        if (carpeta / "_modo_prueba_5min.json").exists() or meta.get("video_prueba") or meta.get("prueba_corta"):
            _tope = min(_tope, 180)      # prueba: solo los primeros 3 minutos del video de referencia
        trozos = list(range(1, max(int(_tope // 8) - 1, 2)))  # trozos de 8 s: ningún tramo se repite
        import tele_referencia      # los tramos del referente que ya traen un televisor dibujado no se usan
        tele = tele_referencia.segundos(ref, carpeta, _tope if _tope <= 180 else None)
        trozos = [t for t in trozos if not tele_referencia.hay(tele, t * 8, t * 8 + 8)] or trozos
        import letreros      # ni los que traen un letrero ajeno escrito encima
        escrito = letreros.segundos(ref, carpeta)
        trozos = [t for t in trozos if not letreros.hay(escrito, t * 8, t * 8 + 8)] or trozos
        random.Random(carpeta.name + "medida").shuffle(trozos)
        desde = trozos[j % len(trozos)] * 8 + random.Random(salida.name).uniform(0, max(8 - dur - 0.2, 0))
        movido = _sin_cambio_corto(carpeta, ref, desde, dur)
        if not tele_referencia.hay(tele, movido, movido + dur) and not letreros.hay(escrito, movido, movido + dur):
            desde = movido
        import clip_texto
        try:
            filtro = clip_texto.filtro_referencia(ref, carpeta, "scale=-2:720")     # logo (y subtítulos, si los trae) tapados al cortar
        except Exception:
            filtro = "[0:v]scale=-2:720[o]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{desde:.2f}", "-i", str(ref), "-t", f"{dur + 0.2:.2f}", "-an",
                        "-filter_complex", filtro, "-map", "[o]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(salida)], check=True)
        try:
            clip_texto.tapar_en_sitio(salida, ref, carpeta)
        except Exception:
            pass
    return salida.name


def es_de_riqueza(carpeta):
    """¿El arco de este video es de riqueza (su nombre lo dice: «Riqueza», «Riqueza + tragedia»)? Solo ahí van carros, relojes, yates y casas."""
    import animaciones
    c = pathlib.Path(carpeta)
    m = json.loads((c / "metadata.json").read_text(encoding="utf-8")) if (c / "metadata.json").exists() else {}
    txt = c / "05-montaje" / "arco.txt"
    arco = str(m.get("arco") or (txt.read_text(encoding="utf-8") if txt.exists() else "")).split()
    return not arco or "riqueza" in f"{animaciones.ARCOS.get(arco[0], '')} {arco[0]}".lower()


def clips_elegidos(carpeta):
    """¿Los tramos del video de referencia se eligen por lo que se ve? En los arcos de riqueza van al azar, salvo que el usuario haya escrito algo que filtrar."""
    import tramos_protagonista
    return not es_de_riqueza(carpeta) or bool(tramos_protagonista.filtro(carpeta))


def gente_a_medida(carpeta, inicio, dur, cuando=None, primero="el", forma="collage", solo=False):
    """Como a_medida, pero eligiendo por lo que se ve: un tramo nuevo del protagonista; si no queda, otro del video (un lugar, una cosa); si tampoco,
    uno suyo ya usado, a 5 min o más, más de cerca y en otra forma (collage, normal o foto animada; tramos_protagonista.repetido). Desde el minuto 15, solo suyos. Nunca lo que el usuario pidió filtrar (casilla del paso 10).
    primero="otro": empieza por los que no son de él. None si no hay nada: ese hueco lleva una foto del protagonista."""
    import clip_texto, letreros, tramos_protagonista
    salida = carpeta / "clips" / f"medida_gente_{int(inicio * 10):06d}_{int(dur * 10):03d}.mp4"
    if salida.exists():
        mirado, desde, largo = tramos_protagonista.origen(salida)
        ref = tramos_protagonista._referencia(carpeta)
        if not mirado or (tramos_protagonista.clase(mirado, tramos_protagonista.filtrados(carpeta), desde, desde + largo - 0.2)
                          and not (ref and letreros.hay(letreros.segundos(ref, carpeta), desde, desde + largo))):
            return salida.name
        # cortado cuando el filtro no comprobaba quién sale ni si trae un letrero: se aparta (no se borra) y se corta otro
        guardado = carpeta / "clips" / "_no_es_el_protagonista"
        tramos_protagonista.olvidar(carpeta, salida.name)
        guardado.mkdir(exist_ok=True)
        for viejo in (salida, *(carpeta / "clips" / "fotos").glob(f"collage_*{salida.stem}.*")):
            shutil.move(str(viejo), str(guardado / viejo.name))
        (carpeta / "clips" / ".posters" / f"{salida.stem}.jpg").unlink(missing_ok=True)
        for cartel in (carpeta / "clips" / ".posters").glob(f"collage_*{salida.stem}.jpg"):
            cartel.unlink()
    ref = tramos_protagonista._referencia(carpeta)
    if not ref:
        return None
    cuando = inicio if cuando is None else float(cuando)
    clases = ["el"] if REPETIR_DESDE <= cuando < 90000 else ["otro", "el"] if primero == "otro" else ["el", "otro"]
    desde = next((x for k in clases if (x := tramos_protagonista.tramo(carpeta, dur + 0.2, salida.name, k)) is not None), None)
    escala = "scale=-2:720"
    if desde is None:
        otra = tramos_protagonista.repetido(carpeta, dur + 0.2, cuando, salida.name, forma, solo)
        desde = otra[0] if otra else None
        escala = "crop=iw/1.18:ih/1.18:(iw-ow)/2:(ih-oh)*0.2,scale=-2:720"      # la segunda vez, más de cerca
    if desde is None:
        return None
    try:
        filtro = clip_texto.filtro_referencia(ref, carpeta, escala)
    except Exception:
        filtro = f"[0:v]{escala}[o]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{desde:.2f}", "-i", str(ref), "-t", f"{dur + 0.2:.2f}", "-an",
                    "-filter_complex", filtro, "-map", "[o]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(salida)], check=True)
    try:
        clip_texto.tapar_en_sitio(salida, ref, carpeta)
    except Exception:
        pass
    tramos_protagonista.anotar(carpeta, salida.name, desde, dur + 0.2)
    tramos_protagonista.anotar_cuando(carpeta, salida.name, cuando)
    tramos_protagonista.anotar_forma(carpeta, salida.name, *((otra[1], True) if escala != "scale=-2:720" else (forma, False)))
    return salida.name


def reemplazo_a_medida(carpeta, rechazado, cuando=None, forma="collage"):
    """Botón «Rechazar» de una card de relleno: otro tramo donde sale el protagonista, del mismo largo; si no queda, una foto suya.
    Los nombres empiezan en 900000 para no chocar con los de los huecos."""
    dur = _segundos(rechazado) - 0.2
    libre = next(n for n in range(900000, 1000000) if not list((carpeta / "clips").glob(f"medida_*_{n}_*.mp4")))
    return gente_a_medida(carpeta, libre / 10, dur, cuando, forma=forma, solo=True) or foto_a_medida(carpeta, libre - 900000, libre / 10, dur, cuando)


def foto_a_medida(carpeta, n, inicio, dur, cuando=None):
    """La foto del protagonista que menos ha salido en todo el video (fotos_reparto.py), animada con el largo de su hueco; luego va en su marco.
    Si ya salió, vuelve acercada a la cara. cuando: segundo real del hueco (en los reemplazos, `inicio` es solo un número para el nombre)."""
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    import tempfile
    from variantes_foto import DIRECCIONES, _fuentes
    from zoompan_clip import make_zoompan
    grandes, chicas = _fuentes(carpeta)
    fotos = [*grandes, *chicas]
    if not fotos:
        return None
    import fotos_reparto
    salida = carpeta / "clips" / f"medida_foto_{int(inicio * 10):06d}_{int(dur * 10):03d}.mp4"
    if not salida.exists():
        cuando = inicio if cuando is None and inicio < 90000 else cuando
        foto, veces = fotos_reparto.elegir(carpeta, fotos, cuando, salida.name)
        im = ImageOps.exif_transpose(Image.open(foto)).convert("RGB")
        if veces % 2:
            im = fotos_reparto.de_cerca(foto, im) or im
        lienzo = ImageEnhance.Brightness(ImageOps.fit(im, (1920, 1080)).filter(ImageFilter.GaussianBlur(40))).enhance(0.55)
        dentro = ImageOps.contain(im, (1920, 1080)) if im.width / im.height < 1.5 else ImageOps.fit(im, (1920, 1080), centering=(0.5, 0.15))
        lienzo.paste(dentro, ((1920 - dentro.width) // 2, (1080 - dentro.height) // 2))
        with tempfile.NamedTemporaryFile(suffix=".jpg") as tmp:
            lienzo.save(tmp.name, quality=95)
            make_zoompan(pathlib.Path(tmp.name), salida, round(dur + 0.2, 2), direction=DIRECCIONES[n % 8], zoom=1.12)   # suave: que no corte la cara
        if salida.exists():
            fotos_reparto.anotar(carpeta, salida.name, foto, cuando)
    return salida.name if salida.exists() else None


def _cortes_referencia(carpeta, ref):
    """Segundos de los cambios de plano del video de referencia (se calcula una vez: 05-montaje/cortes_referencia.json)."""
    f = carpeta / "05-montaje" / "cortes_referencia.json"
    huella = [ref.stat().st_size, int(ref.stat().st_mtime)]
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("huella") == huella:
            return d["cortes"]
    import re
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(ref), "-an", "-vf", "scale=320:-2,select='gt(scene,0.3)',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    cortes = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r)]
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps({"huella": huella, "cortes": cortes}), encoding="utf-8")
    return cortes


def _sin_cambio_corto(carpeta, ref, desde, dur, cabeza=1.0, cola=2.0):
    """Mueve el inicio del tramo para que no empiece ni termine con un plano de menos de 1 s / 2 s (se ve feo al empatarlo
    con el siguiente clip). Busca el sitio válido más cercano (hasta ±8 s); si no hay, deja el original."""
    try:
        cortes = _cortes_referencia(carpeta, ref)
        largo = _segundos(ref)
    except Exception:
        return desde
    valido = lambda d: not any(d < c < d + cabeza or d + dur - cola < c < d + dur for c in cortes)
    if valido(desde):
        return desde
    k = 1
    while k * 0.25 <= 8:
        for d in (desde + k * 0.25, desde - k * 0.25):
            if 0 <= d <= largo - dur - 0.5 and valido(d):
                return d
        k += 1
    return desde


def _segundos(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(f)]))


def _filtrado(carpeta, buscado):
    """¿El clip buscado salió de un tramo que tiene algo de la casilla «Filtrar clips que contengan»? (Además lo mira el juez de los clips buscados.)"""
    import tramos_protagonista as tp
    if not tp.filtro(carpeta):
        return False
    d, desde, dur = tp.origen(pathlib.Path(carpeta) / "clips" / "google" / buscado)
    return bool(d) and any(desde - 1 <= t <= desde + min(dur, 6) + 1 for t in tp.filtrados(carpeta))


def repartir(carpeta, yt, grandes, chicas, largo, puntajes=None, web=None, collage=True, tipos_out=None, mezcla=None, inicios=None, medidas=None, duraciones=None, textos=None):
    """Relleno en partes iguales: YT normal, foto con zoompan, YT dentro del collage, foto con diseño.

    puntajes[j] = {clip: afinidad con lo que se narra en el hueco j}; los clips YT se eligen por eso."""
    carpeta = pathlib.Path(carpeta).resolve()
    colas = {"yt": list(yt), "grande": list(grandes), "chica": list(chicas)}
    orden, k, usos, recientes = [], _primer_k(carpeta), {}, []
    import mezcla_relleno
    m = mezcla_relleno.ajustar(mezcla or mezcla_relleno.cargar(carpeta), bool(yt), bool(grandes), bool(chicas))
    plan = mezcla_relleno.horario(largo, m)
    solo_gente, n_foto, debe = clips_elegidos(carpeta), 0, 0      # debe: fotogramas animados que esperan un clip que sea una foto
    while len(orden) < largo:
        tipo = plan[len(orden)] if len(orden) < len(plan) else "yt"
        j0 = len(orden)
        if duraciones and j0 < len(duraciones) and duraciones[j0] < HUECO_MIN and (colas["grande"] or colas["chica"]):
            import variantes_foto
            fotos = colas["grande"] or colas["chica"]
            foto = min(fotos, key=lambda f: usos.get(f, 0))
            orden.append(variantes_foto.nombre_variante(foto, usos.get(foto, 0)))
            usos[foto] = usos.get(foto, 0) + 1
            recientes.append(foto)
            if tipos_out is not None:
                tipos_out.append("grande" if colas["grande"] else "chica")
            continue
        # ANTES DEL MIN 15 el relleno es foto del personaje, no un tramo al azar del referente (que habla de otra cosa);
        # los clips YT de ahí solo entran si `aplicar_buscados` encontró un tramo que encaja con lo narrado.
        _ini = inicios[j0] if inicios and j0 < len(inicios) else 1e9
        _reg = carpeta / "clips" / "google" / "_buscados.json"
        _busc = json.loads(_reg.read_text(encoding="utf-8")) if _reg.exists() else {}
        _nb = _busc.get(str(round(_ini))) if _ini < REPETIR_DESDE else None
        if _nb and _filtrado(carpeta, _nb):
            _nb = None
        _forz = None
        if _nb and (carpeta / "clips" / "google" / _nb).exists():
            if tipo in ("collage", "fotograma"):
                _forz = _nb  # el tramo buscado que encaja con lo narrado entra DENTRO del collage: la mezcla 80/20 manda sobre el tipo
            else:
                tipo = "yt"  # hueco con tramo buscado que encaja con lo narrado: se queda el clip YT
        elif tipo in ("yt", "collage") and _ini < REPETIR_DESDE and not (carpeta / "05-montaje" / "tramos.json").exists():
            # (timeline nuevo: tramos.json existe → los clips de YT entran desde el segundo 0, dentro de su marco; las fotos ya son segmentos del timeline)
            _g = any(usos.get(f, 0) < 1 for f in colas["grande"])
            _c = any(usos.get(f, 0) < 1 for f in colas["chica"])
            if _g or _c:
                tipo = "grande" if (_g and (j0 % 2 == 0 or not _c)) else "chica"
        if tipo in ("yt", "collage", "fotograma") and not colas["yt"]:
            break
        if tipo in ("grande", "chica"):
            fotos = colas[tipo] or colas["chica" if tipo == "grande" else "grande"]
            if not fotos:
                continue
            j = len(orden)
            ini = inicios[j] if inicios and j < len(inicios) else 1e9
            # cada foto sale UNA vez antes del minuto 15; las repeticiones (máx. MAX_USOS_FOTO) solo después, cuando la retención ya bajó
            tope = MAX_USOS_FOTO if ini >= REPETIR_DESDE else 1
            libres = [f for f in fotos if usos.get(f, 0) < tope] or ([] if colas["yt"] else fotos)
            if libres:
                import variantes_foto
                libres = [f for f in libres if f not in recientes[-4:]] or libres
                if puntajes and j < len(puntajes):   # la que mejor encaja con lo que se narra; a igual encaje, la menos usada
                    foto = max(libres, key=lambda f: puntajes[j].get(f, 0) - 0.03 * usos.get(f, 0))
                else:
                    foto = min(libres, key=lambda f: usos.get(f, 0))
                orden.append(variantes_foto.nombre_variante(foto, usos.get(foto, 0)))  # otra animación en cada vuelta
                if tipos_out is not None:
                    tipos_out.append(tipo)
                usos[foto] = usos.get(foto, 0) + 1
                recientes.append(foto)
                continue
            tipo = "collage" if len(orden) % 2 else "yt"  # sin repetir aún: el turno pasa a clips YT
        j, tipo_pedido = len(orden), tipo
        if tipo == "yt" and web and j in web:  # clip que no encaja: imagen buscada en la web
            orden.append(web[j])
            if tipos_out is not None:
                tipos_out.append("web")
            continue
        if _forz and tipo in ("collage", "fotograma"):
            clip = _forz
        elif puntajes and j < len(puntajes):
            pun = puntajes[j]
            top = sorted(colas["yt"], key=lambda c: -pun.get(c, -1))[:3]  # entre los 3 mejores, al azar: variedad
            clip = random.Random(f"{carpeta.name}{j}").choice(top)
            colas["yt"].remove(clip)
        else:
            clip = colas["yt"].pop(0)
        if medidas and j < len(medidas) and not (_forz and tipo in ("collage", "fotograma")):
            # Desde el min 15 solo material suyo: 1 de cada 3 huecos lleva una foto y el resto clips; nunca video genérico de internet.
            # Antes, 1 de cada 3 clips es un lugar o una cosa del referente, para no gastar los del protagonista al principio. Solo se quita
            # lo que el usuario escribió en la casilla «Filtrar clips que contengan».
            nuevo = foto_a_medida(carpeta, n_foto, inicios[j], medidas[j]) if inicios[j] >= REPETIR_DESDE and j % 3 == 0 else None
            if not nuevo:
                nuevo = gente_a_medida(carpeta, inicios[j], medidas[j], primero="otro" if j % 3 == 2 else "el", forma=tipo) if solo_gente else a_medida(carpeta, j, inicios[j], medidas[j])
            if not nuevo:
                nuevo = foto_a_medida(carpeta, n_foto, inicios[j], medidas[j])
            clip = nuevo or a_medida(carpeta, j, inicios[j], medidas[j]) or clip
            if clip.startswith("medida_foto_"):      # la foto siempre va en marco, con otro fondo y color cada vez
                n_foto += 1
                tipo = "collage"
        if collage and medidas:
            # el fotograma animado sale SOLO de clips que ya son una foto; el video de verdad se queda como video y el turno pasa al próximo clip-foto
            import tramos_protagonista
            if otra := tramos_protagonista.forma_repetida(carpeta, clip):      # ya salió antes: ahora va en la forma que le falta
                debe, tipo = debe + (tipo_pedido == "fotograma" and otra != "fotograma"), otra
            elif tipo_pedido == "fotograma" and not _para_fotograma(carpeta, clip):
                debe, tipo = debe + 1, "collage"
            elif debe and tipo in ("yt", "collage") and _para_fotograma(carpeta, clip):
                debe, tipo = debe - 1, "fotograma"
            if clip.startswith(("medida_gente_", "buscado_")) and not otra:
                tramos_protagonista.anotar_forma(carpeta, clip, tipo)
        if tipo == "collage":
            k += 1
            if collage:
                origen = carpeta / "clips" / clip
                clip = _collage(carpeta, origen if origen.exists() else carpeta / "clips" / "google" / clip, k) or clip
        elif tipo == "fotograma" and collage:
            origen = carpeta / "clips" / clip
            origen = origen if origen.exists() else carpeta / "clips" / "google" / clip
            clip = _fotograma(carpeta, origen) or clip
        orden.append(clip)
        if tipos_out is not None:
            tipos_out.append(tipo)
    return orden


DISENOS_COLLAGE = 8   # pocos diseños: cada lámina se dibuja una sola vez (Remotion, ~30 s) y se reutiliza


def _lamina(carpeta, k):
    """Fondo y afiches como imagen fija. Devuelve (png, margen_izq, margen_der) en coordenadas 1920x1080."""
    from PIL import Image
    from generar_clips_remotion import TEMPLATES_DIR, _fotos, _nombre_personaje
    partes = _nombre_personaje(carpeta).upper().split()
    fotos = _fotos(carpeta)
    lados = (("izq", "der"), ("izq",), ("der",), ())[k % 4] if fotos else ()
    usadas = {lado: fotos[(k + n) % len(fotos)] for n, lado in enumerate(("izq", "der")) if lado in lados}
    firma = hashlib.md5(json.dumps([partes, FONDOS[k % len(FONDOS)], {l: str(f) for l, f in usadas.items()}]).encode()).hexdigest()[:10]
    trabajo = carpeta / "_trabajo" / "seg_collage" / f"lamina_{firma}"
    png = trabajo / "lamina.png"
    margenes = (480 if "izq" in usadas else 140, 480 if "der" in usadas else 140)
    if png.exists():
        return png, *margenes
    public = trabajo / "public"
    public.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (16, 16), "#111111").save(public / "negro.png")
    props = dict(video="negro.png", fondo=FONDOS[k % len(FONDOS)])
    for n, lado in enumerate(("izq", "der")):
        if lado in usadas:
            Image.open(usadas[lado]).convert("RGB").save(public / f"{lado}.jpg", quality=92)
            props[lado] = dict(foto=f"{lado}.jpg", arriba=partes[0 if n == 0 else -1], grande=partes[-1 if n == 0 else 0], abajo="")
    (trabajo / "index.tsx").write_text(
        (TEMPLATES_DIR / "vidrush.tsx").read_text().replace("interpolate(f, [0, 135]", "interpolate(f, [0, 100000]")
        + f'\nimport {{Composition, registerRoot}} from "remotion";\nconst P: any = {json.dumps(props, ensure_ascii=False)};\n'
        + 'registerRoot(() => <Composition id="C" component={() => <Collage {...P} />} durationInFrames={100000} fps={30} width={1920} height={1080} />);\n')
    if not (trabajo / "node_modules").exists():
        (trabajo / "node_modules").symlink_to(TEMPLATES_DIR / "_base" / "node_modules")
    shutil.copy2(TEMPLATES_DIR / "_base" / "package.json", trabajo / "package.json")
    r = subprocess.run(["npx", "remotion", "still", "index.tsx", "C", str(png), "--frame=60", "--overwrite",
                        "--scale=0.6666666666666666"], cwd=trabajo, capture_output=True, text=True, timeout=600)
    if r.returncode or not png.exists():
        print(f"  ⚠ no se pudo dibujar la lámina del collage: {r.stderr[-300:]}")
        return None
    return png, *margenes


def _para_fotograma(carpeta, nombre):
    """¿Ese clip de YouTube es una foto (quieta o con zoom) y es la primera vez que sale? Solo de esos se saca un fotograma animado."""
    import clip_movimiento, tramos_protagonista
    if nombre.startswith(("medida_foto_", "foto_", "collage_", "web_")):
        return False
    ruta = next((p for p in (carpeta / "clips" / nombre, carpeta / "clips" / "google" / nombre) if p.exists()), None)
    u = tramos_protagonista.usados(carpeta)
    if not ruta or nombre in u and sum(abs(d - u[nombre][0]) < 0.1 for d, _ in u.values()) > 1:
        return False
    return clip_movimiento.es_foto(ruta) is True


def _fotograma(carpeta, clip):
    """Fotograma más nítido del clip, animado con zoom + paneo (fotograma_animado.py). Va en clips/fotos/ como collage_fotograma_<clip>.mp4."""
    import fotograma_animado
    salida = carpeta / "clips" / "fotos" / fotograma_animado.nombre_para(clip)
    if salida.exists():
        return salida.name
    if not clip.exists() or not fotograma_animado.crear(clip, salida, _segundos(clip)):
        return None
    if not salida.with_suffix(".json").exists():
        salida.with_suffix(".json").write_text(json.dumps({"fotograma": True, "clip": clip.name}, ensure_ascii=False), encoding="utf-8")
    return salida.name


def _primer_k(carpeta):
    """Número desde el que se cuentan los collages de este video (cambia por video para que no empiecen todos con el mismo diseño)."""
    return random.Random(pathlib.Path(carpeta).name).randrange(20)


def _usa_lamina(carpeta, k):
    """Collage con fotos del protagonista a los lados (lámina de Remotion): uno de cada 3, y solo si el video tiene fotos."""
    if k % 3 != 1:
        return False
    try:
        from generar_clips_remotion import _fotos
        return bool(_fotos(carpeta))
    except Exception:
        return False


def _collage(carpeta, clip, k):
    """Pone el clip dentro de la lámina con ffmpeg. Va en clips/fotos/: ahí el render no lo voltea (lleva texto)."""
    salida = carpeta / "clips" / "fotos" / f"collage_{clip.stem}.mp4"
    if salida.exists():
        return salida.name
    if (carpeta / "05-montaje" / "tramos.json").exists() and not _usa_lamina(carpeta, k):      # timeline nuevo: fondo, paleta oscura y marco distintos en cada collage (1 de cada 3 con fotos a los lados si hay fotos)
        import collage_marcos, zlib
        try:
            import armar_todo
            tvs = 1 if armar_todo.es_prueba(carpeta) else 5      # 5 televisores en un video de ~40 min; en la prueba, 1
        except Exception:
            tvs = 5
        specs = collage_marcos.plan(300, zlib.crc32(carpeta.name.encode()), televisores=tvs, carpeta=carpeta,
                                    inicio=_primer_k(carpeta) + 1, saltar=lambda i: _usa_lamina(carpeta, i))
        salida.parent.mkdir(exist_ok=True)
        import clip_texto      # marca de agua y subtítulos quemados tapados con blur antes de enmarcar
        sp = specs[k % len(specs)]
        import clip_estatico      # una foto quieta disfrazada de clip se anima (zoom + paneo) para que el collage no se vea estático
        _lim = clip_estatico.animado(clip_texto.limpiar(clip))
        if not collage_marcos.enmarcar(_lim, salida, sp, alterar_para(_lim), tmp=salida.parent):
            return None
        # el diseño queda junto al collage: si lo rechazan en el dashboard, el reemplazo usa el mismo fondo/marco con otro clip
        salida.with_suffix(".json").write_text(json.dumps({"spec": sp, "clip": clip.name}, ensure_ascii=False), encoding="utf-8")
        return salida.name
    lamina = _lamina(carpeta, k % DISENOS_COLLAGE)
    if not lamina:
        return None
    try:
        import clip_texto      # igual que con los marcos: marca de agua y subtítulos tapados antes de armar
        import clip_estatico
        clip = clip_estatico.animado(clip_texto.limpiar(clip))
    except Exception:
        pass
    png, izq, der = lamina
    salida.parent.mkdir(exist_ok=True)
    x, y = round((izq + 20) * 2 / 3), round(110 * 2 / 3)
    w, h = round((1920 - izq - der - 40) * 2 / 3) // 2 * 2, round(860 * 2 / 3) // 2 * 2
    filtro = (f"[1:v]{alterar_para(clip)},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,"
              "colorchannelmixer=.664:.423:.104:0:.192:.858:.092:0:.15:.294:.622:0,eq=contrast=1.1[v];"  # sepia
              f"[0:v][v]overlay={x}:'{y}+480*pow(max(0,1-t/0.45),3)',format=yuv420p")   # el clip entra desde abajo
    temporal = salida.with_name(f"_tmp_{salida.name}")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30", "-i", str(png), "-i", str(clip),
                        "-filter_complex", filtro, "-t", f"{int(_segundos(clip) * 30) / 30:.3f}", "-an",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(temporal)], capture_output=True, text=True)
    if r.returncode:
        temporal.unlink(missing_ok=True)
        print(f"  ⚠ collage fallido para {clip.name}: {r.stderr[-300:]}")
        return None
    temporal.replace(salida)
    if (carpeta / "05-montaje" / "tramos.json").exists():      # queda anotado que es un collage con fotos: si lo rechazan, el reemplazo también lleva fotos
        salida.with_suffix(".json").write_text(json.dumps({"lamina": k, "clip": clip.name}, ensure_ascii=False), encoding="utf-8")
    return salida.name


def _srt(carpeta):
    import re
    srt = next(pathlib.Path(carpeta).glob("*.srt"), None)
    out = []
    if srt:
        for b in re.split(r"\n\s*\n", srt.read_text(encoding="utf-8")):
            m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)\n(.*)", b, re.S)
            if m:
                g = m.groups()
                out.append((int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000,
                            int(g[4]) * 3600 + int(g[5]) * 60 + int(g[6]) + int(g[7]) / 1000, " ".join(g[8].split())))
    return out


def casillas(carpeta, dur, fijos, contexto=2.5):
    """Recorre el audio como lo hará el render: salta los tramos fijos y reparte cada hueco en partes iguales
    (huecos.pieza). Devuelve [(inicio, fin, texto narrado)], en orden."""
    import huecos
    srt, out, pos = _srt(carpeta), [], 0.0
    fijos = sorted(fijos)
    while pos < dur - 0.05:
        dentro = next((f for f in fijos if f[0] - 0.05 <= pos < f[1]), None)
        if dentro:
            pos = dentro[1]
            continue
        prox = next((f[0] for f in fijos if f[0] > pos), dur)
        fin = min(pos + huecos.pieza(prox - pos, prox), prox, dur)
        # contexto: el hueco puede caer a mitad de una frase; se suman las líneas vecinas
        out.append((pos, fin, " ".join(t for a, b, t in srt if b > pos - contexto and a < fin + contexto)))
        pos = fin
    return out


def textos_de_huecos(carpeta, dur, fijos, paso=5.0, contexto=2.5):
    return [t for _a, _b, t in casillas(carpeta, dur, fijos, contexto)]


def alternar(carpeta):
    carpeta = pathlib.Path(carpeta)
    meta_p = carpeta / "metadata.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    fuera = set(meta.get("deleted_yt_clips", {})) | set(meta.get("rejected_yt_clips", {}))
    reg = carpeta / "05-montaje" / "clips_en_planos.json"
    if reg.exists():
        fuera |= {n for v in json.loads(reg.read_text()).values() for n in v}
    yt = [f.name for d in ("yt", "google", "") for f in sorted((carpeta / "clips" / d).glob("*.mp4"))
          if not f.name.startswith(("foto_", "source_", "buscado_", "medida_")) and f.name not in fuera]
    random.Random(carpeta.name + 'yt').shuffle(yt)
    from variantes_foto import es_variante
    fotos = [f.name for f in [*(carpeta / "clips" / "fotos").glob("foto_*.mp4"), *(carpeta / "clips").glob("foto_g_*.mp4")]
             if f.name not in fuera and not es_variante(f.name)]
    random.Random(carpeta.name + 'fotos').shuffle(fotos)
    grandes = [n for n in fotos if n.startswith("foto_g_")]
    chicas = [n for n in fotos if n not in grandes]
    largo = len(yt) * 2
    mp3 = next(carpeta.glob("*.mp3"), None)
    if mp3:
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", str(mp3)]))
        tl_p = carpeta / "05-montaje" / "timeline.json"
        segs = json.loads(tl_p.read_text(encoding="utf-8"))["visual_timeline"] if tl_p.exists() else []
        fijo = sum(s["end_seconds"] - s["start_seconds"] for s in segs
                   if s.get("type") in ("plano_animado", "imagen_web", "imagen_real_x")
                   or (carpeta / "03-imagenes" / f"flow_{int(s['segment_id']):04d}_zp.mp4").exists())
        largo = int((dur - fijo + 150) // 5) + 1  # margen: los huecos cortos gastan un clip
    puntajes = web = None
    emb = carpeta / "clips" / "_clip_emb.json"
    if mp3 and (RAIZ / ".venv_clip").exists() and not semantico_yt(carpeta):
        try:        # clips de YT al azar (sin analizarlos); solo las fotos se emparejan con la frase
            fijos = [(s["start_seconds"], s["end_seconds"]) for s in segs]
            puntajes = puntuar_fotos(carpeta, textos_de_huecos(carpeta, dur, fijos), None)
        except Exception as e:
            print(f"  ⚠ fotos sin emparejar ({str(e)[:100]})")
    elif mp3 and (RAIZ / ".venv_clip").exists():
        try:
            if not emb.exists() or any(n not in json.loads(emb.read_text()) for n in yt):
                subprocess.run([str(RAIZ / ".venv_clip" / "bin" / "python"), str(RAIZ / "clip_semantico.py"), "indexar", str(carpeta)], check=True)
            fijos = [(s["start_seconds"], s["end_seconds"]) for s in segs]
            from clip_semantico import ranking
            textos = textos_de_huecos(carpeta, dur, fijos)
            puntajes = ranking(carpeta, [t or "estadio de béisbol" for t in textos])
            from generar_clips_remotion import _nombre_personaje
            from web_relleno import completar
            import mezcla_relleno
            plan = mezcla_relleno.horario(len(textos), mezcla_relleno.ajustar(mezcla_relleno.cargar(carpeta), bool(yt), bool(grandes), bool(chicas)))
            web = completar(carpeta, textos, puntajes, _nombre_personaje(carpeta), plan)
            puntajes = puntuar_fotos(carpeta, textos, puntajes)
        except Exception as e:
            print(f"  ⚠ sin emparejado semántico ({str(e)[:120]}); relleno al azar")
    inicios = medidas = narrado = None
    if mp3:
        try:
            _fj = [(x["start_seconds"], x["end_seconds"]) for x in segs]
            _cas = casillas(carpeta, dur, _fj)
            inicios, medidas = [a for a, _b, _t in _cas], [b - a for a, b, _t in _cas]
            narrado = [t for _a, _b, t in _cas]
        except Exception:
            pass
    if inicios and (carpeta / "05-montaje" / "tramos.json").exists():
        # timeline nuevo: los huecos reales ya se conocen; el margen de +150 s hacía 67 clips (y 45 collages) para 38 huecos.
        # Se hace lo justo + 10 % (mín. 3): menos collages que renderizar en cada prueba.
        largo = min(largo, len(inicios) + max(3, len(inicios) // 10))
    tipos = []
    orden = repartir(carpeta, yt, grandes, chicas, largo, puntajes, web, tipos_out=tipos, inicios=inicios, medidas=medidas, duraciones=medidas, textos=narrado)
    aplicar_buscados(carpeta, orden, tipos, inicios)
    animar_estaticos(carpeta, orden)
    import variantes_foto
    variantes_foto.asegurar(carpeta, orden)
    usado = " ".join(str(meta.get("filtrar_clips") or "").split())
    if meta_p.exists():      # llenar tarda: lo que se guardó mientras tanto (p. ej. la casilla del filtro) no se pisa
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta.update(clips_order=orden, filtro_usado=usado)
    meta.setdefault("deleted_yt_clips", {})
    meta.setdefault("rejected_yt_clips", {})
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return orden


def animar_estaticos(carpeta, orden):
    """Los clips de YT del orden que en realidad son una foto quieta se reemplazan por una versión con zoom + paneo (el original queda en clips/_estaticos_originales/)."""
    import clip_estatico
    clips = carpeta / "clips"
    n = 0
    for nombre in orden:
        if not nombre.endswith(".mp4") or nombre.startswith(("collage", "foto_")):
            continue
        ruta = next((p for p in [clips / nombre] + sorted(clips.glob(f"*/{nombre}")) if p.exists() and p.parent.name not in (".posters", "_tapados", "_animados", "_estaticos_originales")), None)
        if not ruta:
            continue
        try:
            nuevo = clip_estatico.animado(ruta)
        except Exception:
            continue
        if nuevo != ruta:
            bk = clips / "_estaticos_originales"
            bk.mkdir(exist_ok=True)
            if not (bk / nombre).exists():
                shutil.copy2(ruta, bk / nombre)
            shutil.copy2(nuevo, ruta)
            n += 1
            print(f"  clip quieto animado: {nombre}")
    return n


def aplicar_buscados(carpeta, orden, tipos, inicios):
    """Clips buscados en YouTube para un hueco concreto (clips_buscados.py): reemplazan al clip yt de ese turno."""
    reg = pathlib.Path(carpeta) / "clips" / "google" / "_buscados.json"
    if not reg.exists():
        return orden
    m = json.loads(reg.read_text(encoding="utf-8"))
    for j, a in enumerate(inicios or []):
        n = m.get(str(round(a)))
        if n and not _filtrado(carpeta, n) and j < len(orden) and j < len(tipos) and tipos[j] == "yt" and (pathlib.Path(carpeta) / "clips" / "google" / n).exists():
            orden[j] = n
    return orden


def propuesta(carpeta):
    """Para la página de aprobación: qué relleno iría en cada hueco (Flow y planos ya cuentan como ocupados),
    con lo que se narra, el clip que mejor encaja y su afinidad. No renderiza collages ni gasta Brave.
    Guarda 05-montaje/relleno_propuesta.json; es el mismo reparto que hará `alternar` (barajado con semilla)."""
    carpeta = pathlib.Path(carpeta).resolve()
    meta_p = carpeta / "metadata.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    fuera = set(meta.get("deleted_yt_clips", {})) | set(meta.get("rejected_yt_clips", {}))
    yt = [f.name for d in ("yt", "google", "") for f in sorted((carpeta / "clips" / d).glob("*.mp4"))
          if not f.name.startswith(("foto_", "source_", "collage_", "buscado_", "medida_")) and f.name not in fuera]
    random.Random(carpeta.name + 'yt').shuffle(yt)
    from variantes_foto import es_variante
    fotos = [f.name for f in [*(carpeta / "clips" / "fotos").glob("foto_*.mp4"), *(carpeta / "clips").glob("foto_g_*.mp4")]
             if f.name not in fuera and not es_variante(f.name)]
    random.Random(carpeta.name + 'fotos').shuffle(fotos)
    grandes = [n for n in fotos if n.startswith("foto_g_")]
    chicas = [n for n in fotos if n not in grandes]
    import mezcla_relleno
    plan_yt, plan_g, plan_c = mezcla_relleno.planeados(carpeta)  # antes de aprobar: se reservan huecos para lo que se va a crear
    yt_real = bool(yt)
    yt = yt or plan_yt
    sin_fotos = not fotos or len(plan_g) + len(plan_c) > len(fotos)   # fotos nuevas aún sin animar: se reservan sus huecos
    if sin_fotos:
        grandes, chicas = plan_g, plan_c
    mezcla_relleno.autodetectar(carpeta)
    mp3 = next(carpeta.glob("*.mp3"))
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", str(mp3)]))
    from agregar_planos import separar_planos  # el timeline queda sin huecos < 3 s ni planos pegados
    _tl = carpeta / "05-montaje" / "timeline.json"
    _d = json.loads(_tl.read_text(encoding="utf-8"))
    separar_planos(_d["visual_timeline"], [(x, y) for x, y, _t in _srt(carpeta)])
    _primero = min(_d["visual_timeline"], key=lambda s: s["start_seconds"], default=None)
    if _primero and 0 < _primero["start_seconds"] < 1:   # sin destello de décimas al arrancar
        _primero["duration"] = round(_primero["end_seconds"], 2)
        _primero["start_seconds"] = 0
    _tl.write_text(json.dumps(_d, ensure_ascii=False, indent=2), encoding="utf-8")
    cerrar_huecos(carpeta)
    segs = json.loads(_tl.read_text(encoding="utf-8"))["visual_timeline"]
    cas = casillas(carpeta, dur, [(s["start_seconds"], s["end_seconds"]) for s in segs])
    emb = carpeta / "clips" / "_clip_emb.json"
    puntajes = None
    if (RAIZ / ".venv_clip").exists() and yt_real and semantico_yt(carpeta):
        try:
            if not emb.exists() or any(n not in json.loads(emb.read_text()) for n in yt):
                subprocess.run([str(RAIZ / ".venv_clip" / "bin" / "python"), str(RAIZ / "clip_semantico.py"), "indexar", str(carpeta)], check=True)
            from clip_semantico import ranking
            puntajes = ranking(carpeta, [t or "estadio de béisbol" for _a, _b, t in cas])
        except Exception as e:
            print(f"  ⚠ propuesta sin análisis semántico ({str(e)[:100]})")
    puntajes = puntuar_fotos(carpeta, [t for _a, _b, t in cas], puntajes)
    tipos = []
    orden = repartir(carpeta, yt, grandes, chicas, len(cas), puntajes, None, collage=False, tipos_out=tipos, inicios=[a for a, _b, _t in cas],
                     duraciones=[b - a for a, b, _t in cas])
    aplicar_buscados(carpeta, orden, tipos, [a for a, _b, _t in cas])
    import variantes_foto
    if not sin_fotos:
        variantes_foto.asegurar(carpeta, orden)
    filas = []
    for j, ((a, b, t), clip, tipo) in enumerate(zip(cas, orden, tipos)):
        pun = puntajes[j] if puntajes and j < len(puntajes) else {}
        solo_yt = [c for c in pun if not c.startswith("foto_")]
        mejor = max(solo_yt, key=pun.get) if solo_yt else None
        filas.append(dict(inicio=round(a, 2), fin=round(b, 2), tipo=tipo, clip=clip, texto=t, buscado=clip.startswith("buscado_"),
                          afinidad=round(pun.get(re.sub(r"_v\d+(?=\.mp4$)", "", clip), 0), 3) if pun else None,
                          mejor=mejor, mejor_afinidad=round(pun[mejor], 3) if mejor else None))
    ocupado = sorted([(s["start_seconds"], s["end_seconds"]) for s in segs] + [(f["inicio"], f["fin"]) for f in filas])
    sin_cubrir = sum(max(b0 - a1, 0) for (a0, a1), (b0, b1) in zip(ocupado, ocupado[1:])) + ocupado[0][0] + max(dur - ocupado[-1][1], 0)
    print(f"Cobertura: {dur - sin_cubrir:.0f} de {dur:.0f} s cubiertos ({sin_cubrir:.1f} s sin cubrir)")
    (carpeta / "05-montaje" / "relleno_propuesta.json").write_text(json.dumps(filas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Relleno propuesto: {len(filas)} huecos")
    return filas


if __name__ == "__main__":
    c = pathlib.Path(sys.argv[1]).resolve()
    if "--propuesta" in sys.argv:
        propuesta(c); sys.exit(0)
    if (c / "fotos_protagonista").is_dir() and not list((c / "clips" / "fotos").glob("foto_*.mp4")):
        subprocess.run([sys.executable, str(RAIZ / "render_fotos_protagonista_v2.py"), str(c)], check=True)
    from agregar_planos import separar_planos  # primero: dos planos nunca pegados (cerrar huecos los pegaría)
    _tl = c / "05-montaje" / "timeline.json"
    if _tl.exists():
        _d = json.loads(_tl.read_text(encoding="utf-8"))
        _ch = separar_planos(_d["visual_timeline"], [(x, y) for x, y, _t in _srt(c)])
        _tl.write_text(json.dumps(_d, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Planos separados: {len(_ch)} recortados")
    print(f"Huecos cortos cerrados: {cerrar_huecos(c)}")
    if _tl.exists() and (_mal := completar_planos(c, [_s["segment_id"] for _s in _ch])):
        sys.exit(f"✗ No pude dibujar {len(_mal)} plano(s) animado(s): {_mal}")
    o = alternar(c)
    try:      # qué se ve en cada clip, para leerlo en su card
        import descripciones_cards
        descripciones_cards.describir(c, o)
    except Exception as e:
        print(f"  ⚠ cards sin describir: {str(e)[:120]}")
    try:      # de qué habla la voz en cada card, para comparar con lo que se ve
        import frases_cards
        frases_cards.resumir(c, frases_cards.de_un_video(c))
    except Exception as e:
        print(f"  ⚠ cards sin su frase: {str(e)[:120]}")
    print(f"Relleno: {len(o)} clips en huecos ({sum(n.startswith('foto_') for n in o)} fotos)")

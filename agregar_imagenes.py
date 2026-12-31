#!/usr/bin/env python3
"""Imágenes reales en el timeline (genérico, cualquier personaje).

Dos tipos nuevos, que se ven en la página de aprobación junto a Flow y los planos animados:
  - imagen_web     : se busca en Brave. La columna prompt muestra el término de búsqueda. No gasta créditos
                     hasta que el usuario aprueba el timeline (`materializar`).
  - imagen_real_x  : fotos que el usuario deja a mano en <carpeta>/imagenes_reales/. Se analizan con CLIP
                     contra lo que dice el audio y se ponen donde encajan (si el audio nombra al
                     protagonista, va su foto).

Solo ocupan HUECOS: nunca pisan un Flow ni un plano animado.

Uso:
  python3 agregar_imagenes.py <carpeta>                 # propone y escribe en timeline.json
  python3 agregar_imagenes.py <carpeta> --materializar  # descarga/anima las aprobadas
"""
import json, pathlib, re, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

TIPOS = ("imagen_web", "imagen_real_x")
HUECO_MIN = 3.5       # un hueco más corto no se usa
DUR_MAX = 6.0
SEPARACION = 25.0     # segundos mínimos entre dos imágenes reales
UMBRAL_MANUAL = 0.21  # afinidad CLIP mínima de una foto manual con el texto del hueco
BASE_ID = 3000
MAX_WEB = 12          # cada búsqueda en Brave gasta créditos
EXT = (".jpg", ".jpeg", ".png", ".webp")


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", s.lower().translate(str.maketrans("áéíóúñü", "aeiounu")))


def _huecos(segs, dur):
    ocup = sorted((s["start_seconds"], s["end_seconds"]) for s in segs)
    pos, out = 0.0, []
    for a, b in ocup:
        if a - pos >= HUECO_MIN:
            out.append((pos, a))
        pos = max(pos, b)
    if dur - pos >= HUECO_MIN:
        out.append((pos, dur))
    return out


def _afinidad(seg, rutas):
    from clip_semantico import puntuar_imagenes
    return puntuar_imagenes([dict(texto=seg["covers_text"], rutas=[str(r) for r in rutas])])[0]


def _elegir(carpeta, seg, rutas):
    """La candidata que mejor encaja (CLIP) con lo narrado."""
    from clip_semantico import puntuar_imagenes
    fila = puntuar_imagenes([dict(texto=seg["covers_text"], rutas=[str(r) for r in rutas])])[0]
    return rutas[max(range(len(rutas)), key=lambda i: fila[i])]


UMBRAL_WEB = 0.21  # afinidad CLIP mínima para dar por buena una imagen web; por debajo se habilita "Buscar otra (Brave)"


def _prefijo(seg):
    """Prefijo estable de las candidatas del segmento (los segment_id se renumeran al guardar)."""
    if not seg.get("cand"):
        m = re.match(r"web_candidatas/(i\d+)_", seg.get("imagen", "") or "")
        seg["cand"] = m.group(1) if m else f"i{seg['segment_id']}"
    return seg["cand"]


def buscar_gratis(carpeta, seg):
    """Imagen web SIN créditos: Wikimedia Commons y DuckDuckGo. Deja la mejor en seg['imagen']."""
    import fuentes_gratis
    carpeta = pathlib.Path(carpeta).resolve()
    cand = carpeta / "web_candidatas"
    prefijo = _prefijo(seg)
    rutas = sorted(cand.glob(f"{prefijo}_?.jpg"))
    fuentes = {}
    if not rutas:
        from generar_clips_remotion import _nombre_personaje
        for r, f in fuentes_gratis.buscar(seg["busqueda"], cand, prefijo, 6, personaje="" if seg.get("mencion") else _nombre_personaje(carpeta)):
            rutas.append(r); fuentes[r.name] = f
    if rutas:
        mejor = _elegir(carpeta, seg, rutas)
        seg["imagen"] = str(mejor.relative_to(carpeta))
        seg["fuente_imagen"] = fuentes.get(mejor.name, "gratis")
        seg["afinidad_imagen"] = round(_afinidad(seg, [mejor])[0], 3)
    return seg


def otra(carpeta, segment_id):
    """Botón "Buscar otra": ahora sí Brave (gasta un crédito). Elige la mejor distinta de la actual."""
    from buscar_imagenes import brave_search, score_result, download, get_key
    from PIL import Image
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8"))
    seg = next(x for x in tl["visual_timeline"] if x["segment_id"] == segment_id)
    cand = carpeta / "web_candidatas"
    cand.mkdir(exist_ok=True)
    rutas = sorted(cand.glob(f"{_prefijo(seg)}_b*.jpg"))
    if not rutas:
        import identidad, validar_fotos
        ficha = identidad.ficha(carpeta)      # una persona se busca con parentesco, apodo y oficio
        tipo = "protagonista" if seg["busqueda"] in (ficha["nombre"], identidad.completo(ficha)) else validar_fotos.tipo_persona(carpeta, seg)
        q = validar_fotos.con_contexto(seg["busqueda"], tipo, ficha)
        exige = validar_fotos.exigencia(q, tipo, ficha)
        res = [r for r in brave_search(q, get_key(), 40) if score_result(r) >= 0 and (not exige or exige(r.get("title"), r.get("url")))][:6]
        for k, r in enumerate(res):
            try:
                download(r["properties"]["url"], cand / f"{_prefijo(seg)}_b{k}.jpg")
            except Exception:
                pass
        rutas = sorted(cand.glob(f"{_prefijo(seg)}_b*.jpg"))
    rutas = [r for r in rutas if min(Image.open(r).size) >= 600 and str(r.relative_to(carpeta)) != seg.get("imagen")]
    if rutas:
        seg["imagen"] = str(_elegir(carpeta, seg, rutas).relative_to(carpeta))
        seg["fuente_imagen"] = "brave"
        seg["afinidad_imagen"] = round(_afinidad(seg, [carpeta / seg["imagen"]])[0], 3)
        seg.pop("clip_path", None)
        (carpeta / "03-imagenes" / f"imagen_{seg['type']}_{segment_id}.mp4").unlink(missing_ok=True)
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    return bool(rutas)


def menciones(carpeta, srt, nombre):
    """Otras personas, marcas o modelos que nombra la narración -> [(segundo, qué, término de búsqueda)].
    Lo decide Claude (suscripción, sin clave) y queda en 05-montaje/menciones.json."""
    cache = carpeta / "05-montaje" / "menciones.json"
    if cache.exists():
        return [tuple(x) for x in json.loads(cache.read_text(encoding="utf-8"))]
    pide = (f"Video sobre {nombre}. En estas líneas (con su segundo) busca las menciones de OTRAS personas concretas, marcas, modelos de "
            "autos u objetos de lujo y lugares famosos concretos, que merezcan verse en pantalla. No incluyas al protagonista, ni países, "
            "ni medios citados como fuente, ni equipos. De personas, SOLO figuras públicas famosas con fotos fáciles de hallar: nunca familiares, "
            "parejas, abogados ni particulares (saldría la foto de otro). Si solo dice un nombre de pila, usa el contexto para dar el nombre completo, "
            "y si no estás seguro de quién es, omítelo.\n"
            'Responde SOLO un JSON: [{"segundo": 123, "que": "Alex Rodríguez", "busqueda": "Alex Rodríguez béisbol"}]\n\n'
            + "\n".join(f"[{int(x)}] {t}" for x, _, t in srt))
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                        "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=300)
    m = re.search(r"\[.*\]", r.stdout, re.S)
    if not m:
        print(f"  ⚠ no se pudieron buscar menciones: {(r.stdout or r.stderr)[:150]}")
        return []
    out = [(float(x["segundo"]), x["que"], x.get("busqueda") or x["que"]) for x in json.loads(m.group(0)) if x.get("que")]
    cache.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


def poner_menciones(lista, segs, dur, desde=0.0):
    """Una tarjeta de imagen justo al nombrarlo; si hay un plano encima, al terminar (máx. 6 s después)."""
    nuevos, vistos = [], {}
    lista = sorted(lista)
    for t, que, q in lista:
        otra = next((x for x, _, _ in lista if x >= t + 3.0), dur)   # si enseguida nombran otra cosa, esta tarjeta le deja sitio
        if t < desde or t - vistos.get(que, -999) < 60:
            continue
        ocup = sorted((x["start_seconds"], x["end_seconds"]) for x in segs + nuevos)
        a = t
        while True:
            choca = next((b for i, b in ocup if i < a + 3.0 and b > a), None)
            if choca is None:
                break
            a = choca
        sig = min([i for i, _ in ocup if i >= a] + [dur])
        fin = min(a + 4.5, sig, max(otra, a + 3.0))
        if a - t > 6 or fin - a < 3.0:
            # no cabe: lo nombrado vale más que un plano de relleno que esté encima
            encima = [x for x in segs if x["start_seconds"] < t + 3.5 and x["end_seconds"] > t]
            if not encima or not all(x.get("relleno") and not x.get("ficha") for x in encima):
                continue
            for x in encima:
                segs.remove(x)
            a, fin = t, min([x["start_seconds"] for x in segs + nuevos if x["start_seconds"] >= t] + [t + 4.5, dur, max(otra, t + 3.0)])
            if fin - a < 3.0:
                continue
        vistos[que] = t
        nuevos.append(dict(start_seconds=round(a, 2), end_seconds=round(fin, 2), duration=round(fin - a, 2), covers_text=que,
                           type="imagen_web", source="brave", origen="agregar_imagenes", mencion=que, busqueda=q, ia_prompt=q,
                           scene_description_es=f"[Imagen web] se menciona a {que}"))
    return nuevos


def proponer(carpeta, desde=0.0):
    carpeta = pathlib.Path(carpeta).resolve()
    from armar_relleno import _srt
    from generar_clips_remotion import _nombre_personaje
    from web_relleno import consulta, es_concreto
    mp3 = next(carpeta.glob("*.mp3"))
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                         "-of", "csv=p=0", str(mp3)]))
    tl_p = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8"))
    # idempotente; con `desde` solo se rehace lo que empieza en ese segundo o después (lo anterior queda como está)
    segs = [s for s in tl["visual_timeline"] if s.get("type") not in TIPOS or s.get("origen") == "personas_reales"]   # las personas reales (regla de raíz) se conservan
    previos = [s for s in tl["visual_timeline"] if s.get("type") in TIPOS and s.get("origen") != "personas_reales" and s["start_seconds"] < desde]
    segs += previos
    srt, nombre = _srt(carpeta), _nombre_personaje(carpeta)
    tokens = [t for t in _norm(nombre).split() if len(t) > 2]
    manuales = sorted(p for p in (carpeta / "imagenes_reales").glob("*") if p.suffix.lower() in EXT) \
        if (carpeta / "imagenes_reales").is_dir() else []

    # primero lo que se nombra (otra persona, una marca): tiene prioridad sobre el relleno
    citas = poner_menciones(menciones(carpeta, srt, nombre), segs, dur, desde)
    segs += citas
    huecos = []
    for a, b in _huecos(segs, dur):
        a = max(a, desde)
        if b - a < HUECO_MIN:
            continue
        # un hueco largo se reparte en turnos: una imagen cada SEPARACION s, y entre medias queda el relleno de yt/collage
        t0 = a
        while b - t0 >= HUECO_MIN:
            fin = min(t0 + DUR_MAX, b)
            texto = " ".join(t for x, y, t in srt if y > t0 - 2 and x < fin + 2)
            huecos.append((t0, fin, texto))
            t0 += SEPARACION + DUR_MAX if desde > 0 else b

    afinidad = {}
    if manuales and huecos:
        from clip_semantico import puntuar_imagenes
        filas = puntuar_imagenes([dict(texto=t or nombre, rutas=[str(m) for m in manuales]) for _, _, t in huecos])
        afinidad = {i: dict(zip(manuales, f)) for i, f in enumerate(filas)}

    nuevos, usadas, web = [], set(), 0
    ultimo = max([s['end_seconds'] for s in previos], default=-999.0)
    for i, (a, fin, texto) in enumerate(huecos):
        if a - ultimo < SEPARACION or not texto.strip():
            continue
        base = dict(start_seconds=round(a, 2), end_seconds=round(fin, 2), duration=round(fin - a, 2),
                    covers_text=texto[:200])
        nombrado = tokens and all(t in _norm(texto) for t in tokens[:1]) and any(t in _norm(texto) for t in tokens)
        libres = [m for m in manuales if m not in usadas]
        elegida = None
        if libres and nombrado:  # el audio nombra al protagonista → su foto
            por_nombre = [m for m in libres if any(t in _norm(m.stem) for t in tokens)]
            pool = por_nombre or libres
            elegida = max(pool, key=lambda m: afinidad[i][m])
        elif libres:
            mejor = max(libres, key=lambda m: afinidad[i][m])
            if afinidad[i][mejor] >= UMBRAL_MANUAL:
                elegida = mejor
        if elegida:
            usadas.add(elegida)
            nuevos.append({**base, "type": "imagen_real_x", "source": "manual", "origen": "agregar_imagenes",
                           "imagen": str(elegida.relative_to(carpeta)),
                           "ia_prompt": f"foto manual: {elegida.name}",
                           "scene_description_es": f"[Imagen real X] {elegida.name}"})
        elif (a >= desde > 0) or (web < MAX_WEB and es_concreto(texto, nombre)):   # después de `desde` la búsqueda es gratis: sin tope ni exigir nombre propio
            web += 1
            q = consulta(nombre, texto)
            nuevos.append({**base, "type": "imagen_web", "source": "brave", "origen": "agregar_imagenes",
                           "busqueda": q, "ia_prompt": q,
                           "scene_description_es": f"[Imagen web] buscar en Brave: {q}"})
        else:
            continue
        ultimo = fin
    for k, s in enumerate(nuevos):
        s["segment_id"] = BASE_ID + len(previos) + k
    for k, s in enumerate(citas):
        s["segment_id"] = BASE_ID + 500 + k
    # aquí NO se busca ni se descarga: las fotos se bajan con el botón "Aprobar y armar" (materializar)
    tl["visual_timeline"] = sorted(segs + nuevos, key=lambda s: s["start_seconds"])
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Imágenes reales: {sum(s['type']=='imagen_real_x' for s in nuevos)} manuales, "
          f"{sum(s['type']=='imagen_web' for s in nuevos)} por buscar en la web al aprobar "
          f"({len(manuales)} fotos en imagenes_reales/) · {len(citas)} por personas o marcas nombradas")
    return nuevos


def _clip_desde_imagen(img, sal, dur):
    from PIL import Image
    from zoompan_clip import make_zoompan
    w, h = Image.open(img).size
    if w / h >= 1.7:       # ya es panorámica (16:9 o más ancha): llena la pantalla con un zoom suave (el de 1.5 cortaba las caras)
        return make_zoompan(img, sal, dur, direction="down", zoom=1.12)
    # vertical o casi cuadrada (4:3…): fondo desenfocado + foto entera al centro (no se cortan las caras)
    fps, n = 30, int(dur * 30)
    vf = ("[0:v]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,boxblur=30:5[bg];"
          "[0:v]scale=-2:640[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
          f"zoompan=z='1+0.08*on/{n}':d={n}:s=1280x720:fps={fps},format=yuv420p")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(img), "-filter_complex", vf,
                        "-t", str(dur), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", str(sal)])
    return r.returncode == 0


def materializar(carpeta):
    """Tras la aprobación: descarga la imagen de Brave (la que mejor encaja por CLIP) y anima cada tipo."""
    carpeta = pathlib.Path(carpeta).resolve()
    tl_p = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8"))
    out = carpeta / "03-imagenes"
    out.mkdir(exist_ok=True)
    cand = carpeta / "web_candidatas"
    cand.mkdir(exist_ok=True)
    hechos = 0
    import validar_fotos
    validar_fotos.validar(carpeta, tl)      # siempre: fotos de la carpeta para el personaje, sin repetidas ni malas
    # la espera de red (buscar y bajar candidatas) va en paralelo, 6 búsquedas a la vez; elegir con CLIP y animar sigue en orden
    pend = [s for s in tl["visual_timeline"] if s.get("type") == "imagen_web" and not (s.get("imagen") and (carpeta / s["imagen"]).exists())
            and not sorted(cand.glob(f"{_prefijo(s)}_?.jpg")) and not (out / f"imagen_{s['type']}_{s['segment_id']}.mp4").exists()]
    if len(pend) > 1:
        import fuentes_gratis
        from concurrent.futures import ThreadPoolExecutor
        from generar_clips_remotion import _nombre_personaje
        nom = _nombre_personaje(carpeta)

        def _bajar(s):
            try:
                fuentes_gratis.buscar(s["busqueda"], cand, _prefijo(s), 6, personaje="" if s.get("mencion") else nom)
            except Exception as e:
                print(f"  ⚠ búsqueda web falló ({s.get('busqueda', '')[:40]}): {str(e)[:60]}")
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(_bajar, pend))
    for s in tl["visual_timeline"]:
        if s.get("type") not in TIPOS:
            continue
        sal = out / f"imagen_{s['type']}_{s['segment_id']}.mp4"
        if sal.exists():
            s["clip_path"] = str(sal); continue
        img = None
        if s["type"] == "imagen_real_x":
            img = carpeta / s["imagen"]
        elif s.get("imagen") and (carpeta / s["imagen"]).exists():
            img = carpeta / s["imagen"]      # la elegida (gratis o la de "Buscar otra")
        else:
            buscar_gratis(carpeta, s)
            img = carpeta / s["imagen"] if s.get("imagen") else None
        if False:
            from buscar_imagenes import brave_search, score_result, download, get_key
            from clip_semantico import puntuar_imagenes
            from PIL import Image
            rutas = sorted(cand.glob(f"i{s['segment_id']}_*.jpg"))
            if not rutas:
                try:
                    res = [r for r in brave_search(s["busqueda"], get_key(), 12) if score_result(r) >= 0][:6]
                except Exception as e:
                    print(f"  ⚠ Brave falló ({s['busqueda']}): {str(e)[:80]}"); continue
                for k, r in enumerate(res):
                    try:
                        download(r["properties"]["url"], cand / f"i{s['segment_id']}_{k}.jpg")
                    except Exception:
                        pass
                rutas = sorted(cand.glob(f"i{s['segment_id']}_*.jpg"))
            rutas = [r for r in rutas if min(Image.open(r).size) >= 600]
            if rutas:
                fila = puntuar_imagenes([dict(texto=s["covers_text"], rutas=[str(r) for r in rutas])])[0]
                img = rutas[max(range(len(rutas)), key=lambda i: fila[i])]
        if img and _clip_desde_imagen(img, sal, s["duration"]):
            s["clip_path"] = str(sal); hechos += 1
        else:
            print(f"  ⚠ sin imagen para {s['type']} {s['segment_id']}")
    # sin imagen no hay tarjeta: se quita y el hueco lo llena el relleno (si no, el render se detiene)
    tl["visual_timeline"] = [s for s in tl["visual_timeline"] if s.get("type") not in ("imagen_web", "imagen_real_x")
                             or (s.get("clip_path") and pathlib.Path(s["clip_path"]).exists())]
    tl_p.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    import plano_texto
    plano_texto.dibujar(carpeta)
    try:      # el marco se pone ahora: la card del dashboard ya muestra lo mismo que saldrá en el render
        import enmarcar_flow
        enmarcar_flow.enmarcar_web(carpeta)
    except Exception as e:
        print(f"  ⚠ sin marco en las imágenes web ({str(e)[:100]})")
    print(f"Imágenes reales materializadas: {hechos}")


def adelantar(carpeta):
    """Busca, baja y revisa las fotos web mientras se hace lo demás. No escribe timeline.json: `materializar` encuentra todo listo."""
    import time, validar_fotos
    carpeta = pathlib.Path(carpeta).resolve()
    for _ in range(5):
        try:
            tl = json.loads((carpeta / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))
            break
        except ValueError:      # otro paso lo está guardando en este instante
            time.sleep(1)
    else:
        return
    validar_fotos.validar(carpeta, tl, ensayo=True)


if __name__ == "__main__":
    c = sys.argv[1]
    if "--adelantar" in sys.argv:
        adelantar(c); sys.exit()
    desde = float(sys.argv[sys.argv.index("--desde") + 1]) if "--desde" in sys.argv else 0.0
    materializar(c) if "--materializar" in sys.argv else proponer(c, desde)

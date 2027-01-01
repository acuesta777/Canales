#!/usr/bin/env python3
"""tramos_protagonista.py — en qué segundos del video de referencia sale el PROTAGONISTA (y no carros, relojes, yates, ciudades ni otra gente).

Primero se quedan los tramos en que lo principal es gente; de esos, solo los que muestran su cara según caras_protagonista.py (compara con fotos_protagonista/).
Si no hay al menos 5 fotos suyas con cara, se avisa y vale cualquier tramo con gente.
Mira un fotograma cada 2 s en láminas de 50 con el juez de imágenes de la app (juez_vision). Se hace una vez por video de referencia: 05-montaje/tramos_protagonista.json. Lo ya usado de relleno queda en clips/_tramos_usados.json, para no repetirlo.

  python3 tramos_protagonista.py <carpeta>
"""
import json, pathlib, random, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

PASO, POR_LAMINA, COLS, ANCHO = 2.0, 50, 10, 192
PROMPT = """Los fotogramas numerados son de un video documental. Clasifica cada uno por lo que se VE, sin decir quién es nadie:
"p" = una o varias personas adultas son claramente lo principal (hablando, cantando, posando, caminando, en un acto)
"o" = lo principal es otra cosa: carro, reloj, yate, avión, dinero, casa o interior sin gente, ciudad, paisaje, objeto, texto, logo, niños, multitud lejana
Si dudas, es "o". Aparte, di en cuáles se ve ALGUNA letra o número escrito en la imagen, aunque sea manuscrito, cortado, pequeño o de un logo o cartel
(no cuentes el número amarillo de la esquina).
Responde SOLO un JSON: {"p": [números que son "p"], "letras": [números con algo escrito]}"""
PROMPT_FILTRO = """Los fotogramas numerados son de un video documental. El editor NO quiere clips que contengan esto: «{texto}».
Di en cuáles se ve claramente alguna de esas cosas como parte importante de la imagen. No cuentes lo que apenas se adivina al fondo
detrás de una persona.
Responde SOLO un JSON: {{"si": [números]}}"""


def _referencia(carpeta):
    m = json.loads((carpeta / "metadata.json").read_text(encoding="utf-8")) if (carpeta / "metadata.json").exists() else {}
    ref = pathlib.Path(m.get("referencia_mp4") or "")
    return ref if ref.is_file() else next(iter(sorted((carpeta / "yt_busqueda").glob("*_720.mp4"))), None)


def _laminas(ref, tmp):
    """Láminas JPG con los fotogramas numerados. -> [(archivo, primer número, cuántos)]"""
    from PIL import Image, ImageDraw, ImageFont
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ref), "-vf", f"fps=1/{PASO},scale={ANCHO}:-2", f"{tmp}/f%05d.jpg"], check=True)
    cuadros = sorted(pathlib.Path(tmp).glob("f*.jpg"))
    alto, letra = Image.open(cuadros[0]).height, ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 24)
    out = []
    for k in range(0, len(cuadros), POR_LAMINA):
        parte = cuadros[k:k + POR_LAMINA]
        img = Image.new("RGB", (ANCHO * COLS, alto * -(-len(parte) // COLS)), "white")
        d = ImageDraw.Draw(img)
        for n, f in enumerate(parte):
            x, y = n % COLS * ANCHO, n // COLS * alto
            img.paste(Image.open(f), (x, y))
            d.rectangle((x, y, x + 34, y + 27), fill="black")
            d.text((x + 3, y + 1), str(n + 1), fill="yellow", font=letra)
        salida = pathlib.Path(tmp) / f"lamina_{k:05d}.jpg"
        img.save(salida, quality=90)
        out.append((salida, k, len(parte)))
    return out


def _preguntar(ref, prompt, claves):
    """Pasa las láminas del video al juez de imágenes. -> una lista por lámina ([segundos] por cada clave; None si esa lámina falló)."""
    import juez_vision
    clave = juez_vision.clave()

    def mirar(lamina):
        img, primero, cuantos = lamina
        for _ in range(2):
            try:
                r = juez_vision.juzgar_api(img, prompt, clave) if clave else juez_vision.juzgar_cli(img, prompt)
                return [[(primero + int(n) - 0.5) * PASO for n in r[k] if 1 <= int(n) <= cuantos] for k in claves]
            except (Exception, SystemExit) as e:
                error = str(e)[:120]
        print(f"  ⚠ una lámina sin revisar ({error})", flush=True)
        return None
    with tempfile.TemporaryDirectory(prefix="protagonista_") as tmp:
        with ThreadPoolExecutor(6) as ex:
            return list(ex.map(mirar, _laminas(ref, tmp)))


def filtro(carpeta):
    """Lo que el usuario escribió en la casilla «Filtrar clips que contengan» del paso 10 (metadata.json → filtrar_clips). "" = no se filtra nada."""
    f = pathlib.Path(carpeta) / "metadata.json"
    return " ".join(str(json.loads(f.read_text(encoding="utf-8")).get("filtrar_clips") or "").split()) if f.exists() else ""


_fallidos = {}


def filtrados(carpeta):
    """Segundos del video de referencia donde se ve algo de lo que el usuario pidió filtrar. Se mira una vez por video y texto: 05-montaje/clips_filtrados.json."""
    c = pathlib.Path(carpeta).resolve()
    ref, texto = _referencia(c), filtro(c)
    if not ref or not texto:
        return []
    f, huella = c / "05-montaje" / "clips_filtrados.json", [ref.stat().st_size, int(ref.stat().st_mtime), texto.lower()]
    if f.exists() and (d := json.loads(f.read_text(encoding="utf-8"))).get("huella") == huella:
        return d["segundos"]
    if (str(c), *huella) in _fallidos:
        return _fallidos[(str(c), *huella)]
    partes = _preguntar(ref, PROMPT_FILTRO.format(texto=texto), ("si",))
    s = sorted(t for p in partes if p for t in p[0])
    if None in partes:      # no se guarda: el próximo armado lo vuelve a mirar
        print("  ⚠ el filtro de clips quedó incompleto: puede colarse alguno", flush=True)
        _fallidos[(str(c), *huella)] = s
    else:
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps({"huella": huella, "segundos": s}, ensure_ascii=False), encoding="utf-8")
    print(f"  Filtrar clips que contengan «{texto}»: {len(s) * PASO:.0f} s del video de referencia fuera", flush=True)
    return s


def segundos(carpeta):
    """Segundos (centro de cada fotograma mirado) en que lo principal es gente. [] si no hay video de referencia."""
    return mirado(carpeta).get("segundos", [])


def mirado(carpeta):
    """{"segundos": los de gente, "letras": los que tienen algo escrito}"""
    c = pathlib.Path(carpeta).resolve()
    ref, cache = _referencia(c), c / "05-montaje" / "tramos_protagonista.json"
    if not ref:
        return {}
    huella = [ref.stat().st_size, int(ref.stat().st_mtime)]
    if cache.exists() and (d := json.loads(cache.read_text(encoding="utf-8"))).get("huella") == huella and "letras" in d:
        return _con_caras(c, ref, d, cache)
    partes = _preguntar(ref, PROMPT, ("p", "letras"))
    s, letras = (sorted(t for p in partes if p for t in p[k]) for k in (0, 1))
    if None not in partes:      # si falló alguna, la próxima vez se mira de nuevo
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps({"huella": huella, "segundos": s, "letras": letras}), encoding="utf-8")
    print(f"  Tramos con gente en el video de referencia: {len(s) * PASO:.0f} s", flush=True)
    return _con_caras(c, ref, {"huella": huella, "segundos": s, "letras": letras}, cache if None not in partes else None)


def _con_caras(c, ref, d, cache):
    """Añade a lo mirado el parecido de cada segundo con el protagonista ("caras": {segundo: parecido}, "limite"). Se hace una vez por
    video de referencia y juego de fotos. Si falla, NO se guarda y se avisa."""
    import caras_protagonista
    fotos = sorted(f"{p.name}|{p.stat().st_size}" for p in (c / "fotos_protagonista").glob("*") if p.is_file())
    if d.get("caras_de") == fotos:
        return d
    try:
        with tempfile.TemporaryDirectory(prefix="caras_") as tmp:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ref), "-vf", f"fps=1/{PASO},scale=960:-2", "-q:v", "3", f"{tmp}/%05d.jpg"], check=True)
            r = caras_protagonista.parecidos(c, sorted(pathlib.Path(tmp).glob("*.jpg")))
    except Exception as e:
        print(f"  ⚠ no se pudieron comparar las caras ({str(e)[:120]}): vale cualquier tramo con gente", flush=True)
        return d
    d = {**d, "caras_de": fotos, "limite": r.get("limite"), "caras": {str((int(n[:5]) - 0.5) * PASO): x for n, x in r.get("cuadros", {}).items()}}
    if cache:
        cache.write_text(json.dumps(d), encoding="utf-8")
    print(f"  Sale el protagonista en {sum(x >= d['limite'] for x in d['caras'].values()) * PASO:.0f} s del video de referencia" if d["limite"]
          else "  ⚠ hay menos de 5 fotos suyas con cara: no se comprueba quién sale", flush=True)
    return d


def sale(d, desde, hasta):
    """¿Sale el protagonista entre esos segundos? None = no se pudo comprobar. Sí = se le ve la cara en más de la mitad de los fotogramas
    mirados y en ninguno la cara principal es claramente de otro (así no se cuela un corte a un médico o a un político)."""
    if not d.get("limite"):
        return None
    ts = [t for t in (k * PASO + PASO / 2 for k in range(int(desde // PASO), int(hasta // PASO) + 1)) if desde - 0.5 <= t <= hasta + 0.5]
    x = [d["caras"].get(str(t)) for t in ts]
    return bool(x) and sum(v is not None and v >= d["limite"] for v in x) > len(x) / 2 and not any(v is not None and v < d["limite"] - 0.05 for v in x)


def clase(d, fuera, desde, hasta):
    """Qué es ese tramo para el relleno: "el" = sale el protagonista (vale de lado, con gafas, de joven o de lejos); "otro" = un lugar, una cosa o
    gente sin cara clara; None = no se usa: la cara principal es claramente de otra persona o tiene algo de lo que el usuario pidió filtrar."""
    if any(desde - PASO / 2 <= t <= hasta + PASO / 2 for t in fuera):
        return None
    ts = [t for t in (k * PASO + PASO / 2 for k in range(int(desde // PASO), int(hasta // PASO) + 1)) if desde - 0.5 <= t <= hasta + 0.5]
    gente = bool(ts) and all(t in d.get("segundos", []) for t in ts)
    if not d.get("limite"):      # sin fotos suyas no se puede comparar: vale la gente
        return "el" if gente else "otro"
    x = [d["caras"].get(str(t)) for t in ts]
    if any(v is not None and v < d["limite"] - 0.05 for v in x):
        return None
    return "el" if gente and any(v is not None for v in x) else "otro"


def con_letras(clip):
    """¿El clip salió de un tramo del video de referencia donde se ve algo escrito? Lee lo ya mirado (no vuelve a mirar). El lector de
    letras del Mac no ve la letra manuscrita ni la cortada, y esos clips quedaban en espejo con el texto al revés."""
    d, desde, dur = origen(clip)
    return bool(d) and any(desde - PASO <= t <= desde + dur + PASO for t in d.get("letras", []))


def origen(clip):
    """(lo mirado, segundo de inicio, duración) si el clip se cortó del video de referencia; ({}, 0, 0) si no."""
    clip, nada = pathlib.Path(clip), ({}, 0, 0)
    c = next((p for p in clip.parents if (p / "05-montaje").is_dir()), None)
    f = c / "05-montaje" / "tramos_protagonista.json" if c else None
    if not f or not f.exists():
        return nada
    if clip.name in (u := usados(c)):
        desde, dur = u[clip.name]
    elif m := re.match(r"buscado_(.+)_(\d+)\.mp4$", clip.name):      # buscado en el mismo video que sirve de referencia: mismo segundero
        def largo(v):
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)], capture_output=True, text=True).stdout.strip()
            return float(r) if r else 0.0
        ref, otro = _referencia(c), c / "yt_busqueda" / f"{m[1]}_720.mp4"
        if not ref or not otro.exists() or abs(largo(ref) - largo(otro)) > 2:
            return nada
        desde, dur = float(m[2]), 8.0
    else:
        return nada
    return json.loads(f.read_text(encoding="utf-8")), desde, dur


def rachas(segs):
    """Tramos seguidos [desde, hasta] en que todos los fotogramas mirados son de gente."""
    out = []
    for t in segs:
        if out and t - out[-1][1] <= PASO + 0.01:
            out[-1][1] = t
        else:
            out.append([t, t])
    return out


def usados(carpeta):
    f = pathlib.Path(carpeta) / "clips" / "_tramos_usados.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def anotar(carpeta, nombre, desde, dur):
    f = pathlib.Path(carpeta) / "clips" / "_tramos_usados.json"
    f.write_text(json.dumps({**usados(carpeta), nombre: [round(desde, 2), round(dur, 2)]}), encoding="utf-8")


def olvidar(carpeta, nombre):
    f = pathlib.Path(carpeta) / "clips" / "_tramos_usados.json"
    f.write_text(json.dumps({k: v for k, v in usados(carpeta).items() if k != nombre}), encoding="utf-8")


def _buscados(carpeta, ref):
    """[(segundo, duración)] del video de referencia ya usados por los clips buscados: sin esto la misma toma salía dos veces."""
    f = pathlib.Path(carpeta) / "clips" / "google" / "_buscados.json"
    if not f.exists():
        return []
    def largo(v):
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)], capture_output=True, text=True).stdout.strip()
        return float(r) if r else 0.0
    por_video, suyo = {}, largo(ref)
    for n in set(json.loads(f.read_text(encoding="utf-8")).values()):
        if m := re.match(r"buscado_(.+)_(\d+)\.mp4$", n):
            por_video.setdefault(m[1], []).append((float(m[2]), 8.0))
    return [x for vid, xs in por_video.items() if (v := pathlib.Path(carpeta) / "yt_busqueda" / f"{vid}_720.mp4").exists() and abs(largo(v) - suyo) <= 2 for x in xs]


def tramo(carpeta, dur, semilla, cual="el"):
    """Un inicio (s) sin usar de un tramo de esa clase (ver `clase`) durante `dur` s seguidos; None si ya no queda."""
    import letreros, tele_referencia
    c = pathlib.Path(carpeta).resolve()
    ref = _referencia(c)
    if not ref:
        return None
    ya = list(usados(c).values()) + _buscados(c, ref)
    escrito = letreros.segundos(ref, c)      # «¡Adiós al Puma!» y otros letreros del video ajeno: esos tramos no se cortan
    tele = tele_referencia.segundos(ref, c)
    d0, fuera = mirado(c), filtrados(c)
    gente, fin = d0.get("segundos", []), letreros.largo(ref)
    if cual == "otro":      # todo el video menos lo que es de gente, más la gente sin cara clara
        gente = [k * PASO + PASO / 2 for k in range(int(fin // PASO))]
    libres = []
    for a, b in rachas(gente):
        d = max(a - 0.4, 0)
        while d + dur <= min(b + 0.6, fin - 0.3):
            if not any(d < x + n and d + dur > x for x, n in ya) and not tele_referencia.hay(tele, d, d + dur) and not letreros.hay(escrito, d, d + dur) and clase(d0, fuera, d, d + dur) == cual:
                libres.append(d)
                if cual == "el":
                    break      # el primero que cabe en cada racha: así entran más clips (100 en vez de 91 en la prueba)
                d += dur
            d += 0.5
    return random.Random(semilla).choice(libres) if libres else None


LEJOS = 300      # s: un tramo repetido vuelve a salir como mínimo 5 minutos después (o antes) de la otra vez


def _cuando(carpeta, nombre):
    """Segundo de NUESTRO video en que sale ese clip. Los reemplazos llevan un número que no es su segundo: se anota aparte."""
    f = pathlib.Path(carpeta) / "clips" / "_tramos_cuando.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    m = re.match(r"medida_gente_(\d+)_", nombre)
    return d.get(nombre, int(m[1]) / 10 if m and int(m[1]) < 900000 else None)


def anotar_cuando(carpeta, nombre, cuando):
    f = pathlib.Path(carpeta) / "clips" / "_tramos_cuando.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    f.write_text(json.dumps({**d, nombre: cuando}), encoding="utf-8")


FORMAS = ("collage", "yt", "fotograma")      # de un mismo clip salen hasta 3 planos distintos: en su marco, normal y una foto suya animada


def _formas(carpeta):
    f = pathlib.Path(carpeta) / "clips" / "_tramos_formas.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def anotar_forma(carpeta, nombre, forma, repetido=False):
    f = pathlib.Path(carpeta) / "clips" / "_tramos_formas.json"
    f.write_text(json.dumps({**_formas(carpeta), nombre: [forma, repetido]}), encoding="utf-8")


def forma_repetida(carpeta, nombre):
    """La forma en que tiene que salir un clip repetido (la que aún no se usó), o None si el clip es nuevo."""
    forma, rep = _formas(carpeta).get(nombre, (None, False))
    return forma if rep else None


def _usos(c):
    """{inicio en el video de referencia: [(largo, segundo de nuestro video, forma)]} de todo lo ya cortado, también los clips buscados por la frase."""
    import letreros
    formas, out = _formas(c), {}
    for n, (desde, largo) in usados(c).items():
        out.setdefault(round(desde, 1), []).append((largo, _cuando(c, n), formas.get(n, ("collage", False))[0]))
    f = c / "clips" / "google" / "_buscados.json"
    for cuando, n in (json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}).items():
        ruta = c / "clips" / "google" / n
        if n in formas and ruta.exists() and (o := origen(ruta))[0]:      # en formas = de verdad salió en el relleno
            out.setdefault(round(o[1], 1), []).append((letreros.largo(ruta), float(cuando), formas[n][0]))
    return out


def repetido(carpeta, dur, cuando, semilla, forma="collage", solo=False):
    """Cuando no quedan tramos nuevos: uno del protagonista que ya salió, a 5 minutos o más de cada vez y en una forma que no se haya usado
    (máximo 3 veces: collage, normal y foto animada; la foto, la última). Primero los que menos han salido. Si su primera salida fue una foto
    animada, no se usa más. solo=True: únicamente en esa forma (botón «Rechazar»). -> (inicio, forma) o None."""
    c = pathlib.Path(carpeta).resolve()
    d0, fuera, sirven = mirado(c), filtrados(c), []
    for x, v in _usos(c).items():
        hechas = {f for _l, _t, f in v}
        if "fotograma" in hechas or len(v) >= len(FORMAS) or max(l for l, _t, _f in v) < dur - 0.05:
            continue
        if any(t is None or abs(t - cuando) < LEJOS for _l, t, _f in v) or clase(d0, fuera, x, x + dur) != "el":
            continue
        quedan = [f for f in dict.fromkeys((forma if forma != "fotograma" else "collage", "collage", "yt")) if f not in hechas] or ["fotograma"]
        if solo and quedan[0] != forma:
            continue
        sirven.append((len(v), x, quedan[0]))
    if not sirven:
        return None
    menos = min(n for n, _x, _f in sirven)
    return random.Random(semilla).choice([(x, f) for n, x, f in sirven if n == menos])


if __name__ == "__main__":
    s = segundos(sys.argv[1])
    print(len(rachas(s)), "tramos:", [(round(a), round(b)) for a, b in rachas(s)])

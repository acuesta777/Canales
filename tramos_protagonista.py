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


def segundos(carpeta):
    """Segundos (centro de cada fotograma mirado) en que lo principal es gente. [] si no hay video de referencia."""
    return mirado(carpeta).get("segundos", [])


def mirado(carpeta):
    """{"segundos": los de gente, "letras": los que tienen algo escrito}"""
    import juez_vision
    c = pathlib.Path(carpeta).resolve()
    ref, cache = _referencia(c), c / "05-montaje" / "tramos_protagonista.json"
    if not ref:
        return {}
    huella = [ref.stat().st_size, int(ref.stat().st_mtime)]
    if cache.exists() and (d := json.loads(cache.read_text(encoding="utf-8"))).get("huella") == huella and "letras" in d:
        return _con_caras(c, ref, d, cache)
    clave = juez_vision.clave()

    def mirar(lamina):
        img, primero, cuantos = lamina
        for _ in range(2):
            try:
                r = juez_vision.juzgar_api(img, PROMPT, clave) if clave else juez_vision.juzgar_cli(img, PROMPT)
                return [[(primero + int(n) - 0.5) * PASO for n in r[k] if 1 <= int(n) <= cuantos] for k in ("p", "letras")]
            except (Exception, SystemExit) as e:
                error = str(e)[:120]
        print(f"  ⚠ una lámina sin revisar ({error}): esos segundos no se usan", flush=True)
        return None
    with tempfile.TemporaryDirectory(prefix="protagonista_") as tmp:
        laminas = _laminas(ref, tmp)
        with ThreadPoolExecutor(6) as ex:
            partes = list(ex.map(mirar, laminas))
    s, letras = (sorted(t for p in partes if p for t in p[k]) for k in (0, 1))
    if None not in partes:      # si falló alguna, la próxima vez se mira de nuevo
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(json.dumps({"huella": huella, "segundos": s, "letras": letras}), encoding="utf-8")
    print(f"  Tramos con gente en el video de referencia: {len(s) * PASO:.0f} s; carros, objetos y paisajes fuera", flush=True)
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


def tramo(carpeta, dur, semilla):
    """Un inicio (s) en el que hay gente durante `dur` s seguidos y que no se haya usado; None si ya no queda."""
    import letreros, tele_referencia
    c = pathlib.Path(carpeta).resolve()
    ref = _referencia(c)
    ya = list(usados(c).values()) + (_buscados(c, ref) if ref else [])
    escrito = letreros.segundos(ref, c) if ref else []      # «¡Adiós al Puma!» y otros letreros del video ajeno: esos tramos no se cortan
    tele = tele_referencia.segundos(ref, c) if ref else []
    libres, d0 = [], mirado(c)
    for a, b in rachas(d0.get("segundos", [])):
        d = a - 0.4
        while d + dur <= b + 0.6:
            if d >= 0 and not any(d < x + n and d + dur > x for x, n in ya) and not tele_referencia.hay(tele, d, d + dur) and not letreros.hay(escrito, d, d + dur) and sale(d0, d, d + dur) is not False:
                libres.append(d)
                break      # el primero que cabe en cada racha: así entran más clips (100 en vez de 91 en la prueba)
            d += 0.5
    return random.Random(semilla).choice(libres) if libres else None


if __name__ == "__main__":
    s = segundos(sys.argv[1])
    print(len(rachas(s)), "tramos:", [(round(a), round(b)) for a, b in rachas(s)])

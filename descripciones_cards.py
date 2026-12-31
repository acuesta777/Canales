#!/usr/bin/env python3
"""descripciones_cards.py — qué se VE en cada clip de relleno, para leerlo en su card del dashboard y cazar imágenes que no van.

  python3 descripciones_cards.py <carpeta>     describe los clips de relleno que aún no tienen descripción
Queda en clips/_descripciones.json: {clip: {"que": frase, "sale": true/false/null, "v": tamaño|fecha}}. «sale» = se ve la cara del protagonista
(comparación con sus fotos, tramos_protagonista.sale); null = no se pudo comprobar.
"""
import json, pathlib, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
POR_LAMINA, COLS, ANCHO = 20, 5, 320
PROMPT = """Los fotogramas numerados son de clips distintos. Describe en español lo que se VE en cada uno, en 4 a 10 palabras, concreto
(ejemplo: «hombre canoso de traje canta en un escenario», «dos médicos operan en un quirófano», «auto deportivo rojo en la calle»).
No digas quién es nadie ni inventes lo que no se ve.
Responde SOLO un JSON con todos los números: {"1": "descripción", "2": "descripción"}"""


def base(nombre):
    """El clip que hay dentro del marco: collage_X.mp4 y collage_fotograma_X.mp4 -> X.mp4"""
    for p in ("collage_fotograma_", "collage_"):
        if nombre.startswith(p):
            return nombre[len(p):]
    return nombre


def ruta(carpeta, nombre):
    return next((p for s in ("", "google", "yt", "fotos") if (p := pathlib.Path(carpeta) / "clips" / s / nombre).is_file()), None)


def _version(p):
    return f"{p.stat().st_size}|{int(p.stat().st_mtime)}"


def leer(carpeta):
    f = pathlib.Path(carpeta) / "clips" / "_descripciones.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def faltan(carpeta, nombres, d=None):
    d, out = leer(carpeta) if d is None else d, []
    for b in dict.fromkeys(map(base, nombres)):
        p = ruta(carpeta, b)
        if p and d.get(b, {}).get("v") != _version(p):
            out.append(p)
    return out


def texto(carpeta, nombre, d):
    """Lo que dice la card."""
    b = base(nombre)
    x = d.get(b)
    if not x:
        return "⏳ Mirando qué se ve…"
    marca = {True: "✅ Sale el protagonista · ", False: "⚠ No se confirma al protagonista · "}.get(x["sale"], "")
    return ("📸 Foto del protagonista · " if b.startswith(("medida_foto_", "foto_")) else marca) + x["que"]


def describir(carpeta, nombres):
    import juez_vision, tramos_protagonista
    from PIL import Image, ImageDraw, ImageFont
    carpeta = pathlib.Path(carpeta).resolve()
    clips = faltan(carpeta, nombres)
    if not clips:
        return 0
    clave, letra = juez_vision.clave(), ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 28)
    with tempfile.TemporaryDirectory(prefix="descripciones_") as tmp:
        def cuadro(i):
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clips[i])], capture_output=True, text=True)
            sal = pathlib.Path(tmp) / f"{i:04d}.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{float(r.stdout.strip() or 2) / 2:.2f}", "-i", str(clips[i]), "-frames:v", "1",
                            "-vf", f"scale={ANCHO}:180:force_original_aspect_ratio=decrease,pad={ANCHO}:180:-1:-1", str(sal)])
            return sal

        def lamina(k):
            parte = clips[k:k + POR_LAMINA]
            img = Image.new("RGB", (ANCHO * COLS, 180 * -(-len(parte) // COLS)), "white")
            d = ImageDraw.Draw(img)
            for n in range(len(parte)):
                x, y = n % COLS * ANCHO, n // COLS * 180
                if (f := pathlib.Path(tmp) / f"{k + n:04d}.jpg").exists():
                    img.paste(Image.open(f), (x, y))
                d.rectangle((x, y, x + 40, y + 32), fill="black")
                d.text((x + 4, y + 2), str(n + 1), fill="yellow", font=letra)
            sal = pathlib.Path(tmp) / f"lamina_{k:04d}.jpg"
            img.save(sal, quality=90)
            for _ in range(2):
                try:
                    r = juez_vision.juzgar_api(sal, PROMPT, clave) if clave else juez_vision.juzgar_cli(sal, PROMPT)
                    return {k + int(n) - 1: str(t).strip()[:120] for n, t in r.items() if str(n).isdigit() and 1 <= int(n) <= len(parte)}
                except (Exception, SystemExit) as e:
                    error = str(e)[:120]
            print(f"  ⚠ {len(parte)} clips sin describir: {error}", flush=True)
            return {}
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(cuadro, range(len(clips))))
            hechos = {i: t for r in ex.map(lamina, range(0, len(clips), POR_LAMINA)) for i, t in r.items()}
    d = leer(carpeta)
    for i, t in hechos.items():
        visto, desde, dur = tramos_protagonista.origen(clips[i])
        d[clips[i].name] = {"que": t, "sale": tramos_protagonista.sale(visto, desde, desde + min(dur, 6)) if visto else None, "v": _version(clips[i])}
    f = carpeta / "clips" / "_descripciones.json"
    f.with_suffix(".tmp").write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding="utf-8")
    f.with_suffix(".tmp").replace(f)
    print(f"  Cards descritas: {len(hechos)} de {len(clips)}", flush=True)
    return len(hechos)


_lanzado = {}


def al_dia(carpeta, nombres):
    """Desde el dashboard: si alguna card no tiene descripción, la busca en segundo plano (como mucho una vez cada 3 minutos por video)."""
    import time
    carpeta = pathlib.Path(carpeta).resolve()
    if time.time() - _lanzado.get(carpeta, 0) < 180 or not faltan(carpeta, nombres):
        return
    _lanzado[carpeta] = time.time()
    with open(RAIZ / "logs" / "descripciones_cards.log", "a") as log:
        subprocess.Popen([sys.executable, __file__, str(carpeta)], cwd=RAIZ, stdout=log, stderr=log, start_new_session=True)


if __name__ == "__main__":
    c = pathlib.Path(sys.argv[1]).resolve()
    orden = json.loads((c / "metadata.json").read_text(encoding="utf-8")).get("clips_order", [])
    describir(c, orden)

"""Video de referencia desde tu carpeta de iCloud (yt): se busca el mp4 cuyo nombre contenga el personaje."""
import hashlib, pathlib, subprocess, tempfile, unicodedata

from flask import abort, jsonify, request, send_file

CARPETA = pathlib.Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/yt"
TEXTOS = pathlib.Path(__file__).resolve().parent / "config" / "transcripciones"


def normal(t):
    return " ".join("".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c)).replace("_", " ").split())


def es_local(ref):
    """¿La referencia es un mp4 de la carpeta? (nunca se lee nada de fuera de ella)"""
    if not str(ref).lower().endswith(".mp4"):
        return False
    f = pathlib.Path(ref)
    return f.is_file() and CARPETA.resolve() in f.resolve().parents


def buscar(nombre):
    q = normal(nombre)
    if len(q) < 3:
        return []
    unos = {}                       # el mismo video repetido en _backup sale una vez (gana el de la carpeta principal)
    for f in sorted(CARPETA.rglob("*.mp4"), key=lambda f: -len(f.parts)):
        if q in normal(f.stem):
            unos[normal(f.stem)] = {"nombre": f.stem, "ruta": str(f)}
    return sorted(unos.values(), key=lambda v: v["nombre"], reverse=True)[:20]


def vista():
    try:
        return jsonify(videos=buscar(request.args.get("q", "")), error="")
    except OSError as e:
        return jsonify(videos=[], error=f"No pude leer la carpeta de iCloud: {e}")


def ver():
    """El mp4 por trozos: el navegador solo baja lo que se mira."""
    ruta = request.args.get("f", "")
    if not es_local(ruta):
        abort(404)
    return send_file(ruta, mimetype="video/mp4", conditional=True)


def lista(valor):
    """La casilla de referencia admite varios videos, uno por línea (mp4 de iCloud o URL de YouTube)."""
    return [l.strip() for l in str(valor).splitlines() if l.strip()]


def transcribir(ruta):
    """El texto de un mp4 con Whisper en este Mac (gratis; tarda). Se guarda para no repetirlo."""
    guardado = TEXTOS / (hashlib.sha1(ruta.encode("utf-8")).hexdigest()[:16] + ".txt")
    if not guardado.exists():
        with tempfile.TemporaryDirectory() as tmp:
            r = subprocess.run(["whisper", ruta, "--model", "small", "--language", "es", "--output_format", "txt",
                                "--output_dir", tmp, "--fp16", "False"], capture_output=True, text=True, timeout=7200)
            txt = next(pathlib.Path(tmp).glob("*.txt"), None)
            if r.returncode or not txt:
                raise RuntimeError("Whisper no pudo transcribir el video: " + r.stderr[-200:])
            TEXTOS.mkdir(parents=True, exist_ok=True)
            guardado.write_text(txt.read_text(encoding="utf-8"), encoding="utf-8")
    return " ".join(guardado.read_text(encoding="utf-8").split()[:8000])

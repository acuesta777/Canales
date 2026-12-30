#!/usr/bin/env python3
"""tele_referencia.py — segundos del video de referencia que YA traen un televisor dibujado alrededor de la imagen.

Esos tramos no se usan de relleno: el televisor es un marco nuestro con cupo (5 por video, 1 en prueba) y los del referente no se podían contar.
Mira un fotograma por segundo con CLIP (local, sin créditos). Caché: <carpeta>/05-montaje/televisores_referencia.json.

  python3 tele_referencia.py <video.mp4> <carpeta>
"""
import json, os, pathlib, subprocess, sys, tempfile

PASO = 1.0      # en videos de más de 10 min, el doble (para no tardar)
TELE = ["an old vintage CRT television set with knobs showing a picture on its screen", "a retro TV set in a dark room"]
OTRO = ["a photo of a man", "a person speaking in an interview", "a singer on a stage", "a family photo", "a landscape or a city",
        "a document or a newspaper", "a hospital", "a crowd of people", "a photo of a woman", "an object on a table"]
MARGEN = 0.01      # cuánto más se tiene que parecer a un televisor que a cualquier otra cosa


def puntajes(video, hasta=None):
    """[(segundo, parecido a televisor - parecido a lo demás)]"""
    from clip_semantico import matriz
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]))
    paso = PASO if min(hasta or dur, dur) <= 600 else 2 * PASO
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-y", "-v", "error", *(["-t", str(hasta)] if hasta else []), "-i", str(video),
                        "-vf", f"fps=1/{paso},scale=320:-2", f"{tmp}/%06d.jpg"], check=True)
        rutas = sorted(str(p) for p in pathlib.Path(tmp).glob("*.jpg"))
        if not rutas:
            return []
        m = matriz(TELE + OTRO, rutas)
    n = len(TELE)
    return [((i + 0.5) * paso, max(f[i] for f in m[:n]) - max(f[i] for f in m[n:])) for i in range(len(rutas))]


def segundos(video, carpeta, hasta=None):
    """Segundos con televisor. Si algo falla devuelve [] (no frena el armado) y lo avisa."""
    video, cache_p = pathlib.Path(video), pathlib.Path(carpeta) / "05-montaje" / "televisores_referencia.json"
    hasta = hasta or float(os.environ.get("CLIPS_HASTA") or 0) or None
    huella = [video.stat().st_size, int(video.stat().st_mtime), hasta or 0]
    try:
        cache = json.loads(cache_p.read_text(encoding="utf-8"))
    except Exception:
        cache = {}
    if cache.get(video.name, {}).get("huella") == huella:
        return cache[video.name]["segundos"]
    try:
        s = [t for t, p in puntajes(video, hasta) if p >= MARGEN]
    except Exception as e:
        print(f"  ⚠ no pude buscar televisores en {video.name[:40]}: {str(e)[:120]}", flush=True)
        return []
    cache[video.name] = {"huella": huella, "segundos": s}
    cache_p.parent.mkdir(exist_ok=True)
    cache_p.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    print(f"  Televisores dentro del video de referencia {video.name[:40]}: {len(s)} s que no se usan de relleno", flush=True)
    return s


def hay(segs, desde, hasta, aire=1.0):
    return any(desde - aire <= t <= hasta + aire for t in segs)


if __name__ == "__main__":
    print(segundos(sys.argv[1], sys.argv[2]))

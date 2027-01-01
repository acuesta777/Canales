"""clip_estatico.py — Un clip de YouTube que en realidad es una foto quieta (casi sin movimiento) se anima como las imágenes: se toma un fotograma y se le da zoom + paneo
(zoompan_clip.make_zoompan, z=1.5 fijo). Así ningún collage se ve estático. El clip animado va a clips/_animados/<nombre> (el original no se toca).

  python3 clip_estatico.py clip.mp4 [clip2.mp4 ...]      # imprime el movimiento de cada clip
"""
import hashlib, pathlib, subprocess, sys, tempfile

from PIL import Image, ImageChops, ImageStat

MINIMO = 4.0      # movimiento medio (0-255) por debajo del cual el clip se considera foto quieta


def _dur(clip):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)]).decode().strip())


def movimiento(clip):
    """Diferencia media entre 5 fotogramas repartidos por el clip (en gris, 160 px). Foto quieta ≈ 0-3; video real, bastante más."""
    clip = pathlib.Path(clip)
    dur = _dur(clip)
    with tempfile.TemporaryDirectory() as tmp:
        ims = []
        for i, f in enumerate((.1, .3, .5, .7, .9)):
            p = f"{tmp}/f{i}.png"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * f:.2f}", "-i", str(clip), "-frames:v", "1", "-vf", "scale=160:-2", p], check=True)
            ims.append(Image.open(p).convert("L"))
        difs = [ImageStat.Stat(ImageChops.difference(a, b)).mean[0] for a, b in zip(ims, ims[1:])]
    return sum(difs) / len(difs)


def _marcos(clip, f):
    dur = _dur(clip)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * f:.2f}", "-i", str(clip), "-frames:v", "1", "-vf", "scale=160:90", f"{tmp}/a.png"], check=True)
        return Image.open(f"{tmp}/a.png").convert("L").copy()


def _dif(a, b):
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


def parece_zoom(clip):
    """Menor diferencia entre el fotograma del 90 % y el del 10 % ampliado/recortado (zoom y paneo). Una foto con zoom lento casi coincide (≈4);
    un video con gente moviéndose (aunque la cámara esté quieta) no (≥5,5)."""
    a, b = _marcos(clip, .1), _marcos(clip, .9)
    W, H = a.size
    mejor = 1e9
    for k in range(15):
        s = 1 + k * .025
        cw, ch = int(W / s), int(H / s)
        for oy in (0, (H - ch) // 2, H - ch):
            for ox in (0, (W - cw) // 2, W - cw):
                mejor = min(mejor, _dif(a.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.BILINEAR), b))
    return mejor


def es_estatico(clip):
    """Foto quieta = casi sin movimiento Y el fotograma final es el inicial con zoom/paneo. Un video con poco movimiento (entrevista, cámara fija) NO cuenta."""
    try:
        if movimiento(clip) >= MINIMO or parece_zoom(clip) >= 4.6:
            return False
        import clip_movimiento
        return clip_movimiento.es_foto(clip) is not False      # alguien se mueve, aunque sea poco: es video y no se congela
    except Exception:
        return False


def animado(clip):
    """El clip tal cual si tiene movimiento; si es una foto quieta, un clip nuevo (zoom + paneo) de la misma duración. Si algo falla devuelve el original."""
    clip = pathlib.Path(clip)
    out = clip.parent / "_animados" / clip.name
    if out.exists() and out.stat().st_size > 0:
        return out
    if not es_estatico(clip):
        return clip
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import zoompan_clip
        out.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            jpg = pathlib.Path(tmp) / "f.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{_dur(clip) * .5:.2f}", "-i", str(clip), "-frames:v", "1", "-q:v", "2", str(jpg)], check=True)
            idx = int(hashlib.md5(clip.name.encode()).hexdigest()[:4], 16)
            if zoompan_clip.make_zoompan(jpg, out, _dur(clip), index=idx) and out.exists():
                return out
    except Exception:
        pass
    return clip


if __name__ == "__main__":
    for c in sys.argv[1:]:
        print(f"{movimiento(c):6.2f}  {'ESTÁTICO' if es_estatico(c) else 'ok      '}  {c}")

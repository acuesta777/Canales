#!/usr/bin/env python3
"""collage_marcos.py — «YT en collage» con diseño variado: el clip de YT dentro de un marco, sobre un fondo oscuro que cambia en cada uno.

Cada collage combina 3 cosas que cambian: FONDO (cuadrícula, pececitos, puntos, rayas, rombos, ondas, estrellas, escamas),
PALETA oscura (nada rosado ni verde; pedido del usuario) y MARCO (foquitos amarillos, neón, polaroid, cinta de película, doble borde, tele, simple),
más el tamaño y la posición del recuadro. Dos seguidos nunca comparten fondo ni marco ni color. Sin etiqueta.

  python3 collage_marcos.py --muestras carpeta_salida clip.mp4     (PNG de ejemplo)
"""
import hashlib, math, pathlib, random, subprocess, sys

from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 1920, 1080, 30
FFMPEG = "/opt/homebrew/bin/ffmpeg"
# (fondo, fondo2, trazo claro, acento del marco)
PALETAS = {
    "negro":    ((10, 10, 12), (34, 36, 42), (210, 214, 222), (255, 200, 40)),
    "marino":   ((8, 22, 56), (24, 62, 124), (96, 172, 255), (255, 210, 60)),
    "grafito":  ((22, 24, 30), (54, 58, 68), (200, 205, 215), (255, 130, 60)),
    "rojo":     ((58, 8, 12), (122, 22, 30), (236, 96, 84), (255, 216, 100)),
    "morado":   ((28, 14, 60), (72, 42, 132), (172, 132, 255), (255, 192, 52)),
    "petroleo": ((8, 34, 48), (20, 78, 98), (92, 192, 222), (255, 182, 62)),
    "cafe":     ((34, 20, 12), (82, 52, 30), (212, 152, 92), (242, 204, 122)),
}
FONDOS = ["cuadricula", "peces", "puntos", "rayas", "rombos", "ondas", "estrellas", "escamas"]
MARCOS = ["foquitos", "neon", "polaroid", "cinta", "doble", "tele", "simple"]


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def fondo(estilo, paleta, rng):
    c1, c2, tr, _ = PALETAS[paleta]
    im = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(im, "RGBA")
    if estilo == "cuadricula":
        paso = rng.choice([60, 80, 100])
        for x in range(0, W, paso):
            d.line([(x, 0), (x, H)], fill=(*tr, 70), width=2)
        for y in range(0, H, paso):
            d.line([(0, y), (W, y)], fill=(*tr, 70), width=2)
    elif estilo == "peces":
        paso = rng.choice([84, 100])
        for j, y in enumerate(range(20, H + paso, paso)):
            for x in range(-paso, W + paso, paso):
                xx, yy = x + (paso // 2 if j % 2 else 0), y
                col = (*_mix(c2, tr, .35), 255)
                d.ellipse([xx - 22, yy - 11, xx + 14, yy + 11], fill=col)                   # cuerpo
                d.polygon([(xx + 10, yy), (xx + 30, yy - 12), (xx + 30, yy + 12)], fill=col)  # cola
                d.ellipse([xx - 14, yy - 4, xx - 9, yy + 1], fill=(*c1, 255))                # ojo
    elif estilo == "puntos":
        paso = rng.randint(40, 56)
        for j, y in enumerate(range(0, H + paso, paso)):
            for x in range(-paso, W + paso, paso):
                xx = x + (paso // 2 if j % 2 else 0)
                d.ellipse([xx - 6, y - 6, xx + 6, y + 6], fill=(*tr, 90))
    elif estilo == "rayas":
        ancho, paso = rng.randint(30, 60), rng.randint(110, 170)
        for x in range(-H, W + H, paso):
            d.polygon([(x, 0), (x + ancho, 0), (x + ancho - H, H), (x - H, H)], fill=(*c2, 255))
    elif estilo == "rombos":
        paso = rng.choice([110, 140])
        for j, y in enumerate(range(0, H + paso, paso)):
            for x in range(-paso, W + paso, paso):
                xx = x + (paso // 2 if j % 2 else 0)
                d.polygon([(xx, y - paso // 2 + 8), (xx + paso // 2 - 8, y), (xx, y + paso // 2 - 8), (xx - paso // 2 + 8, y)], outline=(*tr, 110), fill=(*c2, 255))
    elif estilo == "ondas":
        for k, y0 in enumerate(range(-40, H + 80, 90)):
            amp, fase = rng.randint(24, 46), rng.random() * 6
            pts = [(x, y0 + amp * math.sin(x / 150 + fase + k)) for x in range(0, W + 20, 20)]
            d.polygon(pts + [(W, H + 200), (0, H + 200)], fill=(*_mix(c1, c2, k / 12), 255))
    elif estilo == "estrellas":
        for _ in range(170):
            x, y, r = rng.randint(0, W), rng.randint(0, H), rng.choice([2, 3, 4, 6])
            d.ellipse([x - r, y - r, x + r, y + r], fill=(*tr, rng.randint(80, 220)))
    else:  # escamas
        r = rng.choice([44, 56])
        for j, y in enumerate(range(0, H + r, r // 2 * 1)):
            for x in range(-r, W + r, r * 2):
                xx = x + (r if j % 2 else 0)
                d.arc([xx - r, y - r, xx + r, y + r], 0, 180, fill=(*tr, 120), width=3)
    return im.filter(ImageFilter.GaussianBlur(.8)) if estilo in ("peces", "escamas") else im


def plan(n, semilla=0):
    """n diseños. No se repite ninguna combinación fondo×paleta×marco hasta agotarlas; dos seguidos no comparten fondo, marco ni color."""
    rng = random.Random(semilla)
    combos = [(f, p, m) for f in FONDOS for p in PALETAS for m in MARCOS]
    rng.shuffle(combos)
    out, ult = [], None
    pozo = combos[:]
    while len(out) < n:
        if not pozo:
            pozo = combos[:]
            rng.shuffle(pozo)
        k = next((i for i, (f, p, m) in enumerate(pozo) if not ult or (f != ult[0] and p != ult[1] and m != ult[2])), None)
        if k is None:
            pozo = combos[:]
            rng.shuffle(pozo)
            continue
        f, p, m = pozo.pop(k)
        ult = (f, p, m)
        out.append(dict(fondo=f, paleta=p, marco=m, escala=round(rng.uniform(.56, .80), 3), dx=rng.randint(-120, 120), dy=rng.randint(-30, 30), seed=rng.randint(0, 10 ** 6)))
    return out


def marco(spec):
    """(imagen RGBA con la ventana transparente, (x, y, ancho, alto) de la ventana)."""
    c1, c2, tr, acc = PALETAS[spec["paleta"]]
    ww = int(W * spec["escala"]) // 2 * 2
    wh = int(ww * 9 / 16) // 2 * 2
    wx = min(max(W // 2 + spec["dx"] - ww // 2, 70), W - ww - 70)
    wy = min(max((H - wh) // 2 + spec["dy"], 70), H - wh - 70)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([wx - 20, wy - 10, wx + ww + 40, wy + wh + 50], 24, fill=(0, 0, 0, 150))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im)
    m = spec["marco"]
    if m == "foquitos":
        b = 46
        d.rounded_rectangle([wx - b, wy - b, wx + ww + b, wy + wh + b], 20, fill=(24, 20, 14, 255))
        paso, r = 46, 9
        luces = [(x, wy - b // 2) for x in range(wx - b + 24, wx + ww + b - 10, paso)] + [(x, wy + wh + b // 2) for x in range(wx - b + 24, wx + ww + b - 10, paso)] \
            + [(wx - b // 2, y) for y in range(wy - b + 24, wy + wh + b - 10, paso)] + [(wx + ww + b // 2, y) for y in range(wy - b + 24, wy + wh + b - 10, paso)]
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo)
        for x, y in luces:
            hd.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(*acc, 120))
        im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(7)))
        d = ImageDraw.Draw(im)
        for x, y in luces:
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 200, 255), outline=(*acc, 255), width=3)
    elif m == "neon":
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(halo).rounded_rectangle([wx - 14, wy - 14, wx + ww + 14, wy + wh + 14], 14, outline=(*acc, 255), width=14)
        im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(14)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([wx - 12, wy - 12, wx + ww + 12, wy + wh + 12], 12, outline=(255, 255, 255, 255), width=4)
    elif m == "polaroid":
        d.rounded_rectangle([wx - 30, wy - 30, wx + ww + 30, wy + wh + 96], 8, fill=(244, 242, 236, 255))
    elif m == "cinta":
        b = 54
        d.rectangle([wx - b, wy - 8, wx + ww + b, wy + wh + 8], fill=(14, 14, 16, 255))
        d.rectangle([wx - b, wy - b, wx + ww + b, wy + wh + b], fill=(14, 14, 16, 255))
        for x in range(wx - b + 14, wx + ww + b - 20, 44):
            for y in (wy - b + 14, wy + wh + b - 38):
                d.rounded_rectangle([x, y, x + 22, y + 24], 5, fill=(236, 236, 230, 255))
    elif m == "doble":
        d.rounded_rectangle([wx - 34, wy - 34, wx + ww + 34, wy + wh + 34], 10, fill=(*acc, 255))
        d.rounded_rectangle([wx - 20, wy - 20, wx + ww + 20, wy + wh + 20], 6, fill=(250, 248, 240, 255))
        d.rectangle([wx - 8, wy - 8, wx + ww + 8, wy + wh + 8], fill=(*c1, 255))
    elif m == "tele":
        d.rounded_rectangle([wx - 46, wy - 40, wx + ww + 46, wy + wh + 60], 56, fill=(58, 46, 36, 255))
        d.rounded_rectangle([wx - 14, wy - 14, wx + ww + 14, wy + wh + 14], 34, fill=(8, 8, 10, 255))
        d.ellipse([wx + ww - 20, wy + wh + 24, wx + ww + 10, wy + wh + 50], fill=(*acc, 255))
        d.ellipse([wx + ww - 70, wy + wh + 24, wx + ww - 40, wy + wh + 50], fill=(190, 190, 190, 255))
    else:  # simple
        d.rectangle([wx - 12, wy - 12, wx + ww + 12, wy + wh + 12], fill=(*acc, 255))
    im.paste(Image.new("RGBA", (ww, wh), (0, 0, 0, 0)), (wx, wy))
    return im, (wx, wy, ww, wh)


def enmarcar(src, dst, spec, filtro_clip="", tmp=None):
    """Clip + marco → clip 1920x1080 de la misma duración. `filtro_clip`: filtros previos del clip (anti-huella). True si salió."""
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    tmp = pathlib.Path(tmp or dst.parent)
    tag = hashlib.md5(str(dst).encode()).hexdigest()[:8]
    fb, fm = tmp / f"_col_fondo_{tag}.png", tmp / f"_col_marco_{tag}.png"
    fondo(spec["fondo"], spec["paleta"], random.Random(spec["seed"])).save(fb)
    im, (wx, wy, ww, wh) = marco(spec)
    im.save(fm)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)]).decode().strip())
    pre = (filtro_clip + ",") if filtro_clip else ""
    graf = (f"[1:v]{pre}scale={ww}:{wh}:force_original_aspect_ratio=increase,crop={ww}:{wh},fps={FPS},setsar=1[v];"
            f"[0:v][v]overlay={wx}:{wy}:shortest=1[b];[b][2:v]overlay=0:0:shortest=1,format=yuv420p[o]")
    tmp_out = dst.with_name(f"_tmp_{dst.name}")
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(fb), "-i", str(src), "-loop", "1", "-framerate", str(FPS), "-i", str(fm),
                        "-filter_complex", graf, "-map", "[o]", "-t", f"{dur:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-an", str(tmp_out)],
                       capture_output=True, text=True)
    for f in (fb, fm):
        f.unlink(missing_ok=True)
    if r.returncode:
        tmp_out.unlink(missing_ok=True)
        print(r.stderr[-300:])
        return False
    tmp_out.replace(dst)
    return dst.exists()


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--muestras":
        out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
        for i, sp in enumerate(plan(8, 3)):
            enmarcar(sys.argv[3], out / f"m{i}.mp4", sp, tmp=out)
            subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", "1", "-i", str(out / f"m{i}.mp4"), "-frames:v", "1", str(out / f"m{i}.png")])
            print(i, sp["fondo"], sp["paleta"], sp["marco"], sp["escala"])

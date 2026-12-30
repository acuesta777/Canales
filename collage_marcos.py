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
TELEVISOR = "televisor"     # marco especial: un televisor de tubo; sale 5 veces en un video de ~40 min (1 en las pruebas), separado y siempre distinto (no entra en la rotación normal)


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


def plan(n, semilla=0, televisores=5, inicio=0, saltar=None):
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
    if n >= 6:      # el televisor entra CINCO veces por video, bien separado (≥5 collages entre uno y otro), siempre distinto (madera, perillas, fondo, color)
        base = [3, 10, 17, 24, 31] if televisores >= 5 else [3, 10, 17, 24, 31][:max(televisores, 0)] if televisores <= 1 else [3, 10, 17, 24, 31][:televisores]
        # inicio: número del primer collage del video; saltar(i): turnos que no usan este diseño (láminas con fotos). Sin esto el televisor caía en un
        # turno que nunca se usaba y no salía.
        for b in base:
            i = min(b + rng.randint(-1, 1), n - 1)
            if i < 2 or i >= min(n, 36):
                continue
            i += inicio
            while saltar and saltar(i):
                i += 1
            if i >= n:
                continue
            vec = [out[k] for k in (i - 1, i + 1) if 0 <= k < n]
            fs = [f for f in FONDOS if all(f != v["fondo"] for v in vec)]
            ps = [p for p in PALETAS if all(p != v["paleta"] for v in vec)]
            out[i].update(marco=TELEVISOR, fondo=rng.choice(fs), paleta=rng.choice(ps), escala=round(rng.uniform(.58, .66), 3))
    return out


MODELOS_TV = ["tubo", "portatil", "plano"]


def _cristal(im, wx, wy, ww, wh, radio):
    """Corta la ventana (esquinas redondas) y pone viñeta y brillo de cristal encima."""
    mascara = Image.new("L", (ww, wh), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, ww - 1, wh - 1], radio, fill=255)
    im.paste(Image.new("RGBA", (ww, wh), (0, 0, 0, 0)), (wx, wy), mascara)
    cristal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cristal)
    for k in range(46):
        cd.rounded_rectangle([wx + k, wy + k, wx + ww - k, wy + wh - k], max(radio - k, 6), outline=(0, 0, 0, int((46 - k) * 2.2)), width=2)
    brillo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(brillo).polygon([(wx + 70, wy + 22), (wx + 330, wy + 22), (wx + 150, wy + 250), (wx + 22, wy + 250)], fill=(255, 255, 255, 30))
    cristal.alpha_composite(brillo.filter(ImageFilter.GaussianBlur(6)))
    cmask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(cmask).rounded_rectangle([wx, wy, wx + ww - 1, wy + wh - 1], radio, fill=255)
    cristal.putalpha(Image.composite(cristal.getchannel("A"), Image.new("L", (W, H), 0), cmask))
    im.alpha_composite(cristal)


def _televisor(spec, acc):
    """Uno de tres televisores (tubo de madera, portátil con asa, pantalla plana); el modelo sale de la semilla o de spec['modelo']."""
    modelo = spec.get("modelo") or MODELOS_TV[spec["seed"] % len(MODELOS_TV)]
    return {"portatil": _tv_portatil, "plano": _tv_plano}.get(modelo, _tv_tubo)(spec, acc)


def _tv_portatil(spec, acc):
    """Portátil: carcasa de color oscuro, asa arriba, pantalla con esquinas redondas y franja inferior con perillas y bocina."""
    ww = int(W * min(spec["escala"], .66)) // 2 * 2
    wh = int(ww * 9 / 16) // 2 * 2
    borde, franja = 44, 120
    cw, ch = ww + 2 * borde, borde + wh + franja
    x0 = min(max((W - cw) // 2 + spec["dx"] // 3, 40), W - cw - 40)
    y0 = min(max((H - ch) // 2 + 30 + spec["dy"] // 2, 120), H - ch - 40)
    wx, wy = x0 + borde, y0 + borde
    rng = random.Random(spec["seed"])
    cuerpo = rng.choice([(104, 26, 30), (28, 44, 88), (52, 52, 58), (92, 60, 24), (24, 24, 28)])
    oscuro = tuple(int(v * .55) for v in cuerpo)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0 + 12, y0 + 20, x0 + cw + 22, y0 + ch + 36], 48, fill=(0, 0, 0, 170))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0 + cw // 2 - 190, y0 - 64, x0 + cw // 2 + 190, y0 + 60], 46, outline=(*oscuro, 255), width=22)     # asa
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 54, fill=(*cuerpo, 255))
    d.rounded_rectangle([x0 + 10, y0 + 10, x0 + cw - 10, y0 + ch - 10], 46, outline=(255, 255, 255, 40), width=3)
    d.rounded_rectangle([wx - 20, wy - 20, wx + ww + 20, wy + wh + 20], 74, fill=(10, 10, 12, 255))
    yb = wy + wh + 20 + (franja - 20) // 2 - 6
    for k, px in enumerate((x0 + 120, x0 + 240)):
        d.ellipse([px - 40, yb - 40, px + 40, yb + 40], fill=(14, 14, 14, 255))
        d.ellipse([px - 34, yb - 34, px + 34, yb + 34], fill=(180, 180, 186, 255), outline=(*acc, 255), width=4)
        a = math.radians(rng.randint(-70, 70) + k * 50)
        d.line([(px, yb), (px + 26 * math.sin(a), yb - 26 * math.cos(a))], fill=(20, 20, 20, 255), width=6)
    for k in range(9):
        xx = x0 + cw - 360 + k * 24
        d.line([(xx, yb - 30), (xx, yb + 30)], fill=(*oscuro, 255), width=8)
    d.ellipse([x0 + cw - 96, yb - 9, x0 + cw - 78, yb + 9], fill=(*acc, 255))
    _cristal(im, wx, wy, ww, wh, 56)
    return im, (wx, wy, ww, wh)


def _tv_plano(spec, acc):
    """Pantalla plana moderna: bisel finísimo, mentón con un punto de luz, cuello y base."""
    ww = int(W * min(spec["escala"], .70)) // 2 * 2
    wh = int(ww * 9 / 16) // 2 * 2
    borde, menton = 18, 40
    cw, ch = ww + 2 * borde, borde + wh + menton
    x0 = min(max((W - cw) // 2 + spec["dx"] // 3, 40), W - cw - 40)
    y0 = min(max((H - ch - 90) // 2 + spec["dy"] // 2, 50), H - ch - 130)
    wx, wy = x0 + borde, y0 + borde
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0 + 10, y0 + 18, x0 + cw + 20, y0 + ch + 30], 18, fill=(0, 0, 0, 170))
    ImageDraw.Draw(sombra).ellipse([x0 + cw // 2 - 260, y0 + ch + 70, x0 + cw // 2 + 260, y0 + ch + 112], fill=(0, 0, 0, 150))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im)
    cx = x0 + cw // 2
    d.polygon([(cx - 36, y0 + ch - 4), (cx + 36, y0 + ch - 4), (cx + 54, y0 + ch + 74), (cx - 54, y0 + ch + 74)], fill=(44, 44, 50, 255))
    d.rounded_rectangle([cx - 230, y0 + ch + 64, cx + 230, y0 + ch + 92], 14, fill=(30, 30, 34, 255))
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], 16, fill=(12, 12, 14, 255), outline=(70, 70, 78, 255), width=3)
    d.ellipse([cx - 6, wy + wh + menton // 2 - 6, cx + 6, wy + wh + menton // 2 + 6], fill=(*acc, 255))
    _cristal(im, wx, wy, ww, wh, 10)
    return im, (wx, wy, ww, wh)


def _tv_tubo(spec, acc):
    """Televisor de tubo: caja de madera oscura, pantalla de esquinas redondas con brillo y viñeta, panel con perillas y rejilla, antena y patas."""
    ww = int(W * min(spec["escala"], .66)) // 2 * 2
    wh = int(ww * 9 / 16) // 2 * 2
    panel, borde = 210, 46
    cuerpo_w = borde + ww + borde + panel
    alto = 96 + borde + wh + 74 + 30                       # antena + caja + patas
    x0 = min(max((W - cuerpo_w) // 2 + spec["dx"] // 3, 30), W - cuerpo_w - 30)
    y0 = min(max((H - alto) // 2 + 96 + spec["dy"] // 2, 100), H - (borde + wh + 74 + 30) - 20)
    wx, wy = x0 + borde, y0 + borde
    x1, y1 = x0 + cuerpo_w, wy + wh + 74
    rng = random.Random(spec["seed"])
    madera = rng.choice([(78, 48, 28), (62, 40, 26), (44, 34, 28), (30, 28, 30)])
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([x0 + 14, y0 + 20, x1 + 24, y1 + 44], 40, fill=(0, 0, 0, 170))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im)
    # antena
    cx = x0 + (cuerpo_w - panel) // 2
    d.line([(cx, y0 + 6), (cx - 110, y0 - 92)], fill=(150, 150, 156, 255), width=7)
    d.line([(cx, y0 + 6), (cx + 120, y0 - 84)], fill=(150, 150, 156, 255), width=7)
    d.ellipse([cx - 22, y0 - 14, cx + 22, y0 + 30], fill=(36, 34, 34, 255))
    # patas
    for px in (x0 + 90, x1 - 130):
        d.rounded_rectangle([px, y1 - 6, px + 56, y1 + 30], 8, fill=(22, 20, 20, 255))
    # caja (madera con veta suave) y frente oscuro
    d.rounded_rectangle([x0, y0, x1, y1], 44, fill=(*madera, 255))
    for k in range(0, int(y1 - y0), 11):
        a = rng.randint(10, 34)
        d.line([(x0 + 22, y0 + k), (x1 - 22, y0 + k + rng.randint(-3, 3))], fill=(0, 0, 0, a), width=2)
    d.rounded_rectangle([x0 + 14, y0 + 14, x1 - 14, y1 - 14], 34, outline=(0, 0, 0, 120), width=4)
    # bisel de la pantalla
    d.rounded_rectangle([wx - 26, wy - 26, wx + ww + 26, wy + wh + 26], 84, fill=(12, 12, 14, 255))
    d.rounded_rectangle([wx - 26, wy - 26, wx + ww + 26, wy + wh + 26], 84, outline=(70, 70, 76, 255), width=5)
    # panel derecho: perillas, rejilla y luz
    px0 = wx + ww + 52
    pcx = px0 + (x1 - px0 - 14) // 2
    d.rounded_rectangle([px0, wy - 26, x1 - 22, wy + wh + 26], 26, fill=(26, 24, 24, 255))
    for j, py in enumerate((wy + 36, wy + 36 + 128)):
        r = 46
        d.ellipse([pcx - r - 8, py - r - 8, pcx + r + 8, py + r + 8], fill=(10, 10, 10, 255))
        d.ellipse([pcx - r, py - r, pcx + r, py + r], fill=(176, 176, 182, 255), outline=(*acc, 255), width=5)
        d.ellipse([pcx - r + 12, py - r + 12, pcx + r - 12, py + r - 12], fill=(124, 124, 130, 255))
        ang = math.radians(rng.randint(-60, 60) + j * 40)
        d.line([(pcx, py), (pcx + (r - 8) * math.sin(ang), py - (r - 8) * math.cos(ang))], fill=(20, 20, 20, 255), width=7)
    for k in range(11):
        yy = wy + 320 + k * 20
        if yy + 8 < wy + wh - 40:
            d.line([(px0 + 28, yy), (x1 - 50, yy)], fill=(90, 86, 82, 255), width=7)
    d.ellipse([pcx - 9, wy + wh - 22, pcx + 9, wy + wh - 4], fill=(*acc, 255))
    # ventana del clip con esquinas redondas
    mascara = Image.new("L", (ww, wh), 0)
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, ww - 1, wh - 1], 64, fill=255)
    im.paste(Image.new("RGBA", (ww, wh), (0, 0, 0, 0)), (wx, wy), mascara)
    # viñeta y brillo de cristal encima de la pantalla
    cristal = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cristal)
    for k in range(46):
        cd.rounded_rectangle([wx + k, wy + k, wx + ww - k, wy + wh - k], max(64 - k, 8), outline=(0, 0, 0, int((46 - k) * 2.6)), width=2)
    brillo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(brillo).polygon([(wx + 70, wy + 22), (wx + 330, wy + 22), (wx + 150, wy + 250), (wx + 22, wy + 250)], fill=(255, 255, 255, 34))
    cristal.alpha_composite(brillo.filter(ImageFilter.GaussianBlur(6)))
    cmask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(cmask).rounded_rectangle([wx, wy, wx + ww - 1, wy + wh - 1], 64, fill=255)
    cristal.putalpha(Image.composite(cristal.getchannel("A"), Image.new("L", (W, H), 0), cmask))
    im.alpha_composite(cristal)
    return im, (wx, wy, ww, wh)


def marco(spec):
    """(imagen RGBA con la ventana transparente, (x, y, ancho, alto) de la ventana)."""
    c1, c2, tr, acc = PALETAS[spec["paleta"]]
    if spec["marco"] == TELEVISOR:
        return _televisor(spec, acc)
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

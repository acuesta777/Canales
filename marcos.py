#!/usr/bin/env python3
"""marcos.py — TODOS los marcos de un video salen de aquí (imágenes web, Flow, fotogramas y collages de YouTube).

Pedido del usuario (2026-12-31): que no parezca plantilla cambiando solo el color del fondo.
  · 27 familias de marco; las que tienen barra la cambian de sitio (claqueta arriba, abajo, izquierda, derecha o abierta).
  · Un mismo marco con el mismo fondo sale como mucho 2 veces por video, y la segunda con otro color.
  · Una familia no vuelve a salir hasta que pasaron al menos la mitad de las otras; dos seguidos nunca comparten fondo ni color.
  · Colores oscuros, sin rosa ni verde. Los foquitos parpadean.
Los cuatro usos toman turnos distintos de UN SOLO reparto por video (para_video), así no se repiten entre ellos.

  python3 marcos.py --hoja salida.png [imagen.jpg]      (una hoja con todos los marcos)
"""
import collections, hashlib, math, pathlib, random, subprocess, sys, zlib

from PIL import Image, ImageDraw, ImageFilter

import collage_marcos

W, H, S = collage_marcos.W, collage_marcos.H, 2      # se dibuja al doble y se reduce: bordes limpios
FFMPEG = collage_marcos.FFMPEG
PALETAS = collage_marcos.PALETAS
FONDOS = collage_marcos.FONDOS + ["rayos", "panal", "zigzag"]
# familia -> (variantes, márgenes (izq, arriba, der, abajo) que ocupa alrededor del video)
FAMILIAS = {
    "claqueta":   (["arriba", "abajo", "izq", "der", "abierta"], (24, 24, 24, 24)),
    "foquitos":   ([""], (46, 46, 46, 46)),
    "marquesina": ([""], (62, 62, 62, 62)),
    "guirnalda":  ([""], (22, 80, 22, 22)),
    "trenza":     ([""], (46, 46, 46, 46)),
    "cuerda":     ([""], (34, 34, 34, 34)),
    "cadena":     ([""], (44, 44, 44, 44)),
    "neon":       (["simple", "doble", "esquinas"], (34, 34, 34, 34)),
    "polaroid":   (["limpia", "cinta"], (30, 30, 30, 90)),
    "pelicula":   (["horizontal", "vertical"], (14, 14, 14, 14)),
    "doble":      ([""], (34, 34, 34, 34)),
    "madera":     ([""], (54, 54, 54, 54)),
    "dorado":     ([""], (56, 56, 56, 56)),
    "puntadas":   ([""], (46, 46, 46, 46)),
    "estampilla": ([""], (42, 42, 42, 42)),
    "rasgado":    ([""], (40, 40, 40, 40)),
    "remaches":   ([""], (46, 46, 46, 46)),
    "deco":       ([""], (56, 56, 56, 56)),
    "greca":      ([""], (50, 50, 50, 50)),
    "esquineras": ([""], (30, 30, 30, 30)),
    "tele":       ([""], (46, 40, 46, 60)),
    "visor":      ([""], (34, 34, 34, 34)),
    "rayado":     ([""], (36, 36, 36, 36)),
    "cuadros":    ([""], (40, 40, 40, 40)),
    "carpeta":    ([""], (30, 70, 30, 30)),
    "telon":      ([""], (96, 64, 96, 24)),
    "simple":     ([""], (12, 12, 12, 12)),
}
TURNOS = {"collage": (0, 2, 4), "web": (1,), "fotograma": (3,), "flow": (5,)}      # de cada 6 diseños del reparto, cuáles le tocan a cada uso


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ── reparto ──
def plan(n, semilla=0):
    rng = random.Random(semilla)
    ronda, out = list(FAMILIAS), []
    rng.shuffle(ronda)
    usos, colores, vez = collections.Counter(), collections.defaultdict(set), collections.Counter()
    while len(out) < n:
        for fam in ronda:
            cerca = [out[-k] for k in (1, 2, 6) if len(out) >= k]      # los vecinos dentro de cada uso
            fondos = [f for f in FONDOS if all(f != c["fondo"] for c in cerca)]
            rng.shuffle(fondos)
            fondo = min(fondos, key=lambda f: usos[fam, f])
            libres = [p for p in PALETAS if all(p != c["paleta"] for c in cerca) and p not in colores[fam, fondo]] or [p for p in PALETAS if p not in colores[fam, fondo]] or list(PALETAS)
            paleta = rng.choice(libres)
            variantes = FAMILIAS[fam][0]
            variante = variantes[(vez[fam] + semilla) % len(variantes)]
            usos[fam, fondo] += 1
            colores[fam, fondo].add(paleta)
            vez[fam] += 1
            out.append({"marco": fam, "variante": variante, "fondo": fondo, "paleta": paleta, "estilo": f"{fam}-{variante}-{fondo}",
                        "escala": round(rng.uniform(.58, .78), 3), "dx": rng.randint(-110, 110), "dy": rng.randint(-26, 26), "seed": rng.randint(0, 10 ** 6)})
        mitad = len(ronda) // 2      # la ronda siguiente baraja cada mitad por separado: una familia no vuelve enseguida
        a, b = ronda[:mitad], ronda[mitad:]
        rng.shuffle(a)
        rng.shuffle(b)
        ronda = a + b
    return out[:n]


def para_video(carpeta, uso, n):
    """Los n diseños que le tocan a `uso` (collage, web, fotograma, flow) en ese video. Siempre los mismos para la misma carpeta."""
    turnos = TURNOS[uso]
    todo = plan(6 * (n // len(turnos) + 1), zlib.crc32(pathlib.Path(carpeta).resolve().name.encode()))
    return [s for i, s in enumerate(todo) if i % 6 in turnos][:n]


# ── dibujo ──
def fondo(spec):
    estilo, rng = spec["fondo"], random.Random(spec["seed"])
    if estilo in collage_marcos.FONDOS:
        return collage_marcos.fondo(estilo, spec["paleta"], rng)
    c1, c2, tr, _ = PALETAS[spec["paleta"]]
    im = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(im, "RGBA")
    if estilo == "rayos":
        n, cx, cy = rng.choice([16, 20, 24]), W // 2 + rng.randint(-200, 200), H // 2 + rng.randint(-120, 120)
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n
            d.polygon([(cx, cy), (cx + 3000 * math.cos(a), cy + 3000 * math.sin(a)), (cx + 3000 * math.cos(b), cy + 3000 * math.sin(b))], fill=(*c2, 255))
    elif estilo == "panal":
        r = rng.choice([46, 58])
        for j in range(-1, int(H / (r * 1.5)) + 2):
            for i in range(-1, int(W / (r * 1.732)) + 2):
                x, y = (i + (j % 2) / 2) * r * 1.732, j * r * 1.5
                d.polygon([(x + (r - 5) * math.sin(k * math.pi / 3), y + (r - 5) * math.cos(k * math.pi / 3)) for k in range(6)], fill=(*_mix(c1, c2, rng.random()), 255), outline=(*tr, 60))
    else:      # zigzag
        for k, y in enumerate(range(-60, H + 80, 54)):
            d.line([(x, y + (34 if i % 2 else 0)) for i, x in enumerate(range(-40, W + 80, 60))], fill=(*(tr if k % 4 == 0 else c2), 110 if k % 4 == 0 else 255), width=12, joint="curve")
    return im


def _borde(x0, y0, x1, y1, paso):
    """Puntos repartidos parejo por el contorno del rectángulo, con el ángulo del lado: [(x, y, ángulo)]."""
    out = []
    for ax, ay, bx, by, ang in ((x0, y0, x1, y0, 0), (x1, y0, x1, y1, 90), (x1, y1, x0, y1, 180), (x0, y1, x0, y0, 270)):
        largo = math.hypot(bx - ax, by - ay)
        n = max(1, round(largo / paso))
        out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, ang) for i in range(n)]
    return out


def _luces(im, puntos, r, color, fase):
    """Foquitos con halo; se encienden alternados según la fase."""
    halo = Image.new("RGBA", im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    for i, (x, y) in enumerate(puntos):
        if i % 2 == fase:
            hd.ellipse([x - 2.6 * r, y - 2.6 * r, x + 2.6 * r, y + 2.6 * r], fill=(*color, 150))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(r)))
    d = ImageDraw.Draw(im)
    for i, (x, y) in enumerate(puntos):
        prendido = i % 2 == fase
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 205, 255) if prendido else (*_mix(color, (30, 24, 16), .45), 255), outline=(*color, 255), width=4)


def _franja(ancho, alto, color=(18, 18, 22)):
    """Barra de claqueta: rayas diagonales negras y blancas."""
    f = Image.new("RGBA", (ancho, alto), (245, 245, 245, 255))
    d = ImageDraw.Draw(f)
    for x in range(-alto, ancho + alto, alto):
        d.polygon([(x, alto), (x + alto // 2, 0), (x + alto, 0), (x + alto // 2, alto)], fill=(*color, 255))
    return f


def marco(spec, etiqueta="", fase=0):
    """(imagen RGBA con la ventana transparente, (x, y, ancho, alto) de la ventana)."""
    c1, c2, tr, acc = PALETAS[spec["paleta"]]
    fam, var, rng = spec["marco"], spec["variante"], random.Random(spec["seed"])
    iz, ar, de, ab = FAMILIAS[fam][1]
    if fam == "claqueta":
        iz, ar, de, ab = {"arriba": (24, 92, 24, 24), "abajo": (24, 24, 24, 92), "izq": (92, 24, 24, 24), "der": (24, 24, 92, 24), "abierta": (24, 150, 24, 24)}[var]
    elif fam == "pelicula":
        iz, ar, de, ab = (14, 58, 14, 58) if var == "horizontal" else (62, 14, 62, 14)
    ww = int(min(W * spec["escala"], W - iz - de - 60, (H - ar - ab - 50) * 16 / 9)) // 2 * 2
    wh = int(ww * 9 / 16) // 2 * 2
    x = min(max((W - ww + iz - de) // 2 + spec["dx"], iz + 30), W - ww - de - 30)
    y = min(max((H - wh + ar - ab) // 2 + spec["dy"], ar + 25), H - wh - ab - 25)
    ventana = (x, y, ww, wh)
    x, y, ww, wh, iz, ar, de, ab = (v * S for v in (x, y, ww, wh, iz, ar, de, ab))
    x1, y1 = x + ww, y + wh
    X0, Y0, X1, Y1 = x - iz, y - ar, x1 + de, y1 + ab
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    techo = Y0 + (126 * S if var == "abierta" else 58 * S if fam == "guirnalda" else 0)
    sombra = Image.new("L", (W, H), 0)      # chica: se difumina rápido
    ImageDraw.Draw(sombra).rounded_rectangle([X0 // S + 8, techo // S + 14, X1 // S + 12, Y1 // S + 18], 14, fill=165)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    capa.putalpha(sombra.filter(ImageFilter.GaussianBlur(16)))
    im.alpha_composite(capa.resize(im.size))
    d = ImageDraw.Draw(im)
    medio = (X0 + iz // 2, Y0 + ar // 2, X1 - de // 2, Y1 - ab // 2)      # línea central del borde

    if fam == "claqueta":
        d.rounded_rectangle([X0, techo, X1, Y1], 28, fill=(*_mix(c1, (0, 0, 0), .3), 255))
        b = 66 * S
        if var in ("arriba", "abajo"):
            im.paste(_franja(X1 - X0, b), (X0, Y0 if var == "arriba" else Y1 - b))
        elif var in ("izq", "der"):
            im.paste(_franja(Y1 - Y0, b).rotate(90, expand=True), (X0 if var == "izq" else X1 - b, Y0))
        else:      # abierta: la tapa levantada desde la bisagra
            im.paste(_franja(X1 - X0, 24 * S), (X0, techo))
            tapa = Image.new("RGBA", (X1 - X0, 160 * S), (0, 0, 0, 0))
            tapa.paste(_franja(X1 - X0, 44 * S), (0, 116 * S))
            tapa = tapa.rotate(3.2, center=(0, 160 * S), resample=Image.BICUBIC)
            im.alpha_composite(tapa, (X0, max(0, techo - 160 * S)))
            ImageDraw.Draw(im).ellipse([X0 + 12, techo - 34, X0 + 68, techo + 22], fill=(*acc, 255), outline=(20, 20, 20, 255), width=6)
    elif fam == "foquitos":
        d.rounded_rectangle([X0, Y0, X1, Y1], 40, fill=(24, 20, 14, 255))
        _luces(im, [p[:2] for p in _borde(*medio, 48 * S)], 9 * S, acc, fase)
    elif fam == "marquesina":
        d.rounded_rectangle([X0, Y0, X1, Y1], 60, fill=(*_mix(c2, (0, 0, 0), .2), 255), outline=(*acc, 255), width=8)
        d.rounded_rectangle([x - 16, y - 16, x1 + 16, y1 + 16], 10, outline=(*acc, 255), width=6)
        _luces(im, [p[:2] for p in _borde(X0 + 32 * S, Y0 + 32 * S, X1 - 32 * S, Y1 - 32 * S, 84 * S)], 14 * S, acc, fase)
    elif fam == "guirnalda":
        d.rectangle([X0, y - 22 * S, X1, Y1], fill=(*_mix(c1, (255, 255, 255), .08), 255), outline=(*tr, 255), width=4)
        n, puntos, cable = 5, [], []
        for i in range(n * 12 + 1):
            u = i / 12
            px, py = X0 + (X1 - X0) * u / n, Y0 + 8 * S + 40 * S * math.sin(math.pi * (u % 1))
            cable.append((px, py))
            if i % 3 == 0 and i % 12:
                puntos.append((px, py + 14 * S))
        d.line(cable, fill=(20, 20, 20, 255), width=8, joint="curve")
        _luces(im, puntos, 11 * S, acc, fase)
    elif fam == "trenza":
        d.rounded_rectangle([X0 + 4, Y0 + 4, X1 - 4, Y1 - 4], 30, fill=(*_mix(c1, (0, 0, 0), .4), 255))
        for tono, desfase in ((_mix(acc, (0, 0, 0), .45), 0), (_mix(acc, (0, 0, 0), .15), 1), (_mix(acc, (255, 255, 255), .25), 2)):      # tres cabos que se cruzan
            for px, py, ang in _borde(*medio, 6 * S):
                largo = (px if ang in (0, 180) else py)
                o = 13 * S * math.sin(largo / (17 * S) + desfase * 2 * math.pi / 3)
                ox, oy = (0, o) if ang in (0, 180) else (o, 0)
                d.ellipse([px + ox - 7 * S, py + oy - 7 * S, px + ox + 7 * S, py + oy + 7 * S], fill=(*tono, 255))
    elif fam == "cuerda":
        base = _mix(acc, (120, 84, 44), .6)
        d.rounded_rectangle([X0, Y0, X1, Y1], 34, fill=(*_mix(base, (0, 0, 0), .5), 255))
        for px, py, ang in _borde(*medio, 13 * S):
            g = 11 * S
            vx, vy = (g * .7, g * 1.3) if ang in (0, 180) else (g * 1.3, g * .7)
            d.line([(px - vx, py + vy), (px + vx, py - vy)], fill=(*base, 255), width=16)
            d.line([(px - vx + 4, py + vy - 4), (px + vx + 4, py - vy - 4)], fill=(*_mix(base, (255, 255, 255), .4), 255), width=4)
    elif fam == "cadena":
        d.rectangle([x - 12, y - 12, x1 + 12, y1 + 12], fill=(14, 14, 16, 255))
        for i, (px, py, ang) in enumerate(_borde(*medio, 25 * S)):
            a, b = (19 * S, 11 * S) if ang in (0, 180) else (11 * S, 19 * S)
            if i % 2:
                a, b = (19 * S, 4 * S) if ang in (0, 180) else (4 * S, 19 * S)
            gris = (196, 200, 210) if i % 2 else (150, 154, 166)
            d.rounded_rectangle([px - a, py - b, px + a, py + b], min(a, b), outline=(*gris, 255), width=4 * S if i % 2 == 0 else 6 * S)
    elif fam == "neon":
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        trazos = [([X0 + 20 * S, Y0 + 20 * S, X1 - 20 * S, Y1 - 20 * S], acc)] + ([([X0 + 2 * S, Y0 + 2 * S, X1 - 2 * S, Y1 - 2 * S], tr)] if var == "doble" else [])
        if var == "esquinas":
            l = 150 * S
            a, b, c, e = X0 + 16 * S, Y0 + 16 * S, X1 - 16 * S, Y1 - 16 * S
            lineas = [[(a, b + l), (a, b), (a + l, b)], [(c - l, b), (c, b), (c, b + l)], [(c, e - l), (c, e), (c - l, e)], [(a + l, e), (a, e), (a, e - l)]]
            for ls in lineas:
                ImageDraw.Draw(halo).line([(p / S, q / S) for p, q in ls], fill=(*acc, 255), width=22)
            im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(11)).resize(im.size))
            for ls in lineas:
                ImageDraw.Draw(im).line(ls, fill=(*_mix(acc, (255, 255, 255), .7), 255), width=14, joint="curve")
        else:
            for caja, col in trazos:
                ImageDraw.Draw(halo).rounded_rectangle([v / S for v in caja], 14, outline=(*col, 255), width=14)
            im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(11)).resize(im.size))
            for caja, col in trazos:
                ImageDraw.Draw(im).rounded_rectangle(caja, 24, outline=(*_mix(col, (255, 255, 255), .7), 255), width=9)
    elif fam == "polaroid":
        d.rounded_rectangle([X0, Y0, X1, Y1], 14, fill=(244, 242, 236, 255))
        if var == "cinta":
            for cx, ang in ((X0 + 60 * S, 38), (X1 - 60 * S, -38)):
                cinta = Image.new("RGBA", (190 * S, 48 * S), (*_mix(acc, (255, 255, 255), .35), 215)).rotate(ang, expand=True, resample=Image.BICUBIC)
                im.alpha_composite(cinta, (max(0, int(cx - cinta.width / 2)), max(0, int(Y0 + 26 * S - cinta.height / 2))))
    elif fam == "pelicula":
        d.rectangle([X0, Y0, X1, Y1], fill=(14, 14, 16, 255))
        if var == "horizontal":
            for px in range(X0 + 14 * S, X1 - 30 * S, 44 * S):
                for py in (Y0 + 16 * S, Y1 - 42 * S):
                    d.rounded_rectangle([px, py, px + 24 * S, py + 26 * S], 10, fill=(236, 236, 230, 255))
        else:
            for py in range(Y0 + 14 * S, Y1 - 24 * S, 40 * S):
                for px in (X0 + 17 * S, X1 - 45 * S):
                    d.rounded_rectangle([px, py, px + 28 * S, py + 22 * S], 10, fill=(236, 236, 230, 255))
    elif fam == "doble":
        d.rounded_rectangle([X0, Y0, X1, Y1], 20, fill=(*acc, 255))
        d.rounded_rectangle([X0 + 14 * S, Y0 + 14 * S, X1 - 14 * S, Y1 - 14 * S], 12, fill=(250, 248, 240, 255))
        d.rectangle([x - 8 * S, y - 8 * S, x1 + 8 * S, y1 + 8 * S], fill=(*c1, 255))
    elif fam in ("madera", "dorado"):
        base = rng.choice([(92, 56, 30), (70, 42, 24), (110, 70, 38)]) if fam == "madera" else (196, 150, 56)
        lados = ([(X0, Y0), (X1, Y0), (x1, y), (x, y)], [(X1, Y0), (X1, Y1), (x1, y1), (x1, y)], [(X1, Y1), (X0, Y1), (x, y1), (x1, y1)], [(X0, Y1), (X0, Y0), (x, y), (x, y1)])
        g = iz
        for k, lado in enumerate(lados):      # cada lado con su luz, unidos a inglete
            d.polygon(lado, fill=(*_mix(base, (255, 255, 255) if k in (0, 3) else (0, 0, 0), .12), 255))
        if fam == "madera":
            for t in range(7, g // S, 6):
                e = t * S
                tono = (*_mix(base, (0, 0, 0), .25 + .25 * rng.random()), 255)
                d.rectangle([X0 + e, Y0 + e, X1 - e, Y1 - e], outline=tono, width=rng.choice([2, 3, 5]))
        else:
            for t, l in ((0, .35), (6, -.3), (14, .5), (22, -.15), (34, .4), (42, -.35)):
                e = t * S
                d.rectangle([X0 + e, Y0 + e, X1 - e, Y1 - e], outline=(*_mix(base, (255, 246, 200) if l > 0 else (60, 34, 6), abs(l)), 255), width=5 * S)
            for cx, cy in ((X0 + g / 2, Y0 + g / 2), (X1 - g / 2, Y0 + g / 2), (X0 + g / 2, Y1 - g / 2), (X1 - g / 2, Y1 - g / 2)):      # florones
                for k in range(8):
                    a = k * math.pi / 4
                    px, py, r = cx + 17 * S * math.cos(a), cy + 17 * S * math.sin(a), 12 * S
                    d.ellipse([px - r, py - r, px + r, py + r], fill=(226, 184, 88, 255), outline=(120, 84, 22, 255), width=4)
                d.ellipse([cx - 11 * S, cy - 11 * S, cx + 11 * S, cy + 11 * S], fill=(255, 232, 150, 255), outline=(120, 84, 22, 255), width=4)
        for a, b in (((X0, Y0), (x, y)), ((X1, Y0), (x1, y)), ((X1, Y1), (x1, y1)), ((X0, Y1), (x, y1))) if fam == "madera" else ():
            d.line([a, b], fill=(24, 14, 8, 255), width=5)
    elif fam == "puntadas":
        cuero = _mix(c2, (70, 40, 22), .55)
        d.rounded_rectangle([X0, Y0, X1, Y1], 50, fill=(*cuero, 255))
        for e in (13 * S, 31 * S):
            for px, py, ang in _borde(X0 + e, Y0 + e, X1 - e, Y1 - e, 30 * S):
                q = 9 * S
                d.line([(px - q, py), (px + q, py)] if ang in (0, 180) else [(px, py - q), (px, py + q)], fill=(*_mix(acc, (255, 255, 255), .45), 255), width=9)
    elif fam == "estampilla":
        d.rectangle([X0 + 12 * S, Y0 + 12 * S, X1 - 12 * S, Y1 - 12 * S], fill=(242, 236, 220, 255))
        for px, py, _ in _borde(X0 + 12 * S, Y0 + 12 * S, X1 - 12 * S, Y1 - 12 * S, 30 * S):
            d.ellipse([px - 10 * S, py - 10 * S, px + 10 * S, py + 10 * S], fill=(242, 236, 220, 255))
        d.rectangle([x - 10 * S, y - 10 * S, x1 + 10 * S, y1 + 10 * S], outline=(*_mix(acc, (0, 0, 0), .35), 255), width=8)
    elif fam == "rasgado":
        for tono, amp, e in (((176, 164, 140), 9, 0), ((240, 233, 216), 12, 6 * S)):
            pts = []
            for px, py, ang in _borde(X0 + e, Y0 + e, X1 - e, Y1 - e, 16 * S):
                o = rng.randint(-amp, amp) * S
                pts.append((px, py + o) if ang in (0, 180) else (px + o, py))
            d.polygon(pts, fill=(*tono, 255))
    elif fam == "remaches":
        d.rounded_rectangle([X0, Y0, X1, Y1], 18, fill=(98, 102, 112, 255))
        for k in range(0, iz, 9):
            d.rectangle([X0 + k, Y0 + k, X1 - k, Y1 - k], outline=(*_mix((86, 90, 100), (134, 140, 152), rng.random()), 255), width=9)
        for px, py, _ in _borde(*medio, 92 * S):
            r = 10 * S
            d.ellipse([px - r, py - r + 5, px + r, py + r + 5], fill=(40, 42, 48, 255))
            d.ellipse([px - r, py - r, px + r, py + r], fill=(176, 182, 194, 255))
            d.ellipse([px - r * .6, py - r * .7, px, py - r * .1], fill=(236, 240, 246, 255))
    elif fam == "deco":
        d.rectangle([X0, Y0, X1, Y1], fill=(*_mix(c1, (0, 0, 0), .35), 255))
        for e, g in ((4, 4), (14, 9), (44, 4)):
            d.rectangle([X0 + e * S, Y0 + e * S, X1 - e * S, Y1 - e * S], outline=(*acc, 255), width=g)
        for sx, sy, cx, cy in ((1, 1, X0, Y0), (-1, 1, X1, Y0), (1, -1, X0, Y1), (-1, -1, X1, Y1)):      # abanicos en las esquinas
            for k in range(4):
                r = (54 - 12 * k) * S
                d.pieslice([cx - r, cy - r, cx + r, cy + r], *sorted({(1, 1): (0, 90), (-1, 1): (90, 180), (1, -1): (270, 360), (-1, -1): (180, 270)}[sx, sy]),
                           fill=(*(acc if k % 2 == 0 else _mix(c1, (0, 0, 0), .35)), 255))
    elif fam == "greca":
        d.rectangle([X0, Y0, X1, Y1], fill=(*_mix(c1, (0, 0, 0), .25), 255), outline=(*acc, 255), width=8)
        d.rectangle([x - 6 * S, y - 6 * S, x1 + 6 * S, y1 + 6 * S], outline=(*acc, 255), width=6)
        u = 6 * S
        figura = [(-3, 2), (-3, -2), (2, -2), (2, 1), (-1, 1), (-1, 0)]      # una vuelta de la greca
        for px, py, ang in _borde(X0 + iz // 2, Y0 + ar // 2, X1 - de // 2, Y1 - ab // 2, 40 * S):
            pts = [(a, b) if ang in (0, 180) else (-b, a) for a, b in figura]
            d.line([(px + a * u, py + b * u) for a, b in pts], fill=(*acc, 255), width=9)
    elif fam == "esquineras":
        d.rectangle([X0, Y0, X1, Y1], fill=(20, 18, 18, 255), outline=(*tr, 90), width=4)
    elif fam == "tele":
        d.rounded_rectangle([X0, Y0, X1, Y1], 110, fill=(58, 46, 36, 255), outline=(30, 22, 16, 255), width=8)
        d.rounded_rectangle([x - 28, y - 28, x1 + 28, y1 + 28], 60, fill=(8, 8, 10, 255))
        for k, col in ((0, acc), (52 * S, (190, 190, 190))):
            d.ellipse([x1 - 20 * S - k, y1 + 24 * S, x1 + 10 * S - k, y1 + 52 * S], fill=(*col, 255))
    elif fam == "visor":
        d.rectangle([X0 + 20 * S, Y0 + 20 * S, X1 - 20 * S, Y1 - 20 * S], fill=(10, 10, 12, 255))
        l = 120 * S
        for px, py, sx, sy in ((X0, Y0, 1, 1), (X1, Y0, -1, 1), (X0, Y1, 1, -1), (X1, Y1, -1, -1)):
            d.line([(px, py + sy * l), (px, py), (px + sx * l, py)], fill=(245, 245, 245, 255), width=8 * S, joint="curve")
        if fase == 0:
            d.ellipse([X1 - 160 * S, Y0 - 7 * S, X1 - 142 * S, Y0 + 11 * S], fill=(226, 34, 34, 255))
    elif fam in ("rayado", "cuadros"):
        capa = Image.new("RGBA", (X1 - X0, Y1 - Y0), (*acc, 255))
        cd, an, al = ImageDraw.Draw(capa), X1 - X0, Y1 - Y0
        negro = (*_mix(c1, (0, 0, 0), .4), 255)
        if fam == "rayado":
            for k in range(-al, an, 72 * S):
                cd.polygon([(k, al), (k + 36 * S, al), (k + 36 * S + al, 0), (k + al, 0)], fill=negro)
        else:
            q = 20 * S
            for j in range(al // q + 1):
                for i in range(j % 2, an // q + 1, 2):
                    cd.rectangle([i * q, j * q, i * q + q - 1, j * q + q - 1], fill=negro)
        im.paste(capa, (X0, Y0))
        d.rectangle([x - 12, y - 12, x1 + 12, y1 + 12], fill=(248, 246, 238, 255))
    elif fam == "carpeta":
        papel = rng.choice([(206, 168, 104), (188, 148, 88), (176, 150, 112)])
        d.rounded_rectangle([X0, Y0, X0 + 330 * S, Y0 + 120 * S], 34, fill=(*_mix(papel, (0, 0, 0), .15), 255))
        d.rounded_rectangle([X0, Y0 + 40 * S, X1, Y1], 24, fill=(*papel, 255))
        for k in range(3):
            d.line([(X0 + 34 * S, Y0 + (14 + 9 * k) * S), (X0 + (270 - 50 * k) * S, Y0 + (14 + 9 * k) * S)], fill=(*_mix(papel, (0, 0, 0), .5), 255), width=6)
    elif fam == "telon":
        rojo = (124, 18, 28) if spec["paleta"] != "rojo" else (34, 48, 104)
        d.rectangle([X0, Y0, X1, Y1], fill=(16, 10, 10, 255))
        for a, b in ((X0, x - 8), (x1 + 8, X1)):      # cortinas con pliegues
            n = 6
            for k in range(n * 8):
                t = k / 8
                luz = .5 + .5 * math.sin(t * 2 * math.pi)
                d.rectangle([a + (b - a) * k / (n * 8), Y0, a + (b - a) * (k + 1) / (n * 8), Y1], fill=(*_mix(_mix(rojo, (0, 0, 0), .55), _mix(rojo, (255, 255, 255), .12), luz), 255))
        paso = (X1 - X0) / 9
        for k in range(9):
            d.pieslice([X0 + paso * k, Y0 - 52 * S, X0 + paso * (k + 1), Y0 + 56 * S], 0, 180, fill=(*_mix(rojo, (0, 0, 0), .12 if k % 2 else .3), 255), outline=(*acc, 255), width=8)
    else:      # simple
        d.rectangle([X0, Y0, X1, Y1], fill=(*acc, 255))

    im.paste((0, 0, 0, 0), (x, y, x1, y1))
    if fam == "esquineras":      # triángulos de álbum, encima de la foto
        d = ImageDraw.Draw(im)
        l = 92 * S
        for px, py, sx, sy in ((X0, Y0, 1, 1), (X1, Y0, -1, 1), (X0, Y1, 1, -1), (X1, Y1, -1, -1)):
            d.polygon([(px, py), (px + sx * l, py), (px, py + sy * l)], fill=(*_mix(acc, (0, 0, 0), .15), 255))
            d.line([(px + sx * (l - 24), py + sy * 12), (px + sx * 12, py + sy * (l - 24))], fill=(255, 255, 255, 130), width=5)
    im = im.resize((W, H), Image.LANCZOS)
    if etiqueta:      # imágenes de Flow: letrero corto sobre el borde de arriba
        import marco_flow
        d = ImageDraw.Draw(im)
        ex, ey, ew, _ = ventana
        txt, f = marco_flow._etiqueta(etiqueta, int(ew * .5))
        bw, bh = int(f.getlength(txt)) + 46, f.size + 22
        bx = ex + 26 if rng.random() < .5 else ex + ew - bw - 26
        by = ey + 14
        d.rectangle([bx, by, bx + bw, by + bh], fill=(255, 255, 255, 255))
        d.rectangle([bx, by, bx + 12, by + bh], fill=(*acc, 255))
        d.text((bx + 30, by + 8), txt, font=f, fill=(20, 20, 26, 255))
    return im, ventana


PARPADEAN = {"foquitos", "marquesina", "guirnalda", "visor"}


def enmarcar(src, dst, spec, etiqueta="", filtro_clip="", tmp=None, fps=30):
    """Clip + marco + fondo → 1920x1080 de la misma duración. True si salió."""
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    tmp = pathlib.Path(tmp or dst.parent)
    tag = hashlib.md5(str(dst).encode()).hexdigest()[:8]
    capas = [tmp / f"_mr_{tag}_fondo.png", tmp / f"_mr_{tag}_0.png"] + ([tmp / f"_mr_{tag}_1.png"] if spec["marco"] in PARPADEAN else [])
    salida = dst.with_name(f"_tmp_{dst.name}")
    try:
        fondo(spec).save(capas[0], compress_level=1)
        for i, c in enumerate(capas[1:]):
            im, (wx, wy, ww, wh) = marco(spec, etiqueta, i)
            im.save(c, compress_level=1)
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)]).decode().strip())
        graf = (f"[1:v]{filtro_clip + ',' if filtro_clip else ''}scale={ww}:{wh}:force_original_aspect_ratio=increase,crop={ww}:{wh},fps={fps},setsar=1[v];"
                f"[0:v][v]overlay={wx}:{wy}:shortest=1[b];")
        graf += ("[b][2:v]overlay=0:0:shortest=1,format=yuv420p[o]" if len(capas) == 2 else
                 "[b][2:v]overlay=0:0:shortest=1:enable='lt(mod(t,1),0.5)'[c];[c][3:v]overlay=0:0:shortest=1:enable='gte(mod(t,1),0.5)',format=yuv420p[o]")
        lazo = ["-loop", "1", "-framerate", str(fps), "-i"]
        cmd = [FFMPEG, "-y", "-v", "error", *lazo, str(capas[0]), "-i", str(src)]
        for c in capas[1:]:
            cmd += [*lazo, str(c)]
        r = subprocess.run(cmd + ["-filter_complex", graf, "-map", "[o]", "-t", f"{dur:.3f}", "-r", str(fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-an", str(salida)],
                           capture_output=True, text=True)
        if r.returncode:
            print(r.stderr[-300:])
            return False
        salida.replace(dst)
        return dst.exists()
    finally:
        for c in (*capas, salida):
            c.unlink(missing_ok=True)


def hoja(salida, imagen=None):
    """Todas las familias y variantes en una sola imagen, para verlas de un vistazo."""
    todos = [(f, v) for f, (vs, _) in FAMILIAS.items() for v in vs]
    cols, an, al = 6, 480, 270
    lam = Image.new("RGB", (cols * an, -(-len(todos) // cols) * al))
    for i, (f, v) in enumerate(todos):
        sp = {"marco": f, "variante": v, "fondo": FONDOS[i % len(FONDOS)], "paleta": list(PALETAS)[i % len(PALETAS)], "escala": .66, "dx": 0, "dy": 0, "seed": i}
        b = fondo(sp).convert("RGBA")
        im, (x, y, w, h) = marco(sp)
        b.paste(Image.open(imagen).convert("RGB").resize((w, h)) if imagen else Image.new("RGB", (w, h), (120, 124, 132)), (x, y))
        b.alpha_composite(im)
        lam.paste(b.convert("RGB").resize((an, al), Image.LANCZOS), (i % cols * an, i // cols * al))
    lam.save(salida)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--hoja":
        hoja(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        sys.exit(__doc__)

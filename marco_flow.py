#!/usr/bin/env python3
"""marco_flow.py — Mete un clip de Flow (ya con su movimiento) dentro de un marco sobre un fondo, con una etiqueta arriba.

Para que las imágenes de Flow no se vean todas iguales (riesgo de «plantilla / contenido en masa»):
  · el tamaño y la posición del recuadro cambian en cada clip,
  · el fondo cambia (rayas, formas, puntos, cuadrícula, rayos, ondas) y su paleta también,
  · arriba va siempre una etiqueta corta de lo que se ve o se dice (ciudad, monto, «archivo secreto»…).
El movimiento del clip (zoompan) NO se toca: solo se coloca dentro del marco.

  python3 marco_flow.py clip.mp4 salida.mp4 "ETIQUETA" [--seed N]
  python3 marco_flow.py --muestras carpeta_salida clip.mp4        (6 PNG de ejemplo, para elegir)
"""
import argparse, hashlib, math, pathlib, random, subprocess, sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1920, 1080, 25
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FUENTES = ["/System/Library/Fonts/Supplemental/Arial Black.ttf", "/System/Library/Fonts/Supplemental/Impact.ttf",
           "/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"]
MONO = ["/System/Library/Fonts/Menlo.ttc", "/System/Library/Fonts/Supplemental/Courier New Bold.ttf"]

# (fondo oscuro, fondo claro, acento, tarjeta, texto sobre tarjeta)
PALETAS = {
    "azul":     ((14, 40, 96), (30, 84, 170), (255, 200, 40), (16, 30, 70), (255, 255, 255)),
    "amarillo": ((235, 178, 20), (255, 213, 74), (214, 40, 57), (40, 30, 20), (255, 255, 255)),
    "rojo":     ((120, 14, 26), (190, 32, 46), (255, 226, 140), (30, 12, 14), (255, 255, 255)),
    "verde":    ((12, 82, 70), (28, 140, 112), (255, 214, 90), (10, 44, 40), (255, 255, 255)),
    "morado":   ((52, 26, 110), (104, 64, 190), (120, 230, 210), (28, 16, 64), (255, 255, 255)),
    "naranja":  ((196, 78, 12), (250, 130, 36), (20, 40, 90), (60, 28, 10), (255, 255, 255)),
    "grafito":  ((24, 26, 32), (54, 58, 70), (255, 188, 36), (14, 14, 18), (255, 255, 255)),
    "crema":    ((226, 208, 170), (245, 232, 200), (28, 70, 150), (40, 34, 26), (255, 250, 235)),
}
ESTILOS = ["rayas", "formas", "puntos", "cuadricula", "rayos", "ondas"]
BARRAS = ["claqueta", "solida", "cinta"]


def fuente(tam, mono=False):
    for f in (MONO if mono else FUENTES):
        try:
            return ImageFont.truetype(f, tam)
        except Exception:
            continue
    return ImageFont.load_default()


def _mezcla(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def fondo(estilo, paleta, rng):
    osc, cla, acc, _, _ = PALETAS[paleta]
    im = Image.new("RGB", (W, H), osc)
    d = ImageDraw.Draw(im, "RGBA")
    if estilo == "rayas":                 # degradado + rayas diagonales + textos de claqueta en los lados
        for y in range(H):
            d.line([(0, y), (W, y)], fill=_mezcla(osc, cla, y / H * 0.55))
        ancho, paso = rng.randint(70, 120), rng.randint(190, 280)
        for x in range(-H, W + H, paso):
            d.polygon([(x, 0), (x + ancho, 0), (x + ancho - H, H), (x - H, H)], fill=(*cla, 70))
        f = fuente(34, True)
        for i, y in enumerate(range(60, H, 86)):
            d.text((24, y), f"TOMA {(i * 3) % 9 + 1}", font=f, fill=(*cla, 150))
            d.text((W - 210, y), f"ESC. {(i * 2) % 9 + 1}", font=f, fill=(*cla, 150))
    elif estilo == "formas":              # estilo «Memphis»: formas planas sueltas
        d.rectangle([0, 0, W, H], fill=cla)
        for _ in range(rng.randint(26, 36)):
            x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(26, 90)
            col = rng.choice([osc, acc, _mezcla(osc, cla, .5), (255, 255, 255)])
            k = rng.choice(["c", "t", "a", "z", "x"])
            if k == "c":
                d.ellipse([x - r, y - r, x + r, y + r], fill=(*col, 235))
            elif k == "t":
                d.polygon([(x, y - r), (x + r, y + r), (x - r, y + r)], fill=(*col, 235))
            elif k == "a":
                d.ellipse([x - r, y - r, x + r, y + r], outline=(*col, 235), width=14)
            elif k == "z":
                pts = [(x + i * r // 2, y + (r // 2 if i % 2 else 0)) for i in range(-3, 4)]
                d.line(pts, fill=(*col, 235), width=14)
            else:
                d.line([(x - r, y - r), (x + r, y + r)], fill=(*col, 235), width=14)
                d.line([(x - r, y + r), (x + r, y - r)], fill=(*col, 235), width=14)
    elif estilo == "puntos":              # trama de puntos
        d.rectangle([0, 0, W, H], fill=osc)
        paso = rng.randint(34, 52)
        for j, y in enumerate(range(0, H + paso, paso)):
            for x in range(-paso, W + paso, paso):
                xx = x + (paso // 2 if j % 2 else 0)
                r = int(paso * .34 * (0.35 + 0.65 * (x / W)))
                d.ellipse([xx - r, y - r, xx + r, y + r], fill=(*cla, 255))
    elif estilo == "cuadricula":          # plano técnico
        d.rectangle([0, 0, W, H], fill=osc)
        paso = rng.choice([60, 80, 100])
        for x in range(0, W, paso):
            d.line([(x, 0), (x, H)], fill=(*cla, 120), width=2 if x % (paso * 4) else 4)
        for y in range(0, H, paso):
            d.line([(0, y), (W, y)], fill=(*cla, 120), width=2 if y % (paso * 4) else 4)
    elif estilo == "rayos":               # rayos desde el centro
        n, cx, cy = rng.choice([16, 20, 24]), W // 2 + rng.randint(-200, 200), H // 2 + rng.randint(-120, 120)
        d.rectangle([0, 0, W, H], fill=osc)
        for i in range(n):
            a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n
            d.polygon([(cx, cy), (cx + 3000 * math.cos(a0), cy + 3000 * math.sin(a0)), (cx + 3000 * math.cos(a1), cy + 3000 * math.sin(a1))], fill=(*cla, 255))
    else:                                 # ondas
        d.rectangle([0, 0, W, H], fill=osc)
        for k, y0 in enumerate(range(-40, H + 80, 90)):
            amp, fase = rng.randint(24, 46), rng.random() * 6
            pts = [(x, y0 + amp * math.sin(x / 150 + fase + k)) for x in range(0, W + 20, 20)]
            d.polygon(pts + [(W, H + 200), (0, H + 200)], fill=(*_mezcla(osc, cla, k / 12), 255))
    return im.filter(ImageFilter.GaussianBlur(1.2)) if estilo in ("formas", "puntos") else im


OSCURAS = ("azul", "morado", "grafito", "rojo")     # timeline nuevo: fondos oscuros, sin verde, amarillo, naranja, crema ni rosa


def plan(n, semilla=0, oscuras=False):
    """n especificaciones, una por clip. No se repite ninguna combinación (estilo × paleta = 48) hasta haberlas usado todas,
    y dos clips seguidos nunca comparten ni estilo ni color."""
    rng = random.Random(semilla)
    combos = [(e, p) for e in ESTILOS for p in PALETAS if not oscuras or p in OSCURAS]
    out, pozo, ult = [], [], None
    while len(out) < n:
        if not pozo:
            pozo = combos[:]
            rng.shuffle(pozo)
        k = next((i for i, (e, p) in enumerate(pozo) if not ult or (e != ult[0] and p != ult[1])), None)
        if k is None:       # lo que queda choca con el clip anterior: se baraja otra vuelta y se sigue
            extra = combos[:]
            rng.shuffle(extra)
            pozo += extra
            continue
        e, p = pozo.pop(k)
        ult = (e, p)
        out.append({"estilo": e, "paleta": p, "escala": round(rng.uniform(.60, .78), 3), "dx": rng.randint(-90, 90), "dy": rng.randint(-14, 14),
                    "barra": rng.choice(BARRAS), "lado": rng.choice(["izq", "der"]), "seed": rng.randint(0, 10 ** 6)})
    return out


def _etiqueta(txt, maxw):
    """Texto en mayúsculas que cabe en `maxw`: baja el tamaño y, si hace falta, corta con «…»."""
    txt = " ".join(str(txt).upper().split())
    for tam in (44, 40, 36, 32, 28):
        f = fuente(tam)
        if f.getlength(txt) <= maxw:
            return txt, f
    while len(txt) > 4 and f.getlength(txt + "…") > maxw:
        txt = txt[:-1].rstrip()
    return txt + "…", f


def marco(spec, etiqueta):
    """(imagen RGBA con la ventana transparente, (x, y, ancho, alto) de la ventana del clip)."""
    osc, cla, acc, tarjeta, tinta = PALETAS[spec["paleta"]]
    rng = random.Random(spec["seed"])
    ww = int(W * spec["escala"]) // 2 * 2
    wh = int(ww * 9 / 16) // 2 * 2
    pad, barra = rng.randint(16, 26), rng.randint(70, 86)
    cw, ch = ww + 2 * pad, barra + pad + wh + pad
    cx = min(max(W // 2 + spec["dx"] - cw // 2, 24), W - cw - 24)
    cy = min(max((H - ch) // 2 + spec["dy"], 24), H - ch - 24)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle([cx + 10, cy + 14, cx + cw + 10, cy + ch + 14], 18, fill=(0, 0, 0, 150))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([cx, cy, cx + cw, cy + ch], 16, fill=tarjeta)
    # barra superior
    if spec["barra"] == "claqueta":
        franja = Image.new("RGBA", (cw, barra), (245, 245, 245, 255))
        fd = ImageDraw.Draw(franja)
        for x in range(-barra, cw + barra, barra):
            fd.polygon([(x, barra), (x + barra // 2, 0), (x + barra, 0), (x + barra // 2, barra)], fill=(18, 18, 22, 255))
        mascara = Image.new("L", (cw, barra), 0)
        ImageDraw.Draw(mascara).rounded_rectangle([0, 0, cw, barra + 30], 16, fill=255)
        im.paste(franja, (cx, cy), mascara)
    elif spec["barra"] == "solida":
        d.rounded_rectangle([cx, cy, cx + cw, cy + barra + 14], 16, fill=acc)
        d.rectangle([cx, cy + barra - 4, cx + cw, cy + barra + 14], fill=tarjeta)
        for i in range(0, cw, 34):
            d.ellipse([cx + 14 + i, cy + barra // 2 - 5, cx + 24 + i, cy + barra // 2 + 5], fill=(*tarjeta, 255))
    else:
        d.rectangle([cx, cy + barra - 6, cx + cw, cy + barra], fill=acc)
    # etiqueta (siempre arriba)
    if etiqueta:      # sin etiqueta (imágenes web) la barra queda limpia
        maxw = int(cw * .5)
        txt, f = _etiqueta(etiqueta, maxw)
        tw, th = int(f.getlength(txt)), f.size
        bw, bh = tw + 46, th + 22
        bx = cx + cw - bw - 22 if spec["lado"] == "der" else cx + 22
        by = cy + (barra - bh) // 2 + (2 if spec["barra"] != "claqueta" else 0)
        d.rectangle([bx, by, bx + bw, by + bh], fill=(255, 255, 255))
        d.rectangle([bx, by, bx + 12, by + bh], fill=acc if spec["barra"] != "solida" else osc)
        d.text((bx + 30, by + 8), txt, font=f, fill=(20, 20, 26))
    # ventana transparente del clip
    wx, wy = cx + pad, cy + barra + pad
    d.rectangle([wx - 3, wy - 3, wx + ww + 3, wy + wh + 3], fill=(*acc, 255))
    ventana = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
    im.paste(ventana, (wx, wy))
    return im, (wx, wy, ww, wh)


def enmarcar(src, dst, spec, etiqueta, tmp=None):
    """Clip + marco → clip 1920x1080 de la misma duración. True si salió."""
    if "variante" in spec:      # diseños nuevos (marcos.py); los de antes se siguen dibujando aquí
        import marcos
        return marcos.enmarcar(src, dst, spec, etiqueta, tmp=tmp, fps=FPS)
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    tmp = pathlib.Path(tmp or dst.parent)
    tag = hashlib.md5(str(dst).encode()).hexdigest()[:8]
    fb, fm = tmp / f"_marco_fondo_{tag}.png", tmp / f"_marco_card_{tag}.png"
    fondo(spec["estilo"], spec["paleta"], random.Random(spec["seed"])).save(fb)
    im, (wx, wy, ww, wh) = marco(spec, etiqueta)
    im.save(fm)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)]).decode().strip())
    graf = f"[1:v]scale={ww}:{wh},setsar=1[v];[0:v][v]overlay={wx}:{wy}:shortest=1[b];[b][2:v]overlay=0:0:shortest=1,format=yuv420p[o]"
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(fb), "-i", str(src), "-loop", "1", "-framerate", str(FPS), "-i", str(fm),
                        "-filter_complex", graf, "-map", "[o]", "-t", f"{dur:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-an", str(dst)],
                       capture_output=True, text=True)
    for f in (fb, fm):
        f.unlink(missing_ok=True)
    if r.returncode:
        print(r.stderr[-400:])
    return r.returncode == 0 and dst.exists()


def muestra_png(imagen, salida, spec, etiqueta):
    """Una imagen fija con el marco (para elegir el diseño sin renderizar video)."""
    fondo_im = fondo(spec["estilo"], spec["paleta"], random.Random(spec["seed"])).convert("RGBA")
    im, (wx, wy, ww, wh) = marco(spec, etiqueta)
    foto = Image.open(imagen).convert("RGBA").resize((ww, wh))
    fondo_im.paste(foto, (wx, wy))
    fondo_im.alpha_composite(im)
    fondo_im.convert("RGB").save(salida)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("c", nargs="?", default="")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--muestras", action="store_true")
    a = ap.parse_args()
    if a.muestras:
        carpeta = pathlib.Path(a.a)
        carpeta.mkdir(parents=True, exist_ok=True)
        etiquetas = ["VILLAHERMOSA, TABASCO", "ARCHIVO SECRETO", "$ 4.5 MILLONES", "ABRIL DE 1995", "LA CASA DE LAS LOMAS", "SIN PRUEBAS"]
        for i, (s, e) in enumerate(zip(plan(6, a.seed), etiquetas), 1):
            muestra_png(a.b, carpeta / f"muestra_{i}.png", s, e)
            print(i, s["estilo"], s["paleta"], s["escala"], s["barra"])
    else:
        sys.exit(0 if enmarcar(a.a, a.b, plan(1, a.seed)[0], a.c or "ARCHIVO") else 1)

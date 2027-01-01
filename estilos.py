"""Estilos clonados (config/estilos/*.json) y cuáles usa cada video (máximo 2): 05-montaje/estilos_elegidos.json."""
import colorsys, json, pathlib, re, subprocess

RAIZ = pathlib.Path(__file__).resolve().parent
CARPETA = RAIZ / "config" / "estilos"


def todos():
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(CARPETA.glob("*.json"))]


def elegir(video, slugs):
    validos = [s for s in slugs if (CARPETA / f"{s}.json").name in {f.name for f in CARPETA.glob("*.json")}][:2]
    destino = pathlib.Path(video) / "05-montaje" / "estilos_elegidos.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(validos), encoding="utf-8")
    return validos


def de_video(video):
    """Las fichas elegidas para el video (lista vacía si no eligió ninguna)."""
    f = pathlib.Path(video) / "05-montaje" / "estilos_elegidos.json"
    if not f.exists():
        return []
    fichas = {x["slug"]: x for x in todos()}
    return [fichas[s] for s in json.loads(f.read_text(encoding="utf-8")) if s in fichas]


def juntar(video, clave):
    """Unión sin repetir de una lista (planos, temas_mapa) entre los estilos elegidos."""
    return list(dict.fromkeys(x for e in de_video(video) for x in e.get(clave, [])))


def mezcla(video):
    """Mezcla de relleno según lo que muestran los canales: video -> clips de YT y collage; fotos -> grandes y con diseño."""
    fichas = de_video(video)
    if not fichas:
        return {}
    media = lambda k: sum(float(e.get("visual", {}).get(k, 0)) for e in fichas) / len(fichas)
    clips, fotos = media("video_archivo"), media("foto_real") + media("documento") + media("imagen_ia")
    if not clips + fotos:
        return {}
    c = round(100 * clips / (clips + fotos))
    c = min(max(c, 20), 70)           # siempre queda algo de cada cosa
    return {"yt": round(c / 2), "collage": c - round(c / 2), "grande": round((100 - c) / 2), "chica": 100 - c - round((100 - c) / 2)}


# ── El aspecto del estilo (blanco y negro, sepia, colores) llega a TODO: clips, fotos, Flow y planos animados ──
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def look(video):
    """Aspecto del primer estilo elegido, o None. Las fichas viejas (sin «look») lo sacan de sus medidas de color."""
    fichas = de_video(video)
    if not fichas:
        return None
    e = fichas[0]
    d, r = e.get("look") or {}, e.get("ritmo", {})
    modo = d.get("modo")
    if modo not in ("bn", "sepia", "color"):
        modo = "bn" if float(r.get("pct_blanco_y_negro", 0)) >= 70 else "color"
    try:
        sat = float(d["saturacion"]) / 100
    except (KeyError, TypeError, ValueError):
        sat = float(r.get("saturacion_media", 15)) / 15
    pal = {k: v for k, v in (d.get("paleta") or {}).items() if k in ("fondo", "papel", "tinta", "acento") and _HEX.fullmatch(str(v))}
    return {"modo": modo, "saturacion": min(max(sat, 0.4), 1.0), "paleta": pal, "vineta": d.get("vineta") is True, "grano": d.get("grano") is True}


def _hls(c):
    return colorsys.rgb_to_hls(*(x / 255 for x in bytes.fromhex(c[1:])))


def _sin_rosado(h, luz):
    """Un rojo claro se ve rosado (el usuario no lo quiere): se queda en rojo firme."""
    return min(luz, 0.5) if h >= 0.93 or h <= 0.06 else luz


def _con_acento(l):
    """¿El blanco y negro del canal lleva un color de acento (p. ej. rojo)?"""
    a = l["paleta"].get("acento")
    return bool(a) and _hls(a)[2] >= 0.35 and 0.15 < _hls(a)[1] < 0.85


def _acento_invade(clip, acento):
    """¿El acento llena más de una cuarta parte del cuadro? Entonces ya no es un detalle y el plano va todo en gris."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2", "-i", str(clip), "-frames:v", "1", "-vf", "scale=64:36", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, timeout=60).stdout
    if not r:
        return True
    h0 = _hls(acento)[0]
    px = [colorsys.rgb_to_hls(*(x / 255 for x in r[i:i + 3])) for i in range(0, len(r) - 2, 3)]
    return sum(s > 0.35 and l > 0.1 and min(abs(h - h0), 1 - abs(h - h0)) < 0.06 for h, l, s in px) > 0.25 * len(px)


def filtro(video, plano=None):
    """Filtro de ffmpeg con el aspecto del estilo ('' si el video no tiene). plano = archivo de un plano animado: conserva el color de acento en los detalles."""
    l = look(video)
    if not l:
        return ""
    if l["modo"] == "bn":
        f = [f"colorhold=color=0x{l['paleta']['acento'][1:]}:similarity=0.16:blend=0.06" if plano and _con_acento(l) and not _acento_invade(plano, l["paleta"]["acento"]) else "hue=s=0", "eq=contrast=1.06"]
    elif l["modo"] == "sepia":
        f = ["colorchannelmixer=.393:.769:.189:0:.349:.686:.168:0:.272:.534:.131", "eq=saturation=0.7"]
    else:
        f = [f"eq=saturation={l['saturacion']:.2f}"] if l["saturacion"] < 0.97 and not plano else []
    if l["vineta"]:
        f.append("vignette=PI/5")
    if l["grano"]:
        f.append("noise=alls=6:allf=t")
    return ",".join(f)


def css(video):
    """El mismo aspecto para las vistas previas del dashboard."""
    l = look(video)
    if not l:
        return ""
    f = {"bn": "grayscale(1) contrast(1.06)", "sepia": "sepia(.7)"}.get(l["modo"], f"saturate({l['saturacion']:.2f})")
    return f"video, img.thumb {{ filter: {f}; }}"


def pintar(texto, video):
    """Cambia los colores escritos en un plano (#hex y rgb) por los del estilo: fondos, papel y acento. Sin paleta, no toca nada."""
    l = look(video)
    if not l or not l["paleta"]:
        return texto
    pal = l["paleta"]

    def uno(r, g, b):
        h, luz, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if s < 0.12 or luz < 0.03 or luz > 0.97:
            return r, g, b
        clave = "fondo" if luz < 0.28 or (luz <= 0.8 and s < 0.6) else "papel" if luz > 0.6 else "acento"      # los tonos claros son notas y papeles enteros: nunca van del color de acento
        if clave not in pal:
            return r, g, b
        hh, _, ss = _hls(pal[clave])
        if clave == "acento":
            luz = _sin_rosado(hh, luz)
        return tuple(round(x * 255) for x in colorsys.hls_to_rgb(hh, luz, ss))

    texto = re.sub(r"#([0-9a-fA-F]{6})(?![0-9a-zA-Z_])|#([0-9a-fA-F]{6})(?=[0-9a-fA-F]{2}\b)",
                   lambda m: "#%02x%02x%02x" % uno(*bytes.fromhex(m[1] or m[2])), texto)
    return re.sub(r"(rgba?\(\s*)(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", lambda m: m[1] + "%d,%d,%d" % uno(*(int(m[i]) for i in (2, 3, 4))), texto)


def fotos_en_gris(carpeta_public, video):
    """Con estilo en blanco y negro, las fotos copiadas para un plano pasan a gris: así el acento queda en los trazos y no en una cortina o una camisa."""
    l = look(video)
    if not l or l["modo"] != "bn":
        return
    from PIL import Image
    for f in pathlib.Path(carpeta_public).iterdir():
        if f.is_symlink() or f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        with Image.open(f) as im:
            gris = im.convert("LA").convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("L").convert("RGB")
        gris.save(f, **({} if f.suffix.lower() == ".png" else {"quality": 92}))


def rotulo(png, video):
    """Rótulos y cifras se pintan al final, encima del video ya filtrado: aquí su amarillo fijo pasa al acento del estilo (claro, para que se lea)."""
    l = look(video)
    if not l or (l["modo"] == "color" and "acento" not in l["paleta"]):
        return
    from PIL import Image, ImageChops, ImageOps
    im = Image.open(png).convert("RGBA")
    r, g, b, alfa = im.split()
    h, luz, s = _hls(l["paleta"].get("acento", "#d8d8d8"))
    claro = tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, _sin_rosado(h, max(luz, 0.68)), s))
    amarillo = ImageChops.subtract(ImageChops.darker(r, g), b).point(lambda x: min(255, round(x * 255 / 212)))
    base = im.convert("RGB")
    if l["modo"] != "color":
        base = ImageOps.grayscale(base).convert("RGB")
    sal = Image.composite(Image.new("RGB", im.size, claro), base, amarillo)
    sal.putalpha(alfa)
    sal.save(png)

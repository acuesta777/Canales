"""Variación del plano V07 (mapa ilustrado): cada video recibe un estilo, cámara, ruta, ficha, entrada y prompts distintos,
rotando por canal (lo más antiguo primero) y evitando lo último que usaron los otros canales. Las imágenes salen de ai33
y se guardan en 05-montaje/recorrido_arte/ para no pagarlas dos veces."""
import hashlib, json, pathlib, random, time

from PIL import Image

import estructuras, historial

# tema: fondo (prompt), técnica de dibujo, y colores; "tinta" repinta el dibujo en fondos oscuros
TEMAS = {
    "pergamino":   dict(fondo="old aged parchment paper, warm cream and ochre, stains and creases", tecnica="vintage sepia engraving with soft watercolor", base="#e9d8b0", tierra="150,105,45", borde="#6b4a26", ruta="#8c1f14", texto="#2c1b0a", halo="#f0e2c0", tinta=None, letra="Georgia"),
    "acuarela":    dict(fondo="white cold-pressed watercolor paper with very faint pale blue washes", tecnica="loose colorful watercolor with thin pencil lines", base="#eef2f3", tierra="72,140,110", borde="#47705f", ruta="#c0432c", texto="#1f3440", halo="#ffffff", tinta=None, letra="Palatino"),
    "cuaderno":    dict(fondo="blank squared notebook paper page, slightly crumpled, soft daylight", tecnica="hand drawn blue ballpoint pen doodle with crosshatching", base="#f4f4ee", tierra="60,90,170", borde="#2f468f", ruta="#d23b2f", texto="#1d2a5c", halo="#ffffff", tinta=None, letra="Bradley Hand"),
    "collage":     dict(fondo="kraft brown cardboard texture with torn paper scraps only at the edges", tecnica="paper cut-out collage with flat bold colors", base="#c9a878", tierra="92,62,35", borde="#4a321d", ruta="#14575c", texto="#22160c", halo="#efe2c8", tinta=None, letra="Futura"),
    "pizarra":     dict(fondo="dark green school chalkboard with faint chalk smudges", tecnica="simple white chalk line drawing drawn in black ink", base="#1f3b30", tierra="220,235,225", borde="#d9e6dd", ruta="#ffd54a", texto="#f4f7f2", halo="#183027", tinta=(240, 244, 236), letra="Chalkboard"),
    "plano_azul":  dict(fondo="deep blue architect blueprint paper with a very faint grid", tecnica="technical architectural line drawing in black ink", base="#0f3562", tierra="150,200,255", borde="#a9d2ff", ruta="#ffffff", texto="#e8f3ff", halo="#0b2a4f", tinta=(205, 228, 255), letra="Menlo"),
    "noche":       dict(fondo="dark navy night sky texture with subtle grain and faint stars", tecnica="clean fine-line illustration in black ink", base="#0c1b2a", tierra="90,150,160", borde="#7fb4bd", ruta="#ffb627", texto="#ffffff", halo="#0c1b2a", tinta=(255, 214, 140), letra="Helvetica"),
    "expediente":  dict(fondo="old manila case file folder paper on a dark desk, paper grain and coffee stain", tecnica="black ink police sketch with red pencil accents", base="#d8c193", tierra="70,60,45", borde="#3d3428", ruta="#b3121b", texto="#1b140c", halo="#efe0bd", tinta=None, letra="Courier New"),
}
CAMARAS = ["viaje", "seguimiento", "cenital_giro", "latigazo", "vuelo"]
RUTAS = ["puntos", "rayas", "linea", "doble"]
FICHAS = ["arriba", "lado", "abajo"]
ENTRADAS = ["rebote", "caida", "barrido"]
ENFOQUES = ["a wide view from across the water", "a street-level view", "a high bird's-eye view", "a close view of one emblematic building", "a view framed by local vegetation"]
EJES = {"tema": list(TEMAS), "camara": CAMARAS, "ruta": RUTAS, "ficha": FICHAS, "entrada": ENTRADAS, "enfoque": ENFOQUES}


def perfil(carpeta):
    """El perfil del video; se elige una sola vez y queda guardado en el historial."""
    c = pathlib.Path(carpeta).resolve()
    yo, canal = f"{c.parent.name}/{c.name}", estructuras.canal_de(c)
    data = historial.cargar()
    lista = data.setdefault("mapas", [])
    for e in lista:
        if e["video"] == yo:
            return e
    azar = random.Random(hashlib.sha1(f"{canal}|{yo}".encode()).hexdigest())
    ultimos = {e["canal"]: e for e in lista if e["canal"] != canal}.values()
    nuevo = {"video": yo, "canal": canal, "fecha": str(historial.date.today())}
    import estilos
    pedidos = [t for t in estilos.juntar(carpeta, "temas_mapa") if t in TEMAS]
    for eje, opciones in {**EJES, **({"tema": pedidos} if pedidos else {})}.items():
        antes = [e.get(eje) for e in lista if e["canal"] == canal]
        def edad(o):
            usado = max((i for i, v in enumerate(antes) if v == o), default=-1)
            return (usado, sum(e.get(eje) == o for e in ultimos), azar.random())
        nuevo[eje] = min(opciones, key=edad)
    lista.append(nuevo)
    historial.guardar(data)
    return nuevo


def _ai33(prompt, destino):
    import imagen_ai33pro as a
    clave = a.load_key()
    crudo = a.api_get

    def paciente(ruta, k):   # una caída al consultar no debe volver a pedir (ni pagar) la imagen
        for _ in range(12):
            try:
                return crudo(ruta, k)
            except OSError:
                time.sleep(10)
        return crudo(ruta, k)

    a.api_get = paciente
    try:
        meta, _ = a._try_generate(prompt, "gemini-2.5-flash-image", clave)
    finally:
        a.api_get = crudo

    def url(o):
        if isinstance(o, str):
            return o if o.startswith("http") else None
        for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
            if url(v):
                return url(v)

    a.download_file(url(meta), destino)


def _imagen(prompt, cache):
    ruta = cache / (hashlib.sha1(prompt.encode()).hexdigest()[:12] + ".jpg")
    if not ruta.exists():
        cache.mkdir(parents=True, exist_ok=True)
        _ai33(prompt, ruta)
    return ruta


def _separar(hoja, n):
    """Corta la hoja en n dibujos buscando los huecos en blanco; si no cuadran, en partes iguales."""
    im = Image.open(hoja).convert("RGB")
    tinta = im.convert("L").point(lambda v: 255 if v < 235 else 0)
    w, h = im.size
    cols = [tinta.crop((x, 0, x + 1, h)).getbbox() is not None for x in range(w)]
    tramos = []
    for x, hay in enumerate(cols):
        if hay:
            if tramos and x - tramos[-1][1] <= w // 60:
                tramos[-1][1] = x
            else:
                tramos.append([x, x])
    tramos = [t for t in tramos if t[1] - t[0] > w // 30]
    if len(tramos) != n:
        tramos = [[i * w // n, (i + 1) * w // n] for i in range(n)]
    partes = []
    for a, b in tramos:
        p = im.crop((a, 0, b + 1, h))
        caja = tinta.crop((a, 0, b + 1, h)).getbbox()
        partes.append(p.crop(caja) if caja else p)
    return partes


def _recortar(img, color, destino):
    """Blanco → transparente; en fondos oscuros el trazo se repinta con el color del tema."""
    alfa = img.convert("L").point(lambda v: 0 if v > 240 else min(255, int((240 - v) * (2.2 if color else 4))))
    out = (Image.new("RGB", img.size, color) if color else img).convert("RGBA")
    out.putalpha(alfa)
    out.save(destino)


def arte(carpeta, p, paradas, publico):
    """Deja en `publico` el fondo y un dibujo por parada. Devuelve (hay_fondo, [nombres])."""
    tema = TEMAS[p["tema"]]
    cache = pathlib.Path(carpeta) / "05-montaje" / "recorrido_arte"
    fondo = _imagen(f"Flat top-down full-frame texture: {tema['fondo']}. Completely empty: no map, no drawings, no text, no letters. 16:9.", cache)
    Image.open(fondo).convert("RGB").save(publico / "fondo.jpg")
    nombres = []
    for g in range(0, len(paradas), 5):
        grupo = paradas[g:g + 5]
        temas = " ".join(f"{i + 1}) {x.get('dibujo') or 'an iconic landmark of ' + x['lugar']}, shown as {p['enfoque']};" for i, x in enumerate(grupo))
        hoja = _imagen(f"Sheet of exactly {len(grupo)} separate small illustrations in {tema['tecnica']} style, in one single horizontal row, "
                       f"evenly spaced with very wide empty gaps, on a PURE WHITE background, no frames, no text, no letters, no logos, "
                       f"no recognizable real people. From left to right: {temas}", cache)
        for img in _separar(hoja, len(grupo)):
            nombres.append(f"d{len(nombres)}.png")
            _recortar(img, tema["tinta"], publico / nombres[-1])
    return nombres

"""Diseño propio por video (fondo, letra, tarjeta, posición de la foto) para planos de foto+frase y fichas.
Elige el menos usado en los últimos videos y lo recuerda en config/temas_usados.json. Apagar: "diseno_propio": false en metadata.json."""
import json, pathlib, random, re, threading, zlib

RAIZ = pathlib.Path(__file__).resolve().parent
REGISTRO = RAIZ / "config" / "temas_usados.json"
_candado = threading.Lock()
_candado_t = threading.Lock()

def _rejilla(linea, base, n=80):
    return f"linear-gradient({linea} 3px,transparent 3px) 0 0/{n}px {n}px, linear-gradient(90deg,{linea} 3px,transparent 3px) 0 0/{n}px {n}px, {base}"

def _t(css, base, sobre, tinta, acento, papel, letra, adorno, marco, panel=True):
    return dict(css=css, base=base, sobre=sobre, tinta=tinta, acento=acento, papel=papel, letra=letra, adorno=adorno, marco=marco, panel=panel)

# COLORES OSCUROS (pedido del usuario 2026-12-30: «nada rosado, nada verde, no es un canal de cómic»).
# 7 paletas oscuras × 3 tramas = 21 diseños; nada de rosa, verde ni tonos pastel. Para volver a los diseños claros: "colores_oscuros": false no existe aún (se pidió fijo).
_PALETAS = {           # fondo, línea de la trama, acento, tarjeta clara, tipografía
    "negro_dorado": ("#0c0d10", "#2b2b30", "#d4a017", "#f3ecd8", "serif"),
    "azul_noche":   ("#0b1730", "#1f3358", "#4dabf7", "#eaf2ff", "sans"),
    "grafito_rojo": ("#16181d", "#2a2e36", "#d6453d", "#f2f2f2", "cartel"),
    "cafe_oscuro":  ("#1d130c", "#3a2a1c", "#d99a4e", "#f4e8d4", "serif"),
    "morado_noche": ("#1b1030", "#33224f", "#ffb02e", "#fff3dc", "sans"),
    "petroleo":     ("#0c2230", "#1d3d52", "#f2a93b", "#e8f1f7", "mano"),
    "negro_plata":  ("#0a0a0c", "#26262b", "#c9ced6", "#f4f5f7", "cartel"),
}
_TRAMAS = {
    "rejilla": (lambda l, b: _rejilla(l, b), "papel"),
    "rayas":   (lambda l, b: f"repeating-linear-gradient(45deg,{l} 0 6px,transparent 6px 54px), {b}", "cartel"),
    "puntos":  (lambda l, b: f"radial-gradient({l} 5px,transparent 7px) 0 0/64px 64px, {b}", "estrellas"),
}
TEMAS = {}
for _n, (_b, _l, _a, _p, _f) in _PALETAS.items():
    for _tn, (_fn, _ad) in _TRAMAS.items():
        TEMAS[f"{_n}_{_tn}"] = _t(_fn(_l, _b), _b, "#f4f6fa", _b, _a, _p, _f, _ad, f"12px solid {_a}")

GIROS = (0,)          # sin girar el tono: los colores oscuros se quedan como están
DISENOS = [f"{n}@{g}" for g in GIROS for n in TEMAS]

def diseno(clave):
    nombre, giro = clave.split("@")
    t = dict(TEMAS[nombre])
    if int(giro):
        from variar import _girar
        def gira(v):
            return re.sub(r"#([0-9a-fA-F]{6})", lambda m: "#%02x%02x%02x" % _girar(*bytes.fromhex(m[1]), int(giro)), v)
        t.update({k: gira(v) for k, v in t.items() if isinstance(v, str)})
    return t

def elegir(usados, mi_canal, carpeta):
    """Primero: un diseño que ningún otro canal tenga. Después: un fondo que este canal no haya usado hace poco."""
    ajenos = [d for c, v in usados.items() if c != mi_canal for d in v.values()]
    mios = list(usados.get(mi_canal, {}).values())
    fondo = lambda d: d.split("@")[0]
    return min(DISENOS, key=lambda d: (d in ajenos, fondo(d) in [fondo(x) for x in mios[-5:]], mios.count(d),
                                       [fondo(x) for x in ajenos].count(fondo(d)), zlib.crc32(f"{carpeta}{d}".encode())))

def canal(carpeta):
    carpeta = pathlib.Path(carpeta).resolve()
    m = carpeta / "metadata.json"
    return (json.loads(m.read_text(encoding="utf-8")).get("canal_yt") if m.exists() else None) or __import__('nombres').nicho(carpeta)

def activo(carpeta):
    m = pathlib.Path(carpeta) / "metadata.json"
    return not (m.exists() and json.loads(m.read_text(encoding="utf-8")).get("diseno_propio") is False)

def _clave(carpeta):
    carpeta = str(pathlib.Path(carpeta).resolve())
    with _candado:
        usados = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else {}
        mi_canal = canal(carpeta)
        del_canal = usados.setdefault(mi_canal, {})      # cada canal lleva su propia cuenta
        if del_canal.get(carpeta) not in DISENOS:
            del_canal[carpeta] = elegir(usados, mi_canal, carpeta)
            REGISTRO.parent.mkdir(exist_ok=True)
            REGISTRO.write_text(json.dumps(usados, ensure_ascii=False, indent=1))
        return del_canal[carpeta]


def tema(carpeta):
    return diseno(_clave(carpeta))


def secuencia(carpeta, n):
    """n diseños para este video SIN repetir ninguno (ni fondo ni color): primero los 8 fondos distintos, luego los mismos fondos en otro
    juego de color; dos seguidos nunca comparten fondo. El primero es el diseño del video."""
    # los fondos sin color (blanco, negro) no cambian al girar el tono: solo cuenta un diseño por aspecto real
    unicos, vistos_css = [], set()
    for d in DISENOS:
        if diseno(d)["css"] not in vistos_css:
            vistos_css.add(diseno(d)["css"])
            unicos.append(d)
    pedidos, n = max(n, 1), min(max(n, 1), len(unicos))
    azar = random.Random(zlib.crc32(str(pathlib.Path(carpeta).resolve()).encode()))
    orden = [_clave(carpeta)]
    pool = [d for d in unicos if diseno(d)["css"] != diseno(orden[0])["css"]]
    azar.shuffle(pool)
    while len(orden) < n:
        vistos = {d.split("@")[0] for d in orden[-(len(TEMAS) - 1):]}          # los últimos 7 fondos ya vistos
        sig = next((d for d in pool if d not in orden and d.split("@")[0] not in vistos), None) \
            or next(d for d in pool if d not in orden and d.split("@")[0] != orden[-1].split("@")[0])
        orden.append(sig)
    # más planos que diseños: se vuelve a empezar la vuelta (el mismo diseño reaparece a los 21 planos, con otra animación)
    return [diseno(orden[i % len(orden)]) for i in range(pedidos)]


def cuantos_frase(carpeta):
    """Planos de foto+frase del timeline (las fichas toman los diseños que vienen después de estos)."""
    tl = pathlib.Path(carpeta) / "05-montaje" / "timeline.json"
    if not tl.exists():
        return 0
    return sum(1 for x in json.loads(tl.read_text(encoding="utf-8"))["visual_timeline"]
               if x.get("type") == "plano_animado" and x.get("plano_tipo") == "frase" and "ficha" not in x)

def aplica(seg, carpeta, pieles):
    """Planos de foto con frase. El diario, la llamada a suscribirse, las listas y los datos conservan su plantilla."""
    return (activo(carpeta) and seg.get("plano_tipo") == "frase" and str(seg.get("atlas_id", "")).startswith("#")
            and seg["atlas_id"] in pieles and seg["atlas_id"] != "#26"
            and not re.search(r"suscr[íi]b|dale (un )?like|campanita|comp[áa]rtelo", seg.get("covers_text", ""), re.I))

def variantes(carpeta):
    """El diseño del video y otros dos que se alternan con él en los planos de frase."""
    principal = tema(carpeta)
    semilla = zlib.crc32(str(pathlib.Path(carpeta).resolve()).encode())
    otros = [d for d in DISENOS if TEMAS[d.split("@")[0]]["base"] != principal["base"] and diseno(d)["css"] != principal["css"]]
    azar, elegidos = random.Random(semilla), []
    while len(elegidos) < 2 and otros:
        d = azar.choice(otros)
        if all(d.split("@")[0] != e.split("@")[0] for e in elegidos):
            elegidos.append(d)
    return [principal] + [diseno(d) for d in elegidos]

def titular(seg, carpeta, sin_oir):
    """Frase completa y corta para cada plano (con `claude -p`, una vez por video). None si no hay una válida."""
    f = pathlib.Path(carpeta) / "05-montaje" / "titulares.json"
    with _candado_t:
        hechos = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        clave = str(seg["segment_id"])
        if clave not in hechos:
            segs = json.loads((f.parent / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
            pide = {str(x["segment_id"]): x.get("covers_text", "") for x in segs if x.get("plano_tipo") == "frase" and str(x["segment_id"]) not in hechos}
            try:
                import escritor_guion
                r = escritor_guion.claude(
                    "Para cada fragmento de narración escribe un rótulo de 2 a 7 palabras (máximo 45 caracteres) que sea una idea COMPLETA y se entienda solo: "
                    "nunca cortada ni terminada en verbo sin complemento, artículo o preposición. Usa SOLO palabras que aparecen en ese fragmento, sin datos nuevos. "
                    "Responde solo un JSON {id: rótulo}.\n" + json.dumps(pide, ensure_ascii=False), "Respondes solo JSON válido, en español.", 600)
                nuevos = json.loads(r[r.index("{"):r.rindex("}") + 1])
            except Exception as e:
                print(f"  ⚠ titulares: {str(e)[:150]}")
                nuevos = {}
            for k, texto in pide.items():
                t = str(nuevos.get(k, "")).strip(" .,;:")
                hechos[k] = t if t and len(t) <= 45 and not sin_oir(t, texto) else ""
            f.write_text(json.dumps(hechos, ensure_ascii=False, indent=1), encoding="utf-8")
    return hechos.get(clave) or None

def piel_y_reparto(seg, carpeta):
    tl = pathlib.Path(carpeta) / "05-montaje" / "timeline.json"
    ids = [x.get("segment_id") for x in sorted(json.loads(tl.read_text())["visual_timeline"], key=lambda x: x["start_seconds"])
           if x.get("type") == "plano_animado" and x.get("plano_tipo") == "frase" and "ficha" not in x and not x.get("texto_grande")]
    n = ids.index(seg["segment_id"]) if seg["segment_id"] in ids else 0
    if seg.get("texto_grande"):      # no corre la cuenta de los demás; toma un diseño lejos de los que tiene al lado
        previos = [x for x in json.loads(tl.read_text())["visual_timeline"] if x["start_seconds"] < seg["start_seconds"]]
        # cada uno con otro color que el texto grande anterior
        n = sum(x.get("segment_id") in set(ids) for x in previos) + 11 + 4 * sum(bool(x.get("texto_grande")) for x in previos) + int(seg.get("vuelta", 0))
    v = secuencia(carpeta, max(len(ids), 1))       # un diseño distinto para cada plano de frase: no se repite fondo ni color
    t = v[n % len(v)]
    piel = dict(fondo=t["css"], tinta=t["tinta"] if t["panel"] else t["sobre"], acento=t["acento"], letra=t["letra"], adorno=t["adorno"],
                panel=t["papel"] if t["panel"] else None, marco=t["marco"])
    semilla = zlib.crc32(str(carpeta).encode())
    def reparto(clave, total):  # baraja por video: no repite hasta agotar, y nunca dos iguales seguidos
        return random.Random(f"{semilla}{clave}").sample(range(total), total)[n % total]
    par = {k: reparto(k, v) for k, v in {"entrada": 12, "disposicion": 5, "texto": 6, "camara": 8, "mov": 6, "remate": 4}.items()}
    return piel, dict(par, semilla=semilla % 10**6 + n)

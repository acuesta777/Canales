"""Planos V04 Recorrido, V05 Muñeco y V06 Comparación (plantilla atlas_templates/nuevos_v.tsx).
Solo muestran lo que dice la frase: sin lugares o sin dos cifras comparables, no salen."""
import json, math, pathlib, re, unicodedata, zlib
from functools import lru_cache

PLANTILLA = pathlib.Path(__file__).resolve().parent / "atlas_templates" / "nuevos_v.tsx"
ESTILOS = [("Recorrido en Mapa", "V04", "datos"), ("Muñeco Animado", "V05", "frase"), ("Comparación", "V06", "datos")]
MUNECO = r"camin|lleg[óo]|se fue|sali[óo]|compr[óa]|gast|cobr|gan[óa]|firm|trabaj|carg|dinero|fortuna|millon"
_CIFRA = (r"(?<![\d.,])\$?\s?(\d+(?:[.,]\d+)*)\s*(mil millones|millones|d[óo]lares|pesos|euros|jonrones|hits|"
          r"carreras impulsadas|goles|partidos|juegos|a[ñn]os|meses|discos|canciones|novelas|pel[íi]culas|premios|hijos|kilos|conciertos|por ciento)\b")


def _valor(t):
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        return float(re.sub(r"[.,]", "", t))
    return float(t.replace(",", "."))


def comparacion(texto):
    """Dos cifras distintas con la misma unidad, o None."""
    if (not re.search(r"frente a|contra|pas[óo] de|de .{1,30} a |antes|despu[ée]s|mientras|comparad|aunque|en vez de|en cambio|otros dicen|versus", texto, re.I)
            or re.search(r"\bm[áa]s \d|sumad|en total|\bson \$?\d", texto, re.I)):
        return None                       # sin comparación dicha, o es una suma: no salen barras
    vistas = {}
    for m in re.finditer(_CIFRA, texto, re.I):
        unidad = m.group(2).lower().replace("ó", "o")
        resto = re.split(r"[.,;:!?]| y | contra | frente | pero ", texto[m.end():], maxsplit=1)[0].split()[:3]
        while resto and resto[-1].lower() in ("de", "del", "la", "el", "los", "las", "en", "por", "a", "un", "una"):
            resto.pop()
        par = (m.group(1), _valor(m.group(1)), " ".join(resto))
        antes = vistas.get(unidad)
        if antes and antes[1] != par[1]:
            u = "DÓLARES" if unidad == "dolares" else unidad.upper()
            return dict(unidad=u, a=antes[0], va=antes[1], na=antes[2], b=par[0], vb=par[1], nb=par[2])
        vistas.setdefault(unidad, par)
    return None


DATOS = PLANTILLA.parent / "datos"   # Natural Earth, dominio público
ALIAS = {"nueva york": "new york", "la habana": "havana", "ciudad de mexico": "mexico city", "londres": "london",
         "paris": "paris", "roma": "rome", "moscu": "moscow", "filadelfia": "philadelphia", "nueva orleans": "new orleans"}
EN_ESPANOL = {"Bogota": "Bogotá", "Mexico City": "Ciudad de México", "Havana": "La Habana", "New York": "Nueva York", "London": "Londres", "Rome": "Roma", "Philadelphia": "Filadelfia",
              "New Orleans": "Nueva Orleans", "Port-au-Prince": "Puerto Príncipe", "Cap-Haïtien": "Cabo Haitiano", "Cap-Haitien": "Cabo Haitiano", "Seville": "Sevilla", "Panama City": "Ciudad de Panamá", "Guatemala": "Ciudad de Guatemala"}
# estados de EE. UU. que también son nombre de una ciudad pequeña en otro país: mejor sin mapa que mal puesto
ESTADOS = {"florida", "texas", "california", "michigan", "georgia", "virginia", "washington", "carolina", "arizona", "nevada", "ohio"}


def _llano(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower().strip(" .,")) if not unicodedata.combining(c))


@lru_cache(maxsize=None)
def _paises():
    return json.loads((DATOS / "ne_50m_admin_0_countries.geojson").read_text())["features"]


@lru_cache(maxsize=None)
def _lugares():
    """nombre -> (lon, lat, código de país). Ante nombres repetidos gana la ciudad más poblada; el país gana a la ciudad."""
    out, pob = {}, {}
    for f in json.loads((DATOS / "ne_10m_populated_places_simple.geojson").read_text())["features"]:
        p = f["properties"]
        for n in {_llano(p["name"]), _llano(p.get("nameascii") or p["name"])}:
            if p.get("pop_max", 0) > max(pob.get(n, 0), 5000):
                pob[n] = p["pop_max"]
                out[n] = (p["longitude"], p["latitude"], p["adm0_a3"])
    for f in _paises():
        p = f["properties"]
        for n in (p.get("NAME_ES"), p.get("NAME")):
            if n:
                out[_llano(n)] = (p["LABEL_X"], p["LABEL_Y"], p["ADM0_A3"])
    return out


def resolver(nombre):
    n = _llano(nombre or "")
    return None if n in ESTADOS else _lugares().get(ALIAS.get(n, n))


@lru_cache(maxsize=None)
def _ciudades():
    return json.loads((DATOS / "ne_10m_populated_places_simple.geojson").read_text())["features"]


def _ciudad_en(nombre, adm0):
    """(lon, lat) de la ciudad más poblada con ese nombre dentro del país adm0 (evita otra Pereira en otro país)."""
    n, mejor = ALIAS.get(_llano(nombre), _llano(nombre)), None
    if n == "mexico city":
        n = "ciudad de mexico"
    for f in json.loads((DATOS / "ne_10m_populated_places_simple.geojson").read_text())["features"]:
        p = f["properties"]
        if adm0 == p["adm0_a3"] and n in {_llano(p["name"]), _llano(p.get("nameascii") or p["name"]), _llano(p.get("name") or "").replace("ciudad de ", "")} | {"mexico city" if p["name"] == "Mexico City" else ""}:
            if not mejor or p.get("pop_max", 0) > mejor[2]:
                mejor = (p["longitude"], p["latitude"], p.get("pop_max", 0))
    return mejor[:2] if mejor else None


def lugar_de(detalle):
    """«Pereira, Colombia» → dict(ciudad, pais, lon, lat, adm0) si es un lugar real; si no, None."""
    partes = [x.strip() for x in re.split(r"[,;]| - ", detalle or "") if x.strip()]
    if not partes or len(partes) > 3 or any(len(x.split()) > 4 for x in partes):
        return None
    pais = next((x for x in partes[1:] if resolver(x) and len(resolver(x)) == 3 and _llano(x) in _lugares()), None)
    pa = resolver(pais) if pais else None
    ciudad = partes[0]
    if pa:
        xy = _ciudad_en(ciudad, pa[2])
        if xy:
            return dict(ciudad=ciudad, pais=pais, lon=xy[0], lat=xy[1], adm0=pa[2])
    r = resolver(ciudad)
    es_pais = any(_llano(ciudad) in {_llano(p["properties"].get("NAME_ES") or ""), _llano(p["properties"].get("NAME") or "")} for p in _paises())
    grande = r and any(_llano(ciudad) in {_llano(p["properties"]["name"]), _llano(p["properties"].get("nameascii") or "")} and p["properties"].get("pop_max", 0) >= 500000
                       for p in _ciudades())
    if r and (es_pais or grande) and ciudad.lower() not in ESTADOS:   # sin país dicho, solo si el texto ES un país o una ciudad grande
        return dict(ciudad=ciudad, pais="", lon=r[0], lat=r[1], adm0=r[2])
    return None


def _rotular(paises, tam, cajas, ancho):
    """Nombres de países que se pisan (o caen sobre `cajas`): se queda el país más grande."""
    for i in sorted(tam, key=lambda i: (not paises[i]["marcado"], -tam[i])):
        q = paises[i]
        an = len(q["n"]) * (15 if q["marcado"] else 11)
        c = (q["x"] - an, q["y"] - 34, q["x"] + an, q["y"] + 12)
        if any(c[0] < b[2] and c[2] > b[0] and c[1] < b[3] and c[3] > b[1] for b in cajas) or c[0] < 10 or c[2] > ancho - 10:
            for campo in ("n", "x", "y"):
                q.pop(campo)
        else:
            cajas.append(c)


def mapa_lugar(lugar, ancho=1920, alto=1080):
    """Mapa del país (vista abierta) y el punto de la ciudad ya proyectados en Mercator; z = cuánto se acerca la cámara."""
    my = lambda lat: math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-80, min(80, lat))) / 2)))
    xs = ys = None
    for f in _paises():
        if f["properties"]["ADM0_A3"] != lugar["adm0"]:
            continue
        g = f["geometry"]
        mejor = None
        for poli in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            px = [c[0] for c in poli[0]]
            py = [my(c[1]) for c in poli[0]]
            caja = (min(px), max(px), min(py), max(py))
            dentro = caja[0] <= lugar["lon"] <= caja[1] and caja[2] <= my(lugar["lat"]) <= caja[3]
            area = (caja[1] - caja[0]) * (caja[3] - caja[2])
            if not mejor or (dentro, area) > (mejor[0], mejor[1]):
                mejor = (dentro, area, caja)
        if mejor:
            xs, ys = mejor[2][:2], mejor[2][2:]
    if not xs:
        xs, ys = (lugar["lon"] - 6, lugar["lon"] + 6), (my(lugar["lat"]) - 6, my(lugar["lat"]) + 6)
    k = max(18, min(140, ancho * 0.6 / max(xs[1] - xs[0], 2), alto * 0.62 / max(ys[1] - ys[0], 2)))
    cx, cy = sum(xs) / 2, sum(ys) / 2
    proy = lambda lon, lat: (round((lon - cx) * k + ancho / 2, 1), round((cy - my(lat)) * k + alto / 2, 1))
    paises, tam = [], {}
    for f in _paises():
        g = f["geometry"]
        d = []
        for poli in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            pts = [proy(*c[:2]) for c in poli[0]]
            px, py = [p[0] for p in pts], [p[1] for p in pts]
            if max(px) < -100 or min(px) > ancho + 100 or max(py) < -100 or min(py) > alto + 100 or max(max(px) - min(px), max(py) - min(py)) < 3:
                continue
            d.append("M" + "L".join("%s %s" % p for p in pts) + "Z")
        if d:
            pr = f["properties"]
            x, y = proy(pr["LABEL_X"], pr["LABEL_Y"])
            fila = dict(d="".join(d), marcado=pr["ADM0_A3"] == lugar["adm0"])
            if 60 < x < ancho - 60 and 160 < y < alto - 60 and (pr.get("NAME_ES") or pr["NAME"]) != lugar["ciudad"]:
                fila.update(n=pr.get("NAME_ES") or pr["NAME"], x=x, y=y)      # el nombre del país, como en un mapa de verdad
                tam[len(paises)] = pr.get("POP_EST") or 0
            paises.append(fila)
    _rotular(paises, tam, [(0, 0, 760, 190), (0, 720, 560, 1080)], ancho)      # donde van el buscador y la fecha
    z = round(max(2.6, min(4.6, 210 / k)), 2)
    punto = proy(lugar["lon"], lugar["lat"])
    vecinas = []        # ciudades grandes que se ven al acercarse: dan idea de dónde está
    for f in json.loads((DATOS / "ne_10m_populated_places_simple.geojson").read_text())["features"]:
        p = f["properties"]
        if p.get("pop_max", 0) < 200000 or _llano(p["name"]) == _llano(lugar["ciudad"]):
            continue
        x, y = proy(p["longitude"], p["latitude"])
        if abs(x - punto[0]) < 960 / z * 0.95 and abs(y - punto[1]) < 540 / z * 0.9 and math.hypot(x - punto[0], y - punto[1]) > 70 / z:
            vecinas.append(dict(x=x, y=y, n=EN_ESPANOL.get(p["name"], p["name"]), pop=p["pop_max"]))
    an = len(lugar["ciudad"]) * 17
    cajas, libres = [(-an - 10, -170, an + 10, 90), (-960, -540, -200, -350), (-960, 180, -400, 540)], []      # el pin con su nombre, el buscador y la fecha
    for v in sorted(vecinas, key=lambda v: -v["pop"]):      # nombres que se pisan: se queda la ciudad más grande
        x, y = (v["x"] - punto[0]) * z, (v["y"] - punto[1]) * z
        c = (x - 12, y - 24, x + 22 + len(v["n"]) * 15, y + 18)
        if c[2] < 940 and not any(c[0] < b[2] and c[2] > b[0] and c[1] < b[3] and c[3] > b[1] for b in cajas):
            cajas.append(c)
            libres.append(v)
    vecinas = libres[:7]
    return dict(paises=paises, punto=list(punto), z=z, vecinas=vecinas, ciudad=lugar["ciudad"], pais=lugar["pais"])


def mapa(origen, destino, ancho=1920, alto=1080):
    """Puntos y países ya proyectados (Mercator), encuadrando los dos lugares."""
    a, b = resolver(origen), resolver(destino)
    my = lambda lat: math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-80, min(80, lat))) / 2)))
    xs, ys = [a[0], b[0]], [my(a[1]), my(b[1])]
    k = min(ancho * 0.6 / max(abs(xs[0] - xs[1]), 14), alto * 0.5 / max(abs(ys[0] - ys[1]), 8))
    cx, cy = sum(xs) / 2, sum(ys) / 2
    proy = lambda lon, lat: (round((lon - cx) * k + ancho / 2, 1), round((cy - my(lat)) * k + alto / 2 + 60, 1))
    paises, tam, puntos = [], {}, [list(proy(*a[:2])), list(proy(*b[:2]))]
    for f in _paises():
        g = f["geometry"]
        polis = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        d = []
        for poli in polis:
            pts = [proy(*c[:2]) for c in poli[0]]
            px, py = [p[0] for p in pts], [p[1] for p in pts]
            if max(px) < -100 or min(px) > ancho + 100 or max(py) < -100 or min(py) > alto + 100 or max(max(px) - min(px), max(py) - min(py)) < 3:
                continue
            d.append("M" + "L".join("%s %s" % p for p in pts) + "Z")
        if d:
            pr = f["properties"]
            x, y = proy(pr["LABEL_X"], pr["LABEL_Y"])
            fila = dict(d="".join(d), marcado=pr["ADM0_A3"] in (a[2], b[2]))
            if 60 < x < ancho - 60 and 60 < y < alto - 40:
                fila.update(n=pr.get("NAME_ES") or pr["NAME"], x=x, y=y)
                tam[len(paises)] = pr.get("POP_EST") or 0
            paises.append(fila)
    _rotular(paises, tam, [(0, 0, 1150, 190)] + [(p[0] - 200, p[1] - 170, p[0] + 200, p[1] + 100) for p in puntos], ancho)
    return dict(puntos=puntos, paises=paises)


def codigo(seg, duration_f, titulo, video=""):
    aid, texto = seg["atlas_id"], seg.get("covers_text", "")
    base, extra = PLANTILLA.read_text(), ""
    if aid == "V04":
        comp, props = "Recorrido", dict(zip(("origen", "destino"), seg["lugares"]), modo=(zlib.crc32(video.encode()) + 1) % 3)
        extra = "\nconst MAPA = " + json.dumps(mapa(*seg["lugares"])) + ";"     # aparte: numeros.py lee solo PROPS
    elif aid == "V06":
        comp, props = "Compara", comparacion(texto)
    else:
        comp, props = "Muneco", dict(titulo=titulo, ropa=zlib.crc32(video.encode()), bulto=bool(re.search(r"dinero|fortuna|millon|d[óo]lar|cobr|gan", texto, re.I)))
    if comp == "Muneco":          # el personaje (kit de la skill sen6-infografia) va con su propio archivo
        base = (PLANTILLA.parent / "nuevos_kit.tsx").read_text() + (PLANTILLA.parent / "nuevos_muneco.tsx").read_text()
    return (base + extra + "\nconst PROPS = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            f"export const MetroComp: React.FC = () => <{comp} {{...PROPS}} />;\n")

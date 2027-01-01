#!/usr/bin/env python3
"""QUÉ PLANO LE TOCA A CADA PEDAZO del corte por temas (reglas dictadas por el usuario, 2027-01-01: TIMELINE_NUEVO.md). EN PRUEBA: la app no lo usa.

  1. IA: de cada pedazo, TODO lo que se podría mostrar, con las palabras de la voz que lo prueban.
  2. CÓDIGO: descarta lo que la voz no dice y elige por el orden del usuario. Sin límites por video; un plano animado no se repite dentro de un subtema.
  3. IA (otra lectura): ¿el plano elegido cuadra con lo que dice la voz? Lo que no cuadra se quita y el código elige el siguiente.

  python3 timeline_planos.py <corte.json> <salida.json>
"""
import json, re, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import identidad, planos_nuevos
from no_noticia import no_es_noticia
from timeline_temas import _ia, _lineas, _previo

# el orden del usuario: gana el primero que aplique
ORDEN = ["persona", "cosa", "recorrido", "lugar", "sube_baja", "comparacion", "cifra", "noticia",
         "enumera", "cita", "explica", "presenta", "etapa", "cantidad", "recuerdos", "cima"]
AMBIENTE = ["golpe", "pregunta", "misterio", "reflexion"]      # lo último: solo en lo que quedaba en clip, y nunca pegado a otro plano animado
PLANO = {"persona": "La persona", "cosa": "La cosa o el sitio", "recorrido": "Recorrido en Mapa", "lugar": "Mapa con zoom", "sube_baja": "Gráfico Editorial",
         "comparacion": "Comparación", "cifra": "Año Gigante", "noticia": "Diario Antiguo", "presenta": "Ficha de personaje", "etapa": "Ficha de capítulo",
         "enumera": "Cuaderno con Birome", "cita": "Tipografía Cinética", "explica": "Clase en Pizarrón", "cantidad": "Ficha de collage", "recuerdos": "Collage de Archivo", "cima": "Mapa Topográfico", "clip": "Clip de YouTube",
         "golpe": "Golpe fuerte", "pregunta": "Pregunta", "misterio": "Misterio", "reflexion": "Reflexión"}
# los estilos de cada tipo: el primero es el que mandó el usuario; los demás son para variar y salen al menos una vez si hay dónde
ESTILOS = {"cita": ["Tipografía Cinética", "Campo de Flujo"], "cifra": ["Año Gigante", "Terminal de Fósforo", "Carta Estelar", "Etiqueta de Color"],
           "enumera": ["Cuaderno con Birome", "Afiche Bauhaus"], "explica": ["Clase en Pizarrón", "Ciencia Vectorial"],
           "golpe": ["Página de Manga", "Arcade Vectorial", "Cartel de Neón"], "misterio": ["Cine Negro", "Cámara Térmica", "Teatro de Sombras"],
           "pregunta": ["Brillo Tech", "Synthwave"], "reflexion": ["Acuarela", "Origami", "Arte de Hilos"]}
DINERO = r"d[óo]lar|peso|euro|bol[íi]var|mill[óo]n|\$"
REAL = {"persona", "cosa"}          # clip o foto: pueden seguir en el mismo subtema con otra imagen

GUIA = """persona: la frase habla de una persona que NO es el protagonista (la nombra, dice su parentesco, o «él», «ella», «el joven» y se sabe quién es). dato = su nombre completo del reparto. Si solo habla del protagonista, NO la pongas.
cosa: algo concreto que se puede fotografiar y que es de lo que trata la frase (una mansión, un carro, un hospital, un micrófono, un laboratorio). dato = la cosa. No ideas, ni palabras, ni frases, ni «la historia».
lugar: ciudad, país o región donde ocurre algo. dato = «Ciudad, País» o «País». El nombre de un medio («El Tiempo de Colombia», «El Universal de México») NO es un lugar.
recorrido: alguien viaja, se muda o va de un lugar a otro (los dos lugares, en esta frase o en su subtema). dato = «Origen > Destino».
sube_baja: algo que crece o cae y se puede dibujar con una línea (un contrato de 100 a un millón, ventas, fortuna, deudas, fama). dato = «de … a …» con lo que diga la voz.
comparacion: dos cifras de dos cosas o personas distintas que se enfrentan. dato = las dos cifras.
cifra: un año (1995) o un monto de dinero. dato = esa cifra. Una duración, una edad o una cuenta («28 años», «4 palabras») NO lo es.
noticia: dice que algo se publicó, se anunció o salió en un medio, o cuenta un hecho que sería noticia (una muerte, una demanda, una boda, una declaración pública). Una respuesta («no hablo de eso») o la versión de alguien («según su propia versión») NO es noticia. dato = titular corto SOLO con lo que dice la voz y el nombre de la persona.
presenta: presenta al protagonista (nombre y oficio, o su edad). dato = nombre y oficio.
etapa: la historia salta a otra etapa o a otro momento («años después», «hay que volver a…»). dato = el salto.
enumera: cuenta o enumera dos o más cosas que se pueden escribir en una lista. dato = las cosas, separadas por « · ».
cita: la voz repite una frase textual que alguien dijo o escribió («no aguantó un ADN»), no el resumen de lo que dijo. dato = la frase, tal cual suena.
explica: la voz EXPLICA algo, como un profesor: qué es, qué significa, cómo funciona o por qué pasa («reconocer a un hijo es darle el apellido»). dato = la explicación en 3 a 10 palabras.
cantidad: una cantidad con lo que cuenta («28 años de silencio», «4 palabras»). No las cuentas del narrador («4 cosas», «dos frases», «3 letras»). dato = la cantidad con lo que cuenta.
recuerdos: infancia, nacimiento, comienzos o recuerdos. dato = cuál.
cima: alguien llega a lo más alto o a ser el mejor. dato = qué logró."""


def _opciones(d, lote):
    ts = d["pedazos"]
    rep = "; ".join(f"{p['nombre']} ({p['relacion']})" for p in d["reparto"])
    r = _ia(f"Video documental sobre {d['quien']} (el protagonista). Personas: {rep}.\nAbajo van pedazos seguidos de lo que dice la voz. De CADA pedazo, di todo lo que se podría mostrar en pantalla "
            f"mientras suena, usando solo estos tipos:\n{GUIA}\n\nReglas: palabras = el trozo EXACTO del pedazo que lo prueba, copiado tal cual. Si dudas, no lo pongas. "
            "Preguntas, frases del narrador y promesas de lo que viene suelen quedar sin nada: opciones vacía.\n"
            'JSON, un objeto por pedazo: [{"n": 1, "opciones": [{"tipo": "", "dato": "", "palabras": ""}]}]\n\n'
            + _previo(ts, lote) + "\nPEDAZOS:\n" + "\n".join(f"{k}. [subtema: {t['subtema']}] «{t['texto']}» ({t['detalle']})" for k, t in enumerate(lote, 1)))
    return {lote[int(x["n"]) - 1]["n"]: x.get("opciones") or [] for x in r if str(x.get("n", "")).isdigit() and 1 <= int(x["n"]) <= len(lote)}


def _lugar(nombre):
    return planos_nuevos.lugar_de(nombre)


def valida(t, o, d):
    """La opción se sostiene con lo que dice la voz. Devuelve la opción limpia o None."""
    tipo, dato, voz = o.get("tipo"), str(o.get("dato") or "").strip(), identidad.llano(t["texto"])
    if tipo not in ORDEN or not dato or identidad.llano(str(o.get("palabras") or "")).strip() not in voz or not str(o.get("palabras") or "").strip():
        return None
    if tipo == "persona":
        prota = d["reparto"][0]["nombre"]
        n = next((p["nombre"] for p in d["reparto"] if identidad.llano(p["nombre"]).strip() in identidad.llano(dato)), None)
        if not n or n == prota:
            return None
    elif tipo == "noticia":
        if no_es_noticia(t["texto"]):
            return None
    elif tipo == "cifra":
        m = re.search(r"\b(1[89]\d\d|20\d\d)\b", dato) or re.search(r"\d", dato) and re.search(r"d[óo]lar|peso|euro|bol[íi]var|mill|\$", t["texto"], re.I)
        if not m or not set(re.findall(r"\d+", dato)) <= set(re.findall(r"\d+", t["texto"])):
            return None
    elif tipo == "lugar":
        if not _lugar(dato):
            return None
    elif tipo == "recorrido":
        p = [x.strip() for x in dato.split(">")]
        mueve = r"viaj|mud[óoaáe]|se fue|se march|lleg[óoa]|emigr|regres|volvi[óo] a|cruz[óoa]|vol[óo] a|gira|exili|huy[óo]|parti[óo]|traslad|radic|sali[óo] de"
        if not re.search(mueve, f"{t['texto']} {t['detalle']} {t['subtema']}", re.I):      # dos países nombrados no son un viaje
            return None
        if len(p) < 2 or not all(_lugar(x) for x in p) or len(set(p)) < 2:
            return None
    elif tipo == "cita":
        if identidad.llano(dato).strip() not in voz:
            return None
    elif tipo == "cantidad" and re.match(r"\W*(\d+|dos|tres|cuatro|cinco) (letras|cosas|frases|personas|voces|respuestas|verbos|revelaciones)\b", dato, re.I):
        return None        # cuentas del narrador
    elif tipo == "comparacion" and len(re.findall(r"\d+", re.sub(r"\b(1[89]|20)\d\d\b", "", dato))) < 2:      # dos años no se comparan en barras
        return None
    return dict(tipo=tipo, dato=dato, palabras=o["palabras"])


def elegir(ts, fuera=()):
    """Por cada pedazo, la primera opción según el orden; un plano animado no se repite en el subtema: si ya salió, va la siguiente."""
    sub, usados = None, set()
    for t in ts:
        if t["subtema"] != sub:
            sub, usados = t["subtema"], set()
        t["plano"], t["dato"], t["por"], t["perdio"] = "clip", "", "", []
        vista = lambda o: o["tipo"] in REAL and (o["tipo"], o["dato"]) in usados      # ya se mostró en este subtema: primero otra cosa; si no hay, ella otra vez con otra imagen
        for o in sorted(t["opciones"], key=lambda o: (vista(o), ORDEN.index(o["tipo"]))):
            if (t["n"], o["tipo"]) in fuera or o["tipo"] in usados:
                continue
            if t["plano"] == "clip":
                t["plano"], t["dato"], t["por"] = o["tipo"], o["dato"], o["palabras"]
                usados.add((o["tipo"], o["dato"]) if o["tipo"] in REAL else o["tipo"])
            else:
                t["perdio"].append(o["tipo"])
    return ts


def revisar(d, lote):
    con = [t for t in lote if t["plano"] != "clip"]      # se numeran desde 1 en cada lote: la IA renumera sola si no empiezan en 1
    r = _ia(f"Eres el revisor de un video sobre {d['quien']}. A cada pedazo de la voz le asignaron lo que se ve en pantalla. Di SOLO los que no cuadran: lo que se ve no es de lo que habla la voz, "
            "dice algo que la voz no dice, adelanta algo que aún no se ha contado, o el plano saldría vacío o absurdo. Que haya otra opción mejor no es un error.\n"
            'JSON: [{"n": 1, "motivo": "en pocas palabras"}] o [] si todos cuadran.\n\n' + _previo(d["pedazos"], lote) + "\nPEDAZOS:\n"
            + "\n".join(f"{k}. «{t['texto']}» → {PLANO[t['plano']]}: {t['dato']}   (la voz habla de: {t['detalle']})" for k, t in enumerate(con, 1)))
    return {con[int(x["n"]) - 1]["n"]: str(x.get("motivo") or "") for x in r if str(x.get("n", "")).isdigit() and 1 <= int(x["n"]) <= len(con)}


def _ambiente(d, lote):
    r = _ia(f"Guion narrado sobre {d['quien']}. Estos pedazos no tienen nada concreto que mostrar. Di cuáles piden un plano animado con una frase en pantalla y de qué tipo:\n"
            "golpe: momento dramático fuerte (muerte, traición, escándalo, un corte definitivo).\npregunta: pregunta abierta al espectador.\n"
            "misterio: algo oculto, una duda, algo que falta o que nadie dijo.\nreflexion: un pensamiento o una emoción sobre la vida, la familia o el silencio.\n"
            "frase = de 3 a 9 palabras SEGUIDAS del pedazo, copiadas tal cual, que se entiendan solas. fuerza = 1 a 3. No incluyas los de relleno, los avisos de lo que viene ni la invitación a suscribirse.\n"
            'JSON: [{"n": 1, "tipo": "", "frase": "", "fuerza": 1}]\n\n' + "\n".join(f"{k}. «{t['texto']}»" for k, t in enumerate(lote, 1)))
    out = {}
    for x in r:
        if str(x.get("n", "")).isdigit() and 1 <= int(x["n"]) <= len(lote) and x.get("tipo") in AMBIENTE:
            t = lote[int(x["n"]) - 1]
            f = identidad.llano(str(x.get("frase") or "")).strip()
            if f and f in identidad.llano(t["texto"]):
                out[t["n"]] = (x["tipo"], str(x["frase"]).strip(" .,;:"), int(x.get("fuerza") or 1))
    return out


def ambiente(d):
    """Misterio, golpe, pregunta y reflexión en los pedazos que quedaron en clip, los más fuertes primero; siempre con una imagen o un clip a cada lado."""
    ts = d["pedazos"]
    pon = _en_lotes(lambda l: _ambiente(d, l), [t for t in ts if t["plano"] == "clip"])
    animado = lambda i: 0 <= i < len(ts) and ts[i]["plano"] not in ("clip", *REAL)
    pos, cuenta = {t["n"]: i for i, t in enumerate(ts)}, Counter()
    faltan = dict(pon)
    while faltan:      # primero los tipos que menos han salido, para que todos tengan sitio
        n = min(faltan, key=lambda n: (min(cuenta[faltan[n][0]], 3), -faltan[n][2], n))
        tipo, frase, _f = faltan.pop(n)
        i = pos[n]
        if not animado(i - 1) and not animado(i + 1):
            ts[i].update(plano=tipo, dato=frase, por=frase)
            cuenta[tipo] += 1


def estilos(ts):
    """El diseño de cada plano animado. En los tipos del usuario el suyo va primero y se intercala con los otros; en los de ambiente se turnan."""
    n, usados = Counter(), Counter()
    for t in ts:
        p = t["plano"]
        lista = [e for e in ESTILOS.get(p, []) if e != "Etiqueta de Color" or re.search(DINERO, t["texto"], re.I)]      # la etiqueta es para precios
        if p == "cita" and not re.fullmatch(r"\W*\w{1,12}\W*", t["dato"]):      # Campo de Flujo muestra una sola palabra de hasta 12 letras
            lista = ["Tipografía Cinética"]
        if not lista:
            t["estilo"] = PLANO[p]
            continue
        otros = [e for e in lista[1:] if not usados[e]]
        t["estilo"] = (min(lista, key=lambda e: (usados[e], lista.index(e))) if p in AMBIENTE or p == "cita" else otros[0] if n[p] % 2 and otros else lista[0])
        n[p] += 1
        usados[t["estilo"]] += 1
    return ts


# usuario (2027-01-01): si no salieron en todo el video, una vez cada uno después del minuto 10
MINIMO = {"Origami": "reflexion", "Tinta Sumi-e": "reflexion", "Cámara Térmica": "misterio", "Cartel de Neón": "golpe", "Synthwave": "pregunta", "Arcade Vectorial": "golpe"}


def minimo(d, desde=600):
    """Los de MINIMO que no salieron, en huecos libres después del minuto 10 y nunca pegados a otro plano animado. Devuelve los que no cupieron."""
    ts, prota, faltan = d["pedazos"], d["reparto"][0]["nombre"], []
    animado = lambda i: 0 <= i < len(ts) and ts[i]["plano"] not in ("clip", *REAL)
    for estilo, tipo in MINIMO.items():
        if any(t.get("estilo") == estilo for t in ts):
            continue
        libres = []
        for i, t in enumerate(ts):
            if t["inicio"] < desde or t["plano"] != "clip" or animado(i - 1) or animado(i + 1):
                continue
            # Tinta Sumi-e lleva la foto y el nombre del protagonista: solo si se habla de él y nunca junto a una muerte
            if estilo == "Tinta Sumi-e" and (t.get("personas") != [prota] or re.search(r"muert|muri[óo]|falleci|infarto", f"{t['texto']} {t['detalle']}", re.I)):
                continue
            frases = [f.strip() for f in re.split(r"(?<=\?)|[.,:;]", t["texto"]) if 4 <= len(f.split()) <= 9]
            if tipo == "pregunta":
                frases = [f for f in frases if f.endswith("?")]
            if frases:
                lejos = min((abs(i - j) for j in range(len(ts)) if animado(j)), default=99)      # el más apartado de los otros animados
                libres.append((lejos, -i, max(frases, key=len)))
        if libres:
            _, i, frase = max(libres)
            ts[-i].update(plano=tipo, dato=frase, por=frase, estilo=estilo)
        else:
            faltan.append(estilo)
    return faltan


def _en_lotes(f, ts, n=24):
    out = {}
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(f, [ts[i:i + n] for i in range(0, len(ts), n)]):
            out.update(r)
    return out


def hacer(d, avisa=print):
    ts = d["pedazos"]
    crudo = _en_lotes(lambda l: _opciones(d, l), ts)
    faltan = [t for t in ts if t["n"] not in crudo]
    if faltan:
        crudo.update(_en_lotes(lambda l: _opciones(d, l), faltan))
    quitadas = 0
    for t in ts:
        todas = crudo.get(t["n"], [])
        t["opciones"] = [v for o in todas if (v := valida(t, o, d))]
        quitadas += len(todas) - len(t["opciones"])
    elegir(ts)
    avisa(f"opciones: {sum(len(t['opciones']) for t in ts)}; descartadas por no estar en la voz: {quitadas}; sin respuesta: {sum(t['n'] not in crudo for t in ts)}")
    malos = _en_lotes(lambda l: revisar(d, l) if any(t["plano"] != "clip" for t in l) else {}, ts)
    fuera = {(t["n"], t["plano"]) for t in ts if t["n"] in malos}
    antes = {t["n"]: (PLANO[t["plano"]], t["dato"]) for t in ts}
    elegir(ts, fuera)
    for t in ts:
        t["corregido"] = f"{antes[t['n']][0]} ({antes[t['n']][1]}): {malos[t['n']]}" if t["n"] in malos else ""
    avisa(f"revisor: {len(malos)} cambiados")
    ambiente(d)
    estilos(ts)
    if f := minimo(d):
        avisa(f"sin sitio después del minuto 10: {', '.join(f)}")
    avisa(str(dict(Counter(t["estilo"] for t in ts).most_common())))
    return d


if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    json.dump(hacer(d), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)

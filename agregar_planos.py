#!/usr/bin/env python3
"""Planos animados dentro del timeline de /pipeline, SIN tocar sus segmentos Flow.

generar_timeline_riqueza.py llama a agregar(); no hay que correr nada aparte.
Los planos solo ocupan huecos libres; lo que quede libre se llena con clips de YouTube.
"""
import json, sys, zlib
import re
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
POR_MINUTO = 4
MAX_DIARIO = 4
from no_noticia import no_es_noticia
NOTICIA = r"peri[óo]dico|prensa|noticia|titular|anunci|report|public[óo]|medios|declar|periodista|entrevista|\bdiarios?\b"
MINIMO, MAXIMO, CADA, AIRE = 5.0, 10.0, 60.0 / POR_MINUTO, 4.0
# estilos que ya tienen plantilla aprobada
CON_PLANTILLA = {"#07", "#09", "#11", "#12", "#19", "#36", "#37", "#40", "#42", "#31", "#32", "#33", "#05", "#27", "#28", "#01", "#03", "#13", "#08", "#10", "#14", "#15", "#16", "#17", "#18", "#20", "#29", "#30", "#34", "#35", "#21", "#22", "#23", "#26"}
AJUSTES = ("periodico", "plano", "cuaderno", "postits", "cinetica", "manga",
           "acuarela", "diorama", "topografico", "sumie",
           "vitral", "origami", "noir", "ukiyo", "deco", "neon", "ciencia", "brillo", "pizarron", "lowpoly", "lino", "bauhaus", "psico", "carta", "agujero", "termica", "synth", "terminal", "arcade")
NUEVOS = [("Vitral", "#17", "frase"), ("Origami", "#20", "frase"), ("Grabado Japonés", "#29", "frase"),
          ("Art Déco", "#30", "frase"), ("Cartel de Neón", "#34", "frase"),
          ("Clase en Pizarrón", "#13", "frase"), ("Ciencia Vectorial", "#01", "frase"), ("Brillo Tech", "#03", "frase"),
          ("Low Poly", "#05", "frase"), ("Linograbado", "#27", "frase"), ("Afiche Bauhaus", "#28", "frase"),
          ("Afiche Psicodélico", "#31", "frase"), ("Carta Estelar", "#32", "frase"), ("Agujero Negro", "#33", "frase"),
          ("Cámara Térmica", "#36", "frase"), ("Synthwave", "#37", "frase"), ("Terminal de Fósforo", "#40", "frase"),
          ("Arcade Vectorial", "#42", "frase")]
# montos de dinero: en el año gigante va solo el número
MONTO = (r"(?:\$\s*(?P<a>\d[\d.,]*)(?:\s*(?:y|a|-)\s*\$?\s*(?P<b>\d[\d.,]*))?|"
         r"(?<![\d.,])(?P<c>\d[\d.,]*)(?:\s*(?:y|a|o|-)\s*(?P<d>\d[\d.,]*))?\s*(?:mil\s+)?(?:millones|d[óo]lares|pesos|euros))")
# conteos de premios ("4 guantes de oro, 3 de plata"): van a cuaderno o pizarrón
PREMIOS = (r"\b(?:\d+|un|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)\s+"
           r"(?:guantes?|bates?|premios?|trofeos?|anillos?|medallas?|t[íi]tulos?|juegos de estrellas|de (?:oro|plata|bronce))\b")


# frases que piden un estilo concreto cuando no hay un dato que animar
TEMAS = [(r"198\d|a[ñn]os (80|ochenta)", ("Synthwave", "#37", "frase")),
         (r"archivo|documento|denuncia|demanda|registro|tribunal", ("Terminal de Fósforo", "#40", "frase")),
         (r"bajo la lupa|presi[óo]n|tensi[óo]n|calor|peligro", ("Cámara Térmica", "#36", "frase")),
         (r"juego|partido|puntos|marca|compet", ("Arcade Vectorial", "#42", "frase")),
         (r"ca[íi]da|oscur|abismo|se derrumb|perdi[óo] todo|hundi", ("Agujero Negro", "#33", "frase")),
         (r"destino|estrella|sue[ñn]o|camino|leyenda", ("Carta Estelar", "#32", "frase")),
         (r"fiesta|m[úu]sica|locura|a[ñn]os (60|70)|197\d|196\d", ("Afiche Psicodélico", "#31", "frase")),
         (r"trabaj|sacrificio|esfuerzo|obrero|humilde|barrio", ("Linograbado", "#27", "frase")),
         (r"temporadas|campa[ñn]as|d[ée]cada|\b\d+ a[ñn]os\b", ("Afiche Bauhaus", "#28", "frase")),
         (r"viaj|isla|\bmar\b|playa|vivi[óo] en|residencia", ("Low Poly", "#05", "frase")),
         (r"jugada|fildeo|defensa|torpedero|t[ée]cnica|entrena|manos", ("Clase en Pizarrón", "#13", "frase")),
         (r"redes|viral|internet|video|televisi[óo]n|pantalla", ("Brillo Tech", "#03", "frase")),
         (r"por qu[ée]|explica|pregunta|c[óo]mo es posible|la raz[óo]n", ("Ciencia Vectorial", "#01", "frase")),
         (r"mill[oó]n|d[óo]lar|salario|contrato|fortuna", ("Art Déco", "#30", "frase")),
         (r"debut|estadio|grandes ligas|fama|[íi]dolo", ("Cartel de Neón", "#34", "frase")),
         (NOTICIA, ("Diario Antiguo", "#26", "periodico")),
         (PREMIOS, ("Cuaderno con Birome", "#15", "lista")),
         (PREMIOS, ("Clase en Pizarrón", "#13", "pizarron")),
         (r"venezuela|caracas|origen|familia|paciencia|silencio", ("Grabado Japonés", "#29", "frase")),
         (r"acus|denunci|investig|esc[áa]ndalo|demanda|polic[íi]a|misterio|nadie sabe", ("Cine Negro", "#35", "noir")),
         (r"guante de oro|premio|trofeo|cooperstown|sal[óo]n de la fama|leyenda|gloria|r[ée]cord", ("Vitral", "#17", "frase")),
         (r"ni[ñn]o|infancia|creci[óo]|naci[óo]|a los \d+ a[ñn]os|su madre|su padre|sue[ñn]o", ("Origami", "#20", "frase")),
         # Atlas #12, #19, #11: se eligen cuando el texto habla de conexiones, de lo oculto o de un sistema que produce talento
         (r"\bred(?:es)? de\b|conexion|v[íi]nculo|contactos|alianza|entrelaz|tej[ií]|lazos|relaci[óo]n(?:es)? con|se conoc", ("Arte de Hilos", "#12", "frase")),
         (r"sombra|en secreto|nadie sab[ií]a|oculto|desconocid|rumor|desapareci|enigma|silencio|en silencio|de repente", ("Teatro de Sombras", "#19", "frase")),
         (r"creci[óo] de|se dispar|despeg|escal[óo]|ascens|subi[óo] de|de la nada|crecimiento|explot[óo]|sin parar", ("Gráfico Editorial", "#09", "frase")),
         (r"factor[ií]a|semillero|cantera|academia|industria de|generaci[óo]n(?:es)?|sistema|escuela de|f[áa]brica de", ("Campo de Flujo", "#11", "frase"))]


# estilos tomados de VidRush: solo salen cuando la frase les da el dato
ANIO = r"\b(19|20)\d\d\b"
CIFRA = (r"(?<![\d.,])(?!(?:19|20)\d\d\b)\d[\d.,]*\s+(?:millones(?:\s+de\s+d[óo]lares)?|"
         r"(?!(?:de|del|a|en|y|o|al|el|la)\b)[a-záéíóúñ]+(?:\s+de\s+[a-záéíóúñ]+)?)")
def gigante(texto):
    """Lo que muestra el año gigante: el monto o el año. "" si no hay."""
    m = re.search(MONTO, texto, re.I)
    if m:
        a, b = (m["a"], m["b"]) if m["a"] else (m["c"], m["d"])
        return f"{a.rstrip('.,')} - {b.rstrip('.,')}" if b else a.rstrip(".,")
    anio = re.search(ANIO, texto)
    return anio.group(0) if anio and not re.search(PREMIOS, texto, re.I) else ""


VIDRUSH = {"V01": (("Collage de Archivo", "V01", "frase"), r"ni[ñn]ez|infancia|creci[óo]|naci[óo]|[ée]poca|historia|recuerd|debut|a[ñn]os"),
           "V02": (("Año Gigante", "V02", "frase"), ANIO + "|" + MONTO),
           "V03": (("Etiqueta de Color", "V03", "frase"), CIFRA)}
CON_PLANTILLA |= set(VIDRUSH)
import planos_nuevos                      # V04 mapa, V05 muñeco, V06 comparación
CON_PLANTILLA |= {e[1] for e in planos_nuevos.ESTILOS}
NUEVOS = NUEVOS + [e for e in planos_nuevos.ESTILOS if e[2] == "frase"]

# deshabilitados (la plantilla se conserva; quitar de aquí para volver a usarlos)
NUEVOS_ATLAS = {"#07", "#09", "#11", "#12", "#19"}
DESCARTADOS = {"#17", "#29", "#30", "#33", "#31", "#05", "#21"}   # no le gustan al usuario: #17 Vitral, #29 Ukiyo-e (infantil)
CON_PLANTILLA -= DESCARTADOS
DISTANCIA = 12          # planos que deben pasar antes de repetir un estilo (~3 min)


apagados = set()     # animaciones que el usuario apagó para el arco de este video
preferidos = set()
en_ruta = set()     # ciudades que cuenta el recorrido largo (V07): no se repiten en otro mapa


def elegir(atlas, texto, usados, recientes, forzado=None, previos=(), video=""):
    """Puntúa cada estilo según lo que dice la frase y lo ya usado. Devuelve (estilo, id, tipo, relleno)."""
    estilos = {r[1]: r for r in atlas.RELLENOS + NUEVOS + [e for _, e in TEMAS] + [e for e, _ in VIDRUSH.values()] + planos_nuevos.ESTILOS}
    estilos = {k: v for k, v in estilos.items() if k not in apagados}     # apagados para este arco
    if re.search(r"suscr[íi]b|dale (un )?like|\bcampanita\b|comp[áa]rtelo", texto, re.I):
        if "#03" not in apagados and not usados["#03"]:
            return ("Brillo Tech", "#03", "frase", True)   # llamado a la acción: siempre muestra las acciones
    if "V02" not in apagados and not usados["V02"] and re.search(MONTO, texto, re.I) and not re.search(PREMIOS, texto, re.I) and not planos_nuevos.comparacion(texto):
        return ("Año Gigante", "V02", "frase", True)
    dato = atlas.detect_trigger(texto)
    if dato[1] in CON_PLANTILLA and dato[1] not in apagados:
        estilos[dato[1]] = dato[:3]
    if forzado and forzado not in apagados and forzado not in DESCARTADOS and forzado not in recientes[-DISTANCIA:] and not usados[forzado]:
        e = estilos.get(forzado) or next(((r[0], r[1], r[2]) for r in atlas.TRIGGER_TABLE if r[1] == forzado), None)
        if e:
            return (*e, not (dato[1] == forzado))

    def pide_nuevo(aid):
        return dato[1] == aid or any(e[1] == aid and re.search(patron, texto, re.I) for patron, e in TEMAS)

    def puntos(aid):
        p = 4.0 if dato[1] == aid else 0.0
        p += sum(3.0 for patron, e in TEMAS if e[1] == aid and re.search(patron, texto, re.I))
        if aid in VIDRUSH and re.search(VIDRUSH[aid][1], texto, re.I):
            p += 4.5
        if aid in ("#15", "#13") and re.search(PREMIOS, texto, re.I):
            p += 8.0
        if aid == "V02" and re.search(MONTO, texto, re.I):
            p += 4.0
        if aid == "V06" and planos_nuevos.comparacion(texto):
            p += 10.0
        if aid == "V04":
            p += 5.0
        if aid in preferidos:         # animaciones del estilo clonado que eligió el usuario
            p += 3.0
        if aid == "V05" and re.search(planos_nuevos.MUNECO, texto, re.I):
            p += 3.5
        if aid in NUEVOS_ATLAS and pide_nuevo(aid):
            p += 4.0          # estilos Atlas poco usados (#07 #09 #11 #12 #19): si el texto los pide, ganan a los genéricos
        if aid == "V02" and re.search(ANIO, texto) and re.search(r"naci[óo]|nacimiento|\bde (?:enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de", texto, re.I):
            p += 6.0
        if aid == "#26" and re.search(NOTICIA, texto, re.I) and not no_es_noticia(texto):
            p += 6.0
        # elenco por video: lo que salió en el anterior baja, y cada video desempata distinto
        p += -1.5 * (aid in previos) + zlib.crc32(f"{video}{aid}".encode()) % 100 / 100
        return p - 1.2 * usados[aid]

    def permitido(aid):
        # montos, años y premios piden su estilo aunque se haya usado hace poco
        pide = ((aid == "V02" and gigante(texto)) or (aid in ("#15", "#13") and re.search(PREMIOS, texto, re.I))
                or (aid == "#26" and re.search(NOTICIA, texto, re.I) and not no_es_noticia(texto)))
        if aid not in CON_PLANTILLA or aid in recientes[-((1 if aid == "V02" else 6) if pide else DISTANCIA):]:
            return False
        if aid in ("V04", "#07"):     # viajes sin repetir: un solo mapa de dos puntos por video, y nada de lo que ya cuenta el V07
            o, d = atlas.extract_lugares(texto)
            if usados["V04"] + usados["#07"] or {(o or "").lower(), (d or "").lower()} & en_ruta:
                return False
        if aid == "V04":        # origen y destino reales dichos en la frase
            o, d = atlas.extract_lugares(texto)
            a, b = planos_nuevos.resolver(o), planos_nuevos.resolver(d)
            return bool(a and b and a[:2] != b[:2])
        if aid == "V05":
            return usados[aid] < 3 and bool(re.search(planos_nuevos.MUNECO, texto, re.I))
        if aid == "V06":
            return bool(planos_nuevos.comparacion(texto))
        if aid == "V02" and not gigante(texto):
            return False
        if aid in NUEVOS_ATLAS and aid != "#07" and not pide_nuevo(aid):
            return False        # solo salen cuando el texto los pide
        if aid == "#07":        # el mapa necesita origen y destino reales dichos en la frase
            o, d = atlas.extract_lugares(texto)
            return bool(o and d and o != d)
        if aid == "V03" and (re.search(PREMIOS, texto, re.I) or re.search(MONTO, texto, re.I)):
            return False
        if aid == "V03" and not re.search(CIFRA, texto, re.I):
            return False        # sin año o sin cifra no hay qué mostrar
        if aid == "#26":        # el diario solo para noticias de verdad y con tope
            return bool(re.search(NOTICIA, texto, re.I)) and not no_es_noticia(texto) and usados[aid] < MAX_DIARIO
        return True

    # REGLA DURA: en un mismo video no se repite el estilo. Solo si no queda ninguno sin usar se permite repetir.
    libres = [a for a in estilos if permitido(a) and not usados[a]]
    aid = max(libres or [a for a in estilos if permitido(a)], key=puntos)
    return (*estilos[aid], not (dato[1] == aid))


def unidad(texto):
    """La palabra que va bajo el número cuando es dinero."""
    m = re.search(MONTO, texto, re.I)
    if not m:
        return ""
    # desde la cifra hasta donde termina de decirse: «300 mil dólares», «12 millones y medio de pesos», «25 millones de discos»
    t = m.group(0).lower()
    cola = re.match(r"\s*(mil millones|millones|mill[óo]n|mil)?(\s+y medio)?(?:\s+de)?\s*([a-záéíóúñ]+)?", texto[m.end():], re.I)
    if "millones" in t:
        escala, medio, que = ("MIL MILLONES" if re.search(r"mil\s+millones", t) else "MILLONES"), "", ""
        r = re.match(r"(\s+y medio)?(?:\s+de\s+([a-záéíóúñ]+))?", texto[m.end():], re.I)
        medio, que = r[1] or "", (r[2] or "").lower()
    elif m["a"]:
        escala, medio, que = (cola[1] or "").upper(), cola[2] or "", "dólares"
    else:
        escala, medio, que = ("MIL" if re.search(r"\bmil\b", t) else ""), "", re.search(r"d[óo]lares|pesos|euros", t)[0]
    if que.replace("ó", "o") == "dolares" or (not que and re.search(r"\$|d[óo]lar", texto, re.I)):
        moneda = "$"
    else:
        moneda = ("DE " if "MILLON" in escala and que else "") + que.upper()      # «millones de discos» no es dinero: se escribe lo que es
    return " ".join(x for x in (escala, medio.strip().upper(), moneda) if x)


def cifras_en_huecos(atlas, entradas, ocupados, hasta):
    """Huecos cortos (menos que un plano normal) donde se dice un año o un monto: [(inicio, fin)] para año gigante."""
    palabras, libres, t = atlas.palabras(entradas), [], 0.0
    for a, b in sorted(ocupados) + [(hasta, hasta)]:
        if a - t >= 3.0:
            libres.append((t, min(a, hasta)))
        t = max(t, b)
    nuevos = []
    for a, b in libres:
        abre, frases = True, []
        for ini, _, w in palabras:
            if abre and a - 0.3 <= ini <= b - 2.5:
                frases.append(ini)
            abre = w.rstrip('"”').endswith((".", "?", "!", "…"))
        for ini in frases:
            desde = a if ini - a < 3.0 else ini          # sin dejar un hueco corto delante
            fin = b if b - desde <= 7.0 else desde + 5.0
            if (not nuevos or desde >= nuevos[-1][1]) and gigante(atlas.get_covered_text(entradas, desde, fin)):
                nuevos.append((round(desde, 1), round(fin, 1)))
    return nuevos


def ventana_noticia(atlas, entradas, ini, fin):
    """(inicio, fin) del diario: entra cuando se menciona la noticia y sale al acabar la frase (máx. 10 s)."""
    linea = next((e for e in entradas if ini - 0.3 <= e["start"] < fin and re.search(NOTICIA, e["text"], re.I)), None)
    desde = ini if not linea or linea["start"] - ini < 3.0 else linea["start"]
    finales = [b for _, b, w in atlas.palabras(entradas)
               if desde + MINIMO <= b <= desde + MAXIMO and w.rstrip('"”').endswith((".", "?", "!", "…"))]
    hasta = finales[0] if finales else min(desde + MAXIMO, max(fin, desde + MINIMO))
    return round(desde, 1), round(hasta, 1)


def titular_automatico(texto):
    """Titular de máx. 32 caracteres con las mismas palabras que se oyen, desde la mención de la noticia."""
    frase = next((f for f in re.split(r"[.:;?!]+", texto) if re.search(NOTICIA, f, re.I)), texto)
    palabras = frase.split(",")[0].split() if len(frase.split(",")[0].split()) >= 3 else frase.split()
    sueltas = {"a", "un", "una", "el", "la", "los", "las", "de", "del", "en", "y", "que", "con", "por", "para", "su", "sus", "le", "lo", "no", "se", "al", "como", "cómo"}
    while palabras and palabras[0].lower() in sueltas:
        palabras.pop(0)
    while palabras and len(" ".join(palabras)) > 32:
        palabras.pop()
    while palabras and palabras[-1].lower().strip(",") in sueltas:
        palabras.pop()
    return " ".join(palabras).strip(" ,").upper()


def hacer_sitio(segmentos, ini, fin):
    """Recorta lo que pise [ini, fin]; lo que quede con menos de 3 s se quita."""
    quedan = []
    for s in segmentos:
        a, b = s["start_seconds"], s["end_seconds"]
        if b <= ini or a >= fin:
            quedan.append(s)
            continue
        for x, y in ((a, ini), (fin, b)):
            if y - x >= 3.0:
                quedan.append(dict(s, start_seconds=x, end_seconds=y, duration=round(y - x, 2)))
                break
    return quedan


def separar_planos(segs, cues=(), aire=4.0, minimo=3.0):
    """REGLA: dos planos animados nunca van pegados ni con un hueco tan corto que el relleno sea un clip cortado:
    entre ambos queda al menos `aire` s. El recorte cae SIEMPRE en el borde de una frase del audio (`cues`),
    para que el plano siga diciendo lo que se oye y el hueco sea una frase completa. Devuelve los segmentos tocados."""
    segs.sort(key=lambda s: s["start_seconds"])
    cambiados, quitar = [], []
    for a, b in zip(segs, segs[1:]):
        if a.get("type") != "plano_animado" or b.get("type") != "plano_animado" or id(a) in quitar:
            continue
        if b["start_seconds"] - a["end_seconds"] >= aire - 0.01:
            continue
        # A: el plano de atrás termina antes (en el fin de una frase); B: el de adelante empieza después
        fines = [y for x, y in cues if y <= b["start_seconds"] - aire + 0.01 and y - a["start_seconds"] >= minimo]
        inicios = [x for x, y in cues if x >= a["end_seconds"] + aire - 0.01 and b["end_seconds"] - x >= minimo]
        perdida_a = a["end_seconds"] - max(fines) if fines else None
        perdida_b = min(inicios) - b["start_seconds"] if inicios else None
        if perdida_a is None and perdida_b is None:  # ninguno aguanta el recorte: se quita el más corto
            quitar.append(id(a if a["duration"] <= b["duration"] else b)); continue
        if perdida_b is None or (perdida_a is not None and perdida_a <= perdida_b):
            a["end_seconds"] = round(max(fines), 2); t = a
        else:
            b["start_seconds"] = round(min(inicios), 2); t = b
        t["duration"] = round(t["end_seconds"] - t["start_seconds"], 2)
        cambiados.append(t)
    segs[:] = [s for s in segs if id(s) not in quitar]
    return cambiados


def sobrantes(atlas, entradas, carpeta, usados, ocupados, ids, desde=900.0):
    """Los estilos que no salieron antes (incluidos los que no le gustan o no encajaron) entran una vez cada uno
    después del minuto 15, repartidos, para tener más variedad. Solo estilos de frase: no piden datos que inventar."""
    final = entradas[-1]["end"]
    if final - desde < 60:
        return []
    libres = {}
    for e in NUEVOS + [e for _, e in TEMAS]:
        if e[2] == "frase" and e[1] in CON_PLANTILLA and e[1] not in apagados and not usados[e[1]]:
            libres.setdefault(e[1], e)
    orden = sorted(libres, key=lambda a: zlib.crc32(f"{carpeta.name}{a}".encode()))
    if not orden:
        return []
    tramo = carpeta / "opinion_tramo.json"
    op = json.loads(tramo.read_text()) if tramo.exists() else {"inicio": 0, "fin": 0}
    ocupados = list(ocupados) + [(op["inicio"], op["fin"])]
    paso, out = (final - desde) / len(orden), []
    for k, aid in enumerate(orden):
        meta = desde + paso * k + 4
        ini = next((e["start"] for e in entradas if e["start"] >= meta and e["start"] + 6 <= final
                    and not any(a < e["start"] + 10 and b > e["start"] - 4 for a, b in ocupados)), None)
        if ini is None or ini > meta + paso:
            continue
        fin = ini + 6.0
        estilo, _, tipo = libres[aid]
        texto = atlas.get_covered_text(entradas, ini, fin)
        sid = 1000 + int(ini)
        while sid in ids:
            sid += 1
        ids.add(sid)
        ocupados.append((ini, fin))
        out.append(dict(segment_id=sid, type="plano_animado", source="remotion", origen="agregar_planos",
                        start_seconds=round(ini, 1), end_seconds=round(fin, 1), duration=6.0, covers_text=texto, plano_tipo=tipo,
                        atlas_style=estilo, atlas_id=aid, relleno=True, sobrante=True,
                        ia_prompt=atlas.gen_prompt(tipo, estilo, aid, texto, {}),
                        scene_description_es=f"[{estilo} {aid}] {texto[:100]}"))
    return out


def agregar(carpeta, segmentos, hasta=None):
    """Recibe los segmentos de /pipeline y devuelve la lista con los planos incluidos."""
    carpeta = Path(carpeta).resolve()
    sys.path.insert(0, str(AQUI))
    argv, sys.argv = sys.argv, [sys.argv[0], str(carpeta)]     # el módulo lee argv al importarse
    import generar_timeline_atlas as atlas
    sys.argv = argv
    entradas = atlas.parse_srt(str(carpeta / f"{carpeta.name}.srt"))
    todas = atlas.palabras(entradas)
    hasta = min(hasta or 900, entradas[-1]["end"])   # regla: sin planos animados después del minuto 15
    fin_frase = (".", "?", "!", "…")

    # titulares y ajustes redactados a mano en una corrida anterior
    previo = carpeta / "05-montaje" / "timeline.json"
    viejos = json.loads(previo.read_text())["visual_timeline"] if previo.exists() else []
    ajustes = {s["covers_text"]: {k: s[k] for k in AJUSTES if k in s} for s in viejos}

    # decisiones de quien leyó el guion (Claude en /pipeline): mandan sobre las reglas
    archivo = carpeta / "05-montaje" / "planos_elegidos.json"
    elegidos = json.loads(archivo.read_text()) if archivo.exists() else {}

    # los planos que /pipeline marca sin estilo del Atlas conservan su momento (trigger) y reciben estilo
    anclas = sorted(s["start_seconds"] for s in segmentos
                    if s.get("type") == "plano_animado" and not s.get("atlas_id"))
    base = [s for s in segmentos if not (s.get("type") == "plano_animado" and not s.get("atlas_id"))]

    huecos = []

    def medir():
        huecos.clear()
        t = 0.0
        for s in sorted(base, key=lambda s: s["start_seconds"]):
            if s["start_seconds"] > t:
                huecos.append((t, min(s["start_seconds"], hasta)))
            t = max(t, s["end_seconds"])
        if t < hasta:
            huecos.append((t, hasta))
    medir()

    def arranques(desde, limite):
        """Comienzos de frase (o, si no hay cerca, de palabra) donde puede empezar un plano."""
        frase, palabra, abre = [], [], True
        for a, _, w in todas:
            if desde - 0.05 <= a <= limite:
                (frase if abre else palabra).append(a)
            abre = w.rstrip('"”').endswith(fin_frase)
        cerca = [a for a in frase if a <= desde + 3.0]         # no saltar demasiado por esperar el punto
        return cerca or palabra or frase

    def final(desde, limite, maximo=MAXIMO):
        tope = min(desde + maximo, limite)
        rango = [(b, w.rstrip('"”')) for _, b, w in todas if desde + MINIMO <= b <= tope]
        for signos in (fin_frase, (",", ";", ":")):
            cortes = [b for b, w in rango if w.endswith(signos)]
            if cortes:
                return cortes[-1]
        return min(desde + min(8.0, maximo), limite)

    def tramo(desde, maximo=MAXIMO):
        """(inicio, fin) de un plano que empieza en 'desde' o poco después, sin pisar un Flow."""
        for a, b in huecos:
            if b - max(a, desde) < MINIMO:
                continue
            ini = next(iter(arranques(max(a, desde), b - MINIMO)), None)
            if ini is not None:
                return ini, final(ini, b, maximo)
        return None

    def llenar(minuto, puestos, maximo, aire, repartir):
        """Completa un minuto hasta POR_MINUTO planos sin pisar los ya puestos."""
        puestos = list(puestos)
        t = minuto * 60.0
        while t < (minuto + 1) * 60 and sum(int(x // 60) == minuto for x, _ in puestos) < POR_MINUTO:
            nuevo = tramo(t, maximo)
            if not nuevo or nuevo[0] >= (minuto + 1) * 60:
                break
            choque = [y for x, y in puestos if nuevo[0] < y + aire and x < nuevo[1] + aire]
            if choque:
                t = max(t + 0.5, max(choque) + aire)
                continue
            puestos.append(nuevo)
            t = nuevo[1] + aire
            if repartir:
                n = sum(int(x // 60) == minuto for x, _ in puestos)
                t = max(t, minuto * 60.0 + n * CADA)
        return puestos

    tramos = []
    for ancla in anclas:                                        # primero los triggers de /pipeline
        t = tramo(ancla)
        if t and t[0] - ancla <= 8.0 and all(t[1] + AIRE <= x or t[0] >= y + AIRE for x, y in tramos):
            tramos.append(t)

    # una noticia va en el diario aunque /pipeline le hubiera puesto Flow (como mucho 3, separadas)
    noticias = []
    for f in sorted([s for s in base if s.get("type") != "plano_animado"], key=lambda s: s["start_seconds"]):
        ini, fin = f["start_seconds"], f["end_seconds"]
        if (ini < hasta and fin - ini >= 4.0 and re.search(NOTICIA, f.get("covers_text", ""), re.I) and not no_es_noticia(f.get("covers_text", ""))
                and len(noticias) < 3 and (not noticias or ini - noticias[-1][0] >= 90)):
            base.remove(f)
            a, b = ventana_noticia(atlas, entradas, ini, fin)
            resto = [dict(f, end_seconds=a, duration=round(a - ini, 2))] if a - ini >= 3.0 else []
            base[:] = hacer_sitio(base, a, b) + resto
            noticias.append((a, b))
    tramos = [t for t in tramos if all(t[1] <= a or t[0] >= b for a, b in noticias)] + noticias
    medir()

    def completar(minuto, cuota):
        # de lo más holgado a lo más apretado: primero planos largos y repartidos
        intentos = [llenar(minuto, tramos, mx, aire, rep)
                    for mx, aire in ((10, AIRE), (8, AIRE), (6.5, 3.0), (5.5, 2.0))
                    for rep in (True, False)]
        return next((i for i in intentos if cuenta(i, minuto) >= cuota), max(intentos, key=lambda i: cuenta(i, minuto)))

    cuenta = lambda ts, minuto: sum(int(x // 60) == minuto for x, _ in ts)
    cortos, cedidos = [], []
    for minuto in range(int(hasta // 60) + 1):
        cuota = round(min(60.0, hasta - minuto * 60) / CADA)
        mejor = completar(minuto, cuota)
        # los planos mandan: si no caben, se quita el Flow que más sitio libera
        while cuenta(mejor, minuto) < cuota:
            opciones = []
            for f in [f for f in base if f.get("type") != "plano_animado"
                      and f["end_seconds"] > minuto * 60 and f["start_seconds"] < (minuto + 1) * 60]:
                base.remove(f)
                medir()
                prueba = completar(minuto, cuota)
                libre = sum(max(0, min(b, (minuto + 1) * 60) - max(a, minuto * 60)) for a, b in huecos)
                opciones.append((cuenta(prueba, minuto), libre, -f["start_seconds"], f, prueba))
                base.append(f)
                medir()
            if not opciones:
                break
            _, _, _, f, mejor = max(opciones, key=lambda o: o[:3])
            base.remove(f)
            medir()
            cedidos.append(f)
        tramos = mejor
        if cuenta(mejor, minuto) < cuota:
            cortos.append(f"{minuto}:00 ({cuenta(mejor, minuto)})")
    if cortos:
        print(f"  ⚠ minutos sin sitio para {POR_MINUTO} planos: {', '.join(cortos)}")
    if cedidos:
        print("  ↪ Flow que cedieron su sitio a un plano: "
              + ", ".join(f"{int(f['start_seconds'] // 60)}:{int(f['start_seconds'] % 60):02d}" for f in cedidos))

    registro = AQUI / "_config" / "elenco_videos.json"       # estilos que usó cada video, en orden
    elencos = json.loads(registro.read_text()) if registro.exists() else {}
    otros = [v for k, v in elencos.items() if k != carpeta.name]
    previos = set(otros[-1]) if otros else set()
    nuevos, usados, recientes, ids = [], Counter(), [], {s["segment_id"] for s in base}
    import tramo_continuo
    import animaciones
    apagados.clear()
    apagados.update(animaciones.apagadas(animaciones.arco_de(carpeta)))
    largo = None if "V07" in apagados else tramo_continuo.el_largo(entradas)
    import estilos
    preferidos.clear()
    preferidos.update(estilos.juntar(carpeta, "planos"))
    en_ruta.clear()
    if largo:
        en_ruta.update(p["lugar"].lower() for p in largo["paradas"])
        (carpeta / "05-montaje").mkdir(exist_ok=True)
        (carpeta / "05-montaje" / "recorrido_propuesto.json").write_text(json.dumps(largo, ensure_ascii=False, indent=2))
        print(f"  🗺 RECORRIDO de 3+ ciudades detectado ({' → '.join(p['lugar'] for p in largo['paradas'])}): "
              "usar V07 (revisar recorrido_propuesto.json, completar grande/chico/dibujo, guardar como recorrido.json y correr tramo_continuo.py)")
    cifras = cifras_en_huecos(atlas, entradas, tramos + [(s["start_seconds"], s["end_seconds"]) for s in base], hasta)
    for ini, fin in sorted(tramos + cifras):
        texto = atlas.get_covered_text(entradas, ini, fin)
        # por segundo de inicio, con 4 s de tolerancia (el hueco puede moverse entre corridas)
        cerca = min(elegidos, key=lambda k: abs(int(k) - ini), default=None)
        elegido = elegidos.pop(cerca) if cerca is not None and abs(int(cerca) - ini) <= 4 and (ini, fin) not in cifras else {}
        estilo, aid, tipo, relleno = elegir(atlas, texto, usados, recientes, elegido.get("atlas_id"), previos, carpeta.name)
        if (ini, fin) in noticias and "#26" not in apagados and not usados["#26"]:
            estilo, aid, tipo, relleno = "Diario Antiguo", "#26", "periodico", True
        if (ini, fin) in cifras and "V02" not in apagados and not usados["V02"]:
            estilo, aid, tipo, relleno = "Año Gigante", "V02", "frase", True
        if aid == "V06" and not planos_nuevos.comparacion(texto):
            estilo, aid, tipo, relleno = "Año Gigante", "V02", "frase", True
        extra = {} if relleno else atlas.extract_extra(tipo, texto)
        sid = 1000 + int(ini)                                   # estable entre corridas: no confunde renders
        while sid in ids:
            sid += 1
        ids.add(sid)
        seg = dict(segment_id=sid, type="plano_animado", source="remotion", origen="agregar_planos",
                   start_seconds=round(ini, 1), end_seconds=round(fin, 1),
                   duration=round(fin - ini, 2), covers_text=texto, plano_tipo=tipo,
                   atlas_style=estilo, atlas_id=aid, relleno=relleno,
                   ia_prompt=atlas.gen_prompt(tipo, estilo, aid, texto, extra),
                   scene_description_es=f"[{estilo} {aid}] {texto[:100]}")
        if tipo == "propiedad":
            seg["propiedad_location"] = extra.get("location", "")
        if aid == "#07":
            seg["traslado_origen"], seg["traslado_destino"] = atlas.extract_lugares(texto)
        seg.update(ajustes.get(texto, {}))
        for clave in ("foto", "motivo", "frase"):
            if elegido.get(clave):
                seg[clave] = elegido[clave]
        if elegido.get("titular"):
            seg["periodico"] = {**seg.get("periodico", {}), "titular": elegido["titular"]}
        if aid == "#26" and not seg.get("periodico", {}).get("titular"):
            seg["periodico"] = {**seg.get("periodico", {}), "titular": titular_automatico(texto)}
        elif aid != "#26":
            seg.pop("periodico", None)
        if aid == "V04":
            seg["lugares"] = list(atlas.extract_lugares(texto))
        nuevos.append(seg)
        usados[aid] += 1
        recientes.append(aid)

    nuevos = [s for s in nuevos if s["atlas_id"] not in apagados]
    extras = sobrantes(atlas, entradas, carpeta, usados,
                       [(x["start_seconds"], x["end_seconds"]) for x in base + nuevos], ids)
    if extras:
        print(f"  🎞 estilos sin usar, después del minuto 15: {len(extras)}")
        nuevos += extras
    elencos.pop(carpeta.name, None)
    elencos[carpeta.name] = sorted(usados)
    registro.write_text(json.dumps(elencos, indent=1))
    print(f"\n  🎞 planos animados: {len(nuevos)} ({(len(nuevos) - len(extras)) / (hasta / 60):.1f}/min antes del 15), Flow sin cambios: {len(base)}")
    for estilo, n in Counter(s["atlas_style"] for s in nuevos).most_common():
        print(f"      {estilo}: {n}")
    for s in nuevos:
        if s["atlas_id"] == "#26" and not s.get("periodico", {}).get("titular"):
            print(f"      FALTA TITULAR seg {s['segment_id']}: {s['covers_text']}")
    todos = sorted(base + nuevos, key=lambda s: s["start_seconds"])
    separar_planos(todos, [(e["start"], e["end"]) for e in entradas])
    return todos

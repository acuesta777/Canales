"""DISPARADORES DIRECTOS: planos que salen por lo que DICE la frase, sin depender de la etiqueta de la IA (pedido del usuario, 2026-12-31).

  periódico (Diario Antiguo)  → se habla de una noticia, salga en prensa, radio, TV o redes máx. 4 por video (cada uno con otro diseño)
  mapa con zoom               → se nombra una ciudad o un país                            cada lugar máx. 2 veces, lejos una de otra
  Año Gigante                 → un monto de dinero o un año                               máx. 4; cada uno con otra forma; un año no se repite
  Recorrido / Mapa de Transporte → un viaje con origen y destino en la misma frase        1 de cada uno
  Plano Técnico               → una casa, mansión o finca con su lugar o su tamaño        1
  Mapa Topográfico            → llegar a la cima, ser el mejor                            1
  Comparación (barras)         → dos cifras de lo mismo que se enfrentan en la frase      1
  Clase en Pizarrón            → se cuentan o enumeran cosas («dos verbos: …», «tres razones») 2
  ficha de personaje           → se presenta al protagonista (nombre y oficio, o su edad)  1
  ficha de capítulo            → la historia cambia de etapa («años después», «volver a…») 3
  ficha de collage             → una cantidad con lo que cuenta («28 años de silencio»)    2
  Collage de Archivo                   → infancia, nacimiento, recuerdos, debut                    1

repartir(tramos) escribe t["directo"] = {"estilo", "motivo", …} en los tramos elegidos. Flow manda siempre; dos directos nunca van seguidos.
"""
import re

SEP_IGUAL = {"Diario Antiguo": 120, "Clase en Pizarrón": 240, "ficha capitulo": 200, "ficha collage": 240, "Año Gigante": 80, "mapa": 60}      # segundos entre dos del mismo tipo
TOPE = {"Diario Antiguo": 4, "Clase en Pizarrón": 2, "ficha capitulo": 3, "ficha collage": 2, "Año Gigante": 4, "mapa": 5}                # los demás: 1
MISMO_LUGAR = 300
DUR = 4.5                                                                 # menos que esto no da tiempo a leerlo

from no_noticia import no_es_noticia
# nombres de periódicos y portales (con mayúscula: «el tiempo» o «el mundo» normales no cuentan). Un programa de TV no es prensa.
DIARIOS = (r"(?:El (?:Universal|Tiempo|Universo|Colombiano|Nacional|Pa[íi]s|Mundo|Espectador|Heraldo|Comercio|Clar[íi]n|Imparcial|Nuevo Herald|Diario|Sol de M[ée]xico|Financiero|Mercurio|Peruano)"
           r"|La (?:Naci[óo]n|Prensa|Jornada|Vanguardia|Rep[úu]blica|Tercera|Opini[óo]n|Raz[óo]n)|Infobae|Exc[ée]lsior|Milenio|[ÚU]ltimas Noticias|Listín Diario|Diario Libre"
           r"|(?:The )?New York Times|(?:The )?Washington Post|Miami Herald|Forbes|People en Espa[ñn]ol|(?:Revista )?TVyNovelas)")
PAPEL = r"\b(?:titular(?:es)?|portadas?|peri[óo]dicos?|la prensa|nota de prensa|primera plana)\b"
_LUGAR = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?: (?:de )?[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){0,2}"
# la noticia, venga de donde venga (radio, TV, redes): alguien la dio, la anunció o la publicó
NOTICIA = (r"\b(?:noticias?|noticieros?|exclusiva|comunicado|rueda de prensa|conferencia de prensa|reportaje|en redes|la radio|emisora|canal de televisi[óo]n|programa de televisi[óo]n"
           r"|anunci(?:[óo]|aron|aba|aban)|inform(?:[óo]|aron)|report(?:[óo]|aron)|public(?:[óo]|aron)|revel(?:[óo]|aron)|confirm(?:[óo]|aron)|declar(?:[óo]|aron)|se filtr[óo]|se dio a conocer)\b"
           r"|(?-i:[Ss]eg[úu]n (?:Telemundo|Univisi[óo]n|Televisa|TV Azteca|Caracol|RCN|CNN|Ventaneando|Venevisi[óo]n|la agencia|medios))|(?-i:\b(?:Telemundo|Univisi[óo]n|Ventaneando|CNN)\b)")
CUENTA = (r"\b(dos|tres|cuatro|cinco|seis|siete|[2-7]) ((?:palabras|versiones|frases|verbos|preguntas|respuestas|cosas|razones|motivos|pasos|claves|secretos|errores|datos|reglas|pruebas|se[ñn]ales|detalles|"
          r"maneras|formas|teor[íi]as|caminos|hechos|pa[íi]ses)\b)")
CAPITULOS = [(r"\bhay que volver a|\btodo (?:empez|comenz)[óo]|\bvolvamos a|\bla historia (?:empieza|comienza)|\bsus (?:inicios|comienzos)", "El comienzo"),
             (r"\btodo (?:cambi[óo]|se tuerce|se torci[óo]|se derrumb[óo]|se vino abajo)|\bel escenario cambia|\bpunto de quiebre|\bnada volvi[óo] a ser", "Todo cambia"),
             (r"\b(?:a[ñn]os|meses|tiempo) (?:despu[ée]s|m[áa]s tarde)\b(?! de\b)", "Años después"),
             (r"\bal final\b|\bel final de\b|\bcap[íi]tulo final|\bsus [úu]ltimos (?:a[ñn]os|d[íi]as|meses)", "El final")]
CANTIDAD = (r"\b(\d{1,3}) (a[ñn]os|discos|canciones|novelas|pel[íi]culas|hijos|matrimonios|conciertos|premios|meses|d[íi]as) (?:de |sin |en |fuera |junto )(\w+)(?: (\w+))?")
INFANCIA = r"\b(?:infancia|ni[ñn]ez|de ni[ñn][oa]|naci[óo]|creci[óo] en|recuerdos?|debut[óo]?|sus inicios|sus comienzos)\b"
VIAJE = r"\b(?:mud[óo]|viaj[óo]|traslad[óo]|emigr[óo]|se fue|lleg[óo]|regres[óo]|volvi[óo]|dej[óo]|sali[óo]|vol[óo]|cruz[óo]|exili[óo])\b"


def _sin_medios(texto):
    """El texto sin los nombres de medios («El Universal de México» no es un lugar)."""
    return re.sub(DIARIOS + r"(?: de " + _LUGAR + ")?", " ", texto)


def titular(texto):
    """(titular, entero): hasta 32 letras con las palabras que se oyen: la noticia, no el nombre del medio. "" si la frase no da para uno.
    entero = False si hubo que cortar la idea a la mitad."""
    vacias = {"a", "un", "una", "el", "la", "los", "las", "de", "del", "en", "y", "que", "con", "por", "para", "su", "sus", "le", "lo", "no", "se", "al", "como", "cómo", "según", "pero", "o", "e", "fue",
              "era", "son", "es", "ni", "lo", "más", "muy", "sin", "sobre", "entre", "toda", "todo", "todos", "todas", "casi", "tras", "cuando", "donde", "quien", "ha", "había", "esa", "ese", "esta", "este"}
    mejor = ("", False)
    marcado = re.sub(r"([Ss]eg[úu]n )?" + DIARIOS + r"(?: de " + _LUGAR + ")?", " § ", texto)      # § = aquí se nombró un medio
    for frase in re.split(r"[.:;?!¿¡,«»\"“”]+", marcado):
        if re.search(PAPEL, frase, re.I):
            continue
        w = re.sub(r"\b[Ss]eg[úu]n\b", " ", frase).split()
        while w and (w[0].lower() in vacias and w[0].lower() not in ("un", "una", "el", "la", "no", "lo", "le", "se")):
            w.pop(0)
        quitadas = []
        while w and w[0] == "§":
            w.pop(0)
        if "§" in w:      # «la respuesta que recogieron El Colombiano…»: sin el medio queda a medias
            w = w[:w.index("§")]
            quitadas.append("§")
        while w and len(" ".join(w)) > 32:
            quitadas.append(w.pop().lower())
        while w and w[-1].lower() in vacias:
            quitadas.append(w.pop().lower())
        t = " ".join(w).upper()
        if quitadas and quitadas[-1] not in ("y", "e", "pero") and "y" in w and w.index("y") >= 3:      # no cabe entera: queda la primera idea completa
            w = w[:w.index("y")]
            quitadas.append("y")
            t = " ".join(w).upper()
        entero = not quitadas or quitadas[-1] in ("y", "e", "pero")      # «rompió el silencio (y amenazó…)» se entiende solo
        if len(w) >= 3 and (entero, len(t)) > (mejor[1], len(mejor[0])):
            mejor = (t, entero)
    return mejor


def paises_dichos(tramos):
    """{ciudad: país} de los «Pereira, Colombia» del guion: sirve cuando más adelante solo se dice la ciudad."""
    import planos_nuevos
    out = {}
    for a, b in re.findall(rf"({_LUGAR}), ({_LUGAR})", _sin_medios(" ".join(t["texto"] for t in tramos))):
        if a not in out and (l := planos_nuevos.lugar_de(f"{a}, {b}")) and l["pais"]:
            out[a] = b
    return out


def lugar(t, paises):
    """El lugar real que nombra el tramo («Pereira, Colombia») o ""."""
    import planos_nuevos
    texto = _sin_medios(t["texto"])
    for a, b in re.findall(rf"({_LUGAR}), ({_LUGAR})", texto):
        if (l := planos_nuevos.lugar_de(f"{a}, {b}")) and l["pais"]:
            return f"{a}, {b}"
    if t["que"] == "persona" or ("?" in texto and t["que"] != "lugar"):
        return ""
    central = t["que"] == "lugar" and not (re.search(PAPEL, texto, re.I) or re.search(r"\bprograma|\bcanal\b", texto, re.I))      # «un titular de México» no es estar en México
    antes = r"(?:\b(?:[Ee]n|[Dd]esde|[Hh]acia|[Hh]asta|a|[Ee]ra|de|[Ee]s)\s+|^(?!Era |En |Desde |Hacia |Es )|[.?!]\s+(?!Era |En |Desde |Hacia |Es ))" if central else r"\b[Ee]n\s+"
    for a in re.findall(antes + f"({_LUGAR})", texto):
        for nombre in (a, a.split()[0]):
            d = f"{nombre}, {paises[nombre]}" if nombre in paises else nombre
            if planos_nuevos.lugar_de(d):
                return d
    return ""


def _fecha(texto):
    """(dato grande, línea pequeña) del recuadro del mapa: la fecha si se dice."""
    m = re.search(r"(?:\b(\d{1,2}) de )?(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre) de (\d{4})", texto, re.I)
    if m:
        return (m[1], f"{m[2]} {m[3]}".capitalize()) if m[1] else (m[3], m[2].capitalize())
    m = re.search(r"\b(?:19|20)\d\d\b", texto)
    return (m[0], "") if m else ("", "")


def _pizarra(x, m, quien):
    """Lo que se escribe en la pizarra: lo que se cuenta («Dos verbos») y lo que sigue en la frase, sin cortar palabras."""
    d = {"titulo": m[0].capitalize()}
    sigue = re.split(r"[.?!]", x[m.end():])[0].strip(" :,;")
    if not 2 <= len(sigue.split()) or len(sigue) > 60:
        sigue = next((f.strip() for f in re.split(r"[.,:;?!]", x) if m[0] not in f and 2 <= len(f.split()) and len(f.strip()) <= 60), "")
    if sigue:
        d["ejemplo"] = sigue[0].upper() + sigue[1:]
    if quien and quien.get("apodo"):
        d["formula"] = quien["apodo"]
    return d


def candidatos(t, paises, quien=None):
    """[(puntos, tipo, datos)] de lo que pide esta frase."""
    import agregar_planos as ap, generar_timeline_atlas as atlas, planos_nuevos
    x, out = t["texto"], []
    persona = t["que"] == "persona"
    medio = re.search(DIARIOS, x)
    papel, noti = re.search(PAPEL, x, re.I), re.search(NOTICIA, x, re.I)
    if (medio or papel or noti) and not no_es_noticia(x) and (tt := titular(x))[0]:
        ti, entero = tt
        noticia = re.search(r"\bNO\b|\b(?!JOSÉ\b|ANDRÉ\b|QUÉ\b|DESPUÉ|CAFÉ\b)\w{2,}(?:[ÓÉ]|ARON|IERON)\b", ti)      # el titular cuenta algo que pasó («rompió el silencio»)
        out.append((3 + 2 * bool(re.search(r"\btitular|portada|primera plana", x, re.I)) + bool(medio) + len(ti) / 32 - 2 * ("?" in x) - 3 * (not entero) - 2.6 * (not noticia), "Diario Antiguo",
                    {"titular": ti, "motivo": f"noticia: {(medio or papel or noti)[0]}"}))
    if l := lugar(t, paises):
        out.append((6 + (t["que"] == "lugar") + 0.5 * (0 <= x.find(l.split(",")[0]) < 25), "mapa", {"lugar": l, "motivo": f"nombra un lugar: {l}"}))
    monto = re.search(ap.MONTO, x, re.I) and not re.search(ap.PREMIOS, x, re.I)
    if (monto or t.get("persona") != "protagonista") and (g := ap.gigante(x)):
        out.append((8 if monto else 4 + (t["que"] == "fecha_cifra") - persona, "Año Gigante", {"cifra": g, "motivo": ("monto: " if monto else "año: ") + g}))
    if re.search(VIAJE, x, re.I):
        o, d = atlas.extract_lugares(x)
        a, b = planos_nuevos.resolver(o), planos_nuevos.resolver(d)
        if a and b and a[:2] != b[:2]:
            out.append((9, "viaje", {"motivo": f"viaje: {o} → {d}"}))
    for aid, estilo, que in (("#14", "Plano Técnico", "propiedad"), ("#08", "Mapa Topográfico", "cima")):
        pats = next(r[4] for r in atlas.TRIGGER_TABLE if r[1] == aid)
        if m := next((m for p in pats if (m := re.search(p, x, re.I))), None):
            out.append((7, estilo, {"motivo": f"{que}: {m[0][:40]}"}))
    if planos_nuevos.comparacion(x):
        out.append((9, "Comparación", {"motivo": "dos cifras enfrentadas"}))
    if (m := re.search(CUENTA, x, re.I)) and "?" not in x:
        out.append((5 + (":" in x) + (t.get("momento") == "lista"), "Clase en Pizarrón", {"motivo": f"enumera: {m[0]}", "pizarra": _pizarra(x, m, quien)}))
    if quien and quien.get("fotos") and t.get("persona") == "protagonista" and quien["oficio"]:
        oficio = quien["oficio"].split()[-1]
        nombrado = any(p and p in x for p in (quien["nombre"], quien["apodo"], quien["nombre"].split()[-1]))
        if re.search(rf"\b{re.escape(oficio)}\b", x, re.I) and "?" not in x:
            out.append((8 + 0.3 * nombrado - t["inicio"] / 60, "ficha personaje", {"motivo": "presenta al protagonista", "ficha": dict(tipo="personaje", titulo=quien["nombre"], dato=oficio.capitalize(),
                        items=[], detalle=quien["apodo"])}))
    for n, (pat, tit) in enumerate(CAPITULOS):
        if (m := re.search(pat, x, re.I)) and "?" not in x and t["inicio"] > 80:      # en la entrada no hay capítulos
            if tit == "Años después" and not re.search(r"a[ñn]os", m[0], re.I):
                tit = "Tiempo después"
            out.append((7 if n < 2 else 5.5, "ficha capitulo", {"motivo": f"nueva etapa: {m[0]}", "ficha": dict(tipo="capitulo", titulo=tit, detalle="")}))
            break
    if (m := re.search(CANTIDAD, x, re.I)) and m[3].lower() not in ("los", "las", "la", "el", "su", "sus", "un", "una", "que"):
        resto = x[m.start(2):].split(",")[0].split(".")[0].split()[:3]
        out.append((5.8, "ficha collage", {"cifra": m[1], "motivo": f"cantidad: {m[0]}", "ficha": dict(tipo="collage", dato=m[1], titulo=" ".join(resto).capitalize(), detalle="")}))
    if m := re.search(INFANCIA, x, re.I):
        out.append((5, "Collage de Archivo", {"motivo": f"pasado: {m[0]}"}))
    return out


def repartir(tramos, apagados=(), quien=None):
    """Elige los mejores de todo el video (no los primeros que aparezcan) y los deja en t["directo"]. Devuelve cuántos."""
    import timeline_nuevo
    ids, _ = timeline_nuevo._ids_estilos()
    paises = paises_dichos(tramos)
    for t in tramos:
        t.pop("directo", None)
    todos = [(p, i, tipo, d) for i, t in enumerate(tramos) if not (t.get("escena") and t.get("prompt"))
             and t["dur"] + max(0, (tramos[i + 1]["dur"] - 3) if i + 1 < len(tramos) else 0) >= DUR for p, tipo, d in candidatos(t, paises, quien)]
    puestos, n = [], {}
    todos = [c for c in todos if c[0] >= 3]      # un periódico con el titular cortado y sin nombrar el medio no vale la pena
    for p, i, tipo, d in sorted(todos, key=lambda c: (-c[0], c[1])):
        ini = tramos[i]["inicio"]
        if any("directo" in tramos[k] for k in (i - 1, i, i + 1) if 0 <= k < len(tramos)):
            continue
        estilo = tipo
        if tipo == "viaje":
            estilo = next((e for e in ("Recorrido en Mapa", "Mapa de Transporte") if not n.get(e) and ids.get(e) not in apagados), None)
        if not estilo or n.get(estilo, 0) >= TOPE.get(estilo, 1) or (estilo != "mapa" and (estilo.replace(" ", "_") in apagados if estilo.startswith("ficha ") else estilo not in ids or ids[estilo] in apagados)):
            continue
        if any(e == estilo and abs(s - ini) < SEP_IGUAL.get(estilo, 0) for e, s, _ in puestos):
            continue
        dato = (d.get("ficha") or {}).get("titulo") or d.get("lugar") or d.get("cifra") or d.get("titular")
        iguales = [s for e, s, x in puestos if e == estilo and x == dato]
        if iguales and (estilo != "mapa" or len(iguales) >= 2 or min(abs(s - ini) for s in iguales) < MISMO_LUGAR):
            continue
        tramos[i]["directo"] = {"estilo": estilo, **d}
        puestos.append((estilo, ini, dato))
        n[estilo] = n.get(estilo, 0) + 1
    for n, t in enumerate([t for t in tramos if (t.get("directo") or {}).get("estilo") == "ficha capitulo"], 1):
        t["directo"]["ficha"]["detalle"] = f"Capítulo {n}"      # numerados en el orden en que salen
    return len(puestos)


def protagonista(carpeta):
    """Nombre, apodo, oficio y si hay fotos suyas, para la ficha de personaje."""
    import fichas_datos, identidad
    return {**identidad.ficha(carpeta), "fotos": bool(fichas_datos.fotos_de(carpeta))}


def ficha_de(t):
    """La ficha que pide el tramo. Mapa con zoom de un tramo: arriba, la fecha si se dice; si no, el lugar."""
    if t["directo"].get("ficha"):
        return {"segundo": int(t["inicio"]), **t["directo"]["ficha"], "directa": True}
    dato, linea = _fecha(t["texto"])
    return {"segundo": int(t["inicio"]), "tipo": "fecha", "titulo": linea, "dato": dato, "detalle": t["directo"]["lugar"], "directa": True}

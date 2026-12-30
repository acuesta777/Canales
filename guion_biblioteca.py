"""Ganchos, retención, cierres, anti-IA y políticas de la biblioteca de Prompt Guion. Complementa las reglas del canal.
  python3 guion_biblioteca.py <carpeta>            antes de escribir: ganchos y cierres a proponer, retención y ritmo
  python3 guion_biblioteca.py <carpeta> --revisar  después de escribir: muletillas, clichés, palabras sensibles, frases largas"""
import hashlib, json, pathlib, re, sys, unicodedata
import estructuras, historial

LARGA = 30   # palabras: más que esto se pierde al oído


def datos():
    f = estructuras.BIBLIOTECA
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def plano(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower().replace("ñ", "\0")) if not unicodedata.combining(c)).replace("\0", "ñ")


def guion_de(carpeta):
    c = pathlib.Path(carpeta).resolve()
    f = c / f"{c.name}.txt"
    return " ".join(re.sub(r"\[[^\]]*\]", " ", f.read_text(encoding="utf-8")).split()) if f.exists() else ""


def menos_usados(carpeta, lista, campo, n):
    c = pathlib.Path(carpeta).resolve()
    canal, yo = estructuras.canal_de(c), f"{c.parent.name}/{c.name}"
    previos = [e.get(campo) for e in historial.cargar().get("estructuras", []) if e["canal"] == canal and e["video"] != yo]
    ultimo = {v: i for i, v in enumerate(previos) if v}
    return sorted(lista, key=lambda x: (ultimo.get(x["id"], -1), hashlib.md5((yo + campo + x["id"]).encode()).hexdigest()))[:n]


def guia(carpeta):
    d = datos()
    if not d:
        return "(no está la biblioteca de Prompt Guion)"
    out = ["\nGANCHO (elegir uno; escribir `Gancho base: <id>` en estructura.md):"]
    for g in menos_usados(carpeta, d["ganchos"], "gancho", 3):
        out.append(f"- {g['id']} · {g['nombre']}: {g['formula']}\n    cuándo: {g['cuando_usarlo']}\n    riesgo: {g['riesgo']}")
    out.append("\nCIERRE (elegir uno; escribir `Cierre base: <id>`):")
    for x in menos_usados(carpeta, d["cierres"], "cierre", 2):
        out.append(f"- {x['id']} · {x['nombre']}: {x['que_es']} {x['como_hacerlo']}")
    r = d["retencion"]
    out.append(f"\nRETENCIÓN (funciones, no frases). {r['datos_investigacion']['regla']}")
    out += [f"- {f['id']}: {f.get('para_que', '')} [{f.get('cada_cuanto', '')}]\n    cómo, sin cliché: {f.get('como_escribirlo_sin_cliche', '')}" for f in r["funciones"]]
    out.append("\nRITMO:")
    out += [f"- {x}" for x in d["ritmo"]["reglas"]]
    return "\n".join(out)


# PDF Sen6 "Vicios y Clichés de Redacción AI" (2026-12-22): clichés de enganche y restos de chat cuentan como muletillas
ENGANCHE = ("nadie esta hablando de esto", "no estas preparado para", "esto es lo que nadie te conto", "sujetate a la silla",
            "pero espera, que hay mas", "lo que paso despues fue", "y eso lo cambia todo", "aca viene lo mejor", "aqui viene lo mejor",
            "que esto te quede grabado", "esta historia nos ensena", "el resto es historia", "no estoy exagerando")
RESTOS = ("oaicite", "contentreference", "turn0search", "utm_source=chatgpt", "utm_source=copilot", "[cite:", "start_span",
          "grok_card", "attached_file", "hasta mi ultima actualizacion", "espero que esto te sirva")


def muletillas(texto):
    """Frases de IA y clichés de retención que aparecen en el guion."""
    d, t = datos(), plano(texto)
    if not d:
        return []
    frases = [x["patron"] for x in d["anti_ia"] if x.get("tipo") == "frase"] + [x["frase"] for x in d["retencion"]["cliches_de_retencion"]["lista"]]
    halladas = []
    for frase in frases:
        for parte in re.sub(r"\([^)]*\)", "", frase).split(" / "):
            trozo = plano(parte.split("…")[0]).strip(" ¿?¡!.,:'\"")
            if len(trozo) >= 12:
                halladas += [trozo] * len(re.findall(r"\b" + re.escape(trozo), t))
    for frase in ENGANCHE:
        if frase not in halladas:
            halladas += [frase] * t.count(frase)
    for resto in RESTOS:   # cada resto de chat vale por tres: con uno solo ya no pasa
        halladas += [resto] * (3 * t.count(resto))
    return halladas


def sensibles(texto):
    t, out = plano(texto), {}
    for p in datos().get("palabras_sensibles", []):
        n = len(re.findall(r"\b" + re.escape(plano(p["termino"])), t))
        if n:
            out.setdefault(p["severidad"], []).append(f"{p['termino']} x{n}")
    return out


# patrones de la pestaña anti-IA que se pueden contar: (nombre, expresión sobre texto sin tildes, cuántas se toleran)
CONTABLES = (
    ("palabras de IA", r"\b(sumergi\w+|adentr\w+|fascinante|apasionante|cautivador\w*|tapiz|desentran\w+|intrincad\w+|entramado|reson\w+|asombros\w+|impresionante|increible)\b", 2),
    ("crucial/fundamental/vital/clave", r"\b(crucial|fundamental|vital|clave)\b", 2),
    ("transiciones de manual", r"\b(ademas|asimismo|por otro lado|sin embargo)\b", 5),
    ("'no es solo X' / 'no se trata de'", r"\bno (es|era|fue) (solo|solamente)\b|\bno se trata de\b", 1),
    ("verbos de marketing", r"\b(descubri|explora|desbloquea)\b|spoiler alert|plot twist", 0),
    ("superlativos en serie", r"\b(el|la) mas (grande|impactante|misterios\w+|increible|sorprendente)\b", 2),
    ("verbo 'ser' reemplazado", r"\b(se erige|se erigio|se posiciona|se consolida|constituye|ostenta|alberga)\w*", 2),
    ("bombo", r"un antes y un despues|punto de inflexion|huella imborrable|papel clave|sienta las bases|un testimonio de", 1),
    ("folleto turistico", r"joya escondida|amplia gama|de vanguardia|referente indiscutid\w+|compromiso con la excelencia|verdadero tesoro|en el corazon de", 1),
    ("adverbios de relleno", r"\b(increiblemente|sumamente|altamente|profundamente|verdaderamente|realmente|notablemente|significativamente|considerablemente|cuidadosamente|meticulosamente|constantemente|radicalmente|indudablemente)\b", 3),
    ("autoridad sin nombre", r"expertos coinciden|especialistas coinciden|numerosos estudios|algunos criticos|informes del sector|fuentes del sector|ampliamente reconocido", 0),
    ("apertura de tendencia", r"en un mundo cada vez|en la era digital|hoy mas que nunca|vertiginoso mundo", 0),
    ("moraleja o cierre de resumen", r"en resumen|en conclusion|en definitiva|solo el tiempo dira|nos deja una leccion", 0),
    ("puente que no hace falta", r"para entender (por que|como)[^.]{0,60}(retroceder|volver)", 0),
    ("rayas", "—", 4),
    ("exclamaciones", r"!", 4),
    ("puntos suspensivos", r"…|\.\.\.", 5),
    ("emojis", "[\U0001F300-\U0001FAFF]", 0),
)


def contables(texto):
    t = plano(texto)
    hallados = ((nombre, len(re.findall(patron, t)), tope) for nombre, patron, tope in CONTABLES)
    out = [f"{nombre}: {n} (tope {tope})" for nombre, n, tope in hallados if n > tope]
    largos = [len(f.split()) for f in re.split(r"(?<=[.!?…])\s+", texto) if f.split()]
    golpes = sum(all(x <= 3 for x in largos[i:i + 3]) for i in range(len(largos) - 2))
    if golpes:
        out.append(f"staccato (3 frases de 3 palabras o menos seguidas): {golpes}")
    planos = sum(max(largos[i:i + 5]) - min(largos[i:i + 5]) <= 4 for i in range(0, len(largos) - 4, 5))
    if planos:
        out.append(f"ritmo plano (5 frases seguidas casi del mismo largo): {planos}")
    return out


def revisar(carpeta):
    texto = guion_de(carpeta)
    if not texto:
        return "no hay guion todavía"
    m, s, g = muletillas(texto), sensibles(texto), sensibles(texto[:1000])
    largas = sum(len(f.split()) > LARGA for f in re.split(r"(?<=[.!?…])\s+", texto))
    out = [f"Muletillas de IA y clichés: {len(m)} {sorted(set(m))}",
           f"Palabras sensibles en el gancho: {g or 'ninguna'}",
           f"Palabras sensibles en todo el guion (alerta, revisar contexto): {s or 'ninguna'}",
           f"Patrones de IA pasados del tope: {contables(texto) or 'ninguno'}",
           f"Frases de más de {LARGA} palabras: {largas}"]
    return "\n".join(out)


if __name__ == "__main__":
    print(revisar(sys.argv[1]) if "--revisar" in sys.argv else guia(sys.argv[1]))

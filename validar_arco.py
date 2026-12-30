#!/usr/bin/env python3
"""
Validador unificado de guiones — todos los arcos narrativos.
Uso: python3 validar_arco.py <carpeta_personaje> --arco <1-7>

Arcos:
  1 — Riqueza (11 bloques, 24,500–25,500 chars)
  2 — La Mujer Que Controló la Versión (8 beats)
  3 — Porque Vive Así / PVA (9 bloques)
  4 — Detrás de Cámaras (13 bloques, series/)
  5 — Tragedia / Crisis Médica (9 bloques)
  6 — Traición / Drama Doméstico (13 bloques)
  7 — Legado / Épica Biográfica (7 fases)
"""

import sys, pathlib, re, json, argparse

VERDE    = "\033[92m"
ROJO     = "\033[91m"
AMARILLO = "\033[93m"
AZUL     = "\033[94m"
RESET    = "\033[0m"

CANALES_DIR = pathlib.Path(__file__).parent
HOOKS_FILE  = CANALES_DIR / "hooks_usados.json"

def ok(msg):    print(f"  {VERDE}✓{RESET} {msg}")
def error(msg): print(f"  {ROJO}✗{RESET} {msg}")
def warn(msg):  print(f"  {AMARILLO}⚠{RESET} {msg}")

def cargar_hooks():
    if HOOKS_FILE.exists():
        return json.loads(HOOKS_FILE.read_text(encoding="utf-8"))
    return {}

def guardar_hook(personaje, formula, primera_frase):
    hooks = cargar_hooks()
    hooks[personaje] = {"formula": formula, "primera_frase": primera_frase[:120]}
    HOOKS_FILE.write_text(json.dumps(hooks, ensure_ascii=False, indent=2), encoding="utf-8")

# ─────────────────────────────────────────────────────────────────────────────
# COMUNES A TODOS LOS ARCOS
# ─────────────────────────────────────────────────────────────────────────────

def check_longitud(texto, min_chars, max_chars, errores, advertencias):
    chars = len(texto)
    print("1. LONGITUD:")
    if min_chars <= chars <= max_chars:
        ok(f"{chars:,} chars — dentro del rango ({min_chars:,}–{max_chars:,})")
    elif chars < min_chars:
        error(f"{chars:,} chars — CORTO, faltan {min_chars-chars:,} chars")
        errores += 1
    else:
        warn(f"{chars:,} chars — LARGO por {chars-max_chars:,} chars")
        advertencias += 1
    return errores, advertencias

def check_limpieza(texto, errores, advertencias):
    print(f"\n{len('') + 1}. LIMPIEZA (sin etiquetas ni comentarios):")
    etiquetas = ["[música]", "[bloque", "[verificar]", "## ", "**", "---", "| #",
                 "[F1]", "[F2]", "[F3]", "[F4]", "[F5]", "[F6]", "[F7]",
                 "[B1]", "[B2]", "[B3]", "[B4]", "[B5]", "[B6]"]
    texto_lower = texto.lower()
    encontradas = [e for e in etiquetas if e.lower() in texto_lower]
    if not encontradas:
        ok("Texto limpio para TTS")
    else:
        error(f"Etiquetas encontradas: {encontradas}")
        errores += 1
    return errores, advertencias

def check_atribucion(texto, errores, advertencias, num):
    print(f"\n{num}. ATRIBUCIÓN DE CIFRAS:")
    texto_lower = texto.lower()
    atribuciones = ["se estima", "según reportes", "según fuentes", "aproximadamente",
                    "se calcula", "se dice que", "según publicaciones", "según medios",
                    "de acuerdo con", "cifras de", "datos de", "según", "de acuerdo a",
                    "se informó", "se supo", "trascendió", "se reveló", "fuentes cercanas",
                    "medios especializados", "según información", "reportes señalan"]
    n_attr = sum(texto_lower.count(a) for a in atribuciones)
    if n_attr >= 5:
        ok(f"{n_attr} frases de atribución encontradas")
    elif n_attr >= 2:
        warn(f"Solo {n_attr} frases de atribución — revisar cifras sin fuente")
        advertencias += 1
    else:
        error(f"Solo {n_attr} frases de atribución — riesgo legal")
        errores += 1
    return errores, advertencias

def check_cta(texto, errores, advertencias, num):
    print(f"\n{num}. CTA AL FINAL:")
    texto_lower = texto.lower()
    cta_palabras = ["suscríbete", "suscribete", "comenta", "comentarios", "comparte",
                    "like", "campana", "notificaciones", "deja tu"]
    encontrados = [p for p in cta_palabras if p in texto_lower]
    if len(encontrados) >= 3:
        ok(f"CTA presente: {encontrados[:3]}")
    elif len(encontrados) >= 1:
        warn(f"CTA incompleto — solo {encontrados}")
        advertencias += 1
    else:
        error("Sin CTA al final")
        errores += 1
    return errores, advertencias

def check_reanzuelos(texto, errores, advertencias, num):
    print(f"\n{num}. RE-ANZUELOS (retención):")
    texto_lower = texto.lower()
    anzuelos = ["lo que descubrió después", "presta atención", "aún más impactante",
                "lo que casi nadie sabe", "pero hay algo", "pero lo verdaderamente",
                "pero lo que nadie esperaba", "aquí es donde", "como veremos",
                "pero cuando", "en un momento", "lo que veremos", "apenas estamos",
                "pero antes de continuar", "lo más impactante está por venir",
                "y lo que sigue", "pero lo más sorprendente", "aquí viene",
                "pero lo que", "sin embargo", "pero hay más", "pero falta",
                "pero lo que nadie", "lo que sucedió después", "pero aún",
                "pero eso no es todo", "y sin embargo", "lo peor estaba",
                "pero aún hay más", "para comprender", "debemos volver",
                "debemos viajar", "pero la historia", "pero la verdad",
                "pero la realidad", "y es aquí donde", "y fue entonces"]
    encontrados = [a for a in anzuelos if a in texto_lower]
    if len(encontrados) >= 4:
        ok(f"{len(encontrados)} re-anzuelos detectados")
    elif len(encontrados) >= 2:
        warn(f"Solo {len(encontrados)} re-anzuelos — agregar más cada 2-3 min")
        advertencias += 1
    else:
        error(f"Solo {len(encontrados)} re-anzuelos — retención en riesgo")
        errores += 1
    return errores, advertencias

def check_vivo_o_muerto(texto, nombre, errores, advertencias, num):
    """Detecta inconsistencias de estado vivo/muerto."""
    print(f"\n{num}. ESTADO DEL PERSONAJE (vivo / fallecido):")
    texto_lower = texto.lower()

    indicadores_muerto = ["falleció", "murió", "en su memoria", "nos dejó",
                          "fue su último", "despidió del mundo", "su legado eterno",
                          "tributo", "recordamos", "descanse en paz"]
    indicadores_vivo = ["en la actualidad", "hoy en día", "actualmente", "sigue",
                        "continúa", "sus proyectos actuales", "en este momento",
                        "a sus", "años", "hoy"]

    n_muerto = sum(texto_lower.count(p) for p in indicadores_muerto)
    n_vivo   = sum(texto_lower.count(p) for p in indicadores_vivo)

    if n_muerto >= 3 and n_vivo >= 10:
        warn(f"Mezcla de indicadores vivo ({n_vivo}) y fallecido ({n_muerto}) — verificar consistencia")
        advertencias += 1
    elif n_muerto >= 3:
        ok(f"Narración coherente — personaje tratado como FALLECIDO ({n_muerto} indicadores)")
    else:
        ok(f"Narración coherente — personaje tratado como VIVO ({n_vivo} indicadores activos)")
    return errores, advertencias

def check_datos_numericos(texto, errores, advertencias, num):
    """Verifica que hay cifras concretas suficientes."""
    print(f"\n{num}. DATOS NUMÉRICOS (credibilidad):")
    texto_lower = texto.lower()
    # Dígitos seguidos de unidad
    patron_digit = re.compile(
        r'(?:^|\s|\$|€|£)(\d[\d,\.]*)\s*(millones?|mil|dólares?|años?|meses?|'
        r'semanas?|días?|cirugías?|fracturas?|películas?|premios?|récords?|%|kilos?)',
        re.IGNORECASE
    )
    # Años de 4 dígitos (1900-2099) y signos $
    patron_años    = re.compile(r'\b(19\d{2}|20\d{2})\b')
    patron_dolares = re.compile(r'\$\s*\d')
    # Números escritos en español antes de unidades (ej: "veintiocho millones")
    numeros_es = ["uno","dos","tres","cuatro","cinco","seis","siete","ocho","nueve","diez",
                  "once","doce","trece","catorce","quince","dieciséis","diecisiete","dieciocho",
                  "diecinueve","veinte","treinta","cuarenta","cincuenta","sesenta","setenta",
                  "ochenta","noventa","cien","ciento","doscientos","trescientos","cuatrocientos",
                  "quinientos","seiscientos","setecientos","ochocientos","novecientos","mil"]
    patron_escrito = re.compile(
        r'\b(' + '|'.join(numeros_es) + r')\s+(?:y\s+\w+\s+)?(millones?|dólares?|'
        r'años?|cirugías?|películas?|fractura|lesion)',
        re.IGNORECASE
    )
    n_cifras = (len(patron_digit.findall(texto)) +
                len(patron_años.findall(texto)) +
                len(patron_dolares.findall(texto)) +
                len(patron_escrito.findall(texto_lower)))
    if n_cifras >= 15:
        ok(f"{n_cifras} datos numéricos concretos")
    elif n_cifras >= 8:
        warn(f"Solo {n_cifras} datos numéricos — agregar más fechas/cifras exactas")
        advertencias += 1
    else:
        error(f"Solo {n_cifras} datos numéricos — falta credibilidad")
        errores += 1
    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 1 — RIQUEZA
# ─────────────────────────────────────────────────────────────────────────────

BLOQUES_ARCO1 = {
    "Hook / fortuna inicial":    ["se estima que", "según reportes", "su fortuna", "millones de dólares", "patrimonio"],
    "Orígenes / trayectoria":    ["nació", "infancia", "creció", "origen", "humilde", "pueblo", "ciudad natal", "sus inicios"],
    "Propiedad principal":       ["mansión", "mansion", "rancho", "hacienda", "residencia", "propiedad", "villa", "penthouse"],
    "Colección de autos":        ["auto", "carro", "colección", "ferrari", "lamborghini", "mercedes", "rolls", "garaje"],
    "Patrimonio / ingresos":     ["ingresos", "derechos de autor", "gira", "contrato", "negocios", "inversión", "salario"],
    "Vida personal / amores":    ["esposa", "esposo", "pareja", "matrimonio", "amor", "divorci", "hijo", "hija"],
    "Conflicto / revelación":    ["escándalo", "conflicto", "enfermedad", "muerte", "pérdida", "accidente", "problema"],
    "Vida cotidiana / hoy":      ["hoy", "actualmente", "en la actualidad", "retiro", "jubil", "últimos años"],
    "Cierre emotivo / CTA":      ["comenta", "cuéntanos", "comentarios", "suscríbete", "comparte", "like"],
}

HOOK_FORMULAS_ARCO1 = {
    "cinematografica": [", una noche de", ", una mañana de", ", un día de", ", primavera de",
                        "hay un rancho que", "hay una casa que", "hay una propiedad que"],
    "fortuna_directa": ["¿cuánta fortuna llegó a", "¿cuánto dinero llegó a"],
    "contraste":       ["pocos saben que detrás de", "nadie sabía que detrás de"],
    "imagen_de_lujo":  ["imagina despertar", "imagina entrar a", "imagina vivir en"],
    "pregunta_de_vida":["¿cómo vive realmente", "¿cómo vivía realmente"],
    "sabias_que":      ["¿sabías que el hombre que", "¿sabías que la mujer que", "¿sabías que quien"],
}

def validar_arco1(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()
    primera = texto.strip().split("\n")[0].strip()

    errores, advertencias = check_longitud(texto, 24500, 25500, errores, advertencias)

    print("\n2. HOOK — FÓRMULA Y VARIEDAD:")
    formula = "otra"
    for f, patrones in HOOK_FORMULAS_ARCO1.items():
        if any(p in primera.lower() for p in patrones):
            formula = f
            break
    hooks_ant = cargar_hooks()
    ultimos = list(hooks_ant.items())[-3:]
    repetida = [p for p, h in ultimos if h.get("formula") == formula and p != nombre]
    if formula == "otra":
        warn(f"Fórmula no reconocida — verificar:\n    → {primera[:100]}")
        advertencias += 1
    elif repetida:
        warn(f"Fórmula '{formula}' ya usada en: {', '.join(repetida)}")
        advertencias += 1
    else:
        ok(f"Hook fórmula '{formula}' — no repetida")

    palabras_nicho = ["fortuna", "millones", "mansión", "lujo", "riqueza", "patrimonio", "dólares", "villa", "jet"]
    if any(p in primera.lower() for p in palabras_nicho) or formula == "cinematografica":
        ok("Primera frase establece nicho de lujo")
    else:
        warn(f"Primera frase no menciona lujo/fortuna: {primera[:80]}")
        advertencias += 1

    print("\n3. LOOPS EN EL HOOK (primeros 3,500 chars):")
    hook = texto[:3500]
    n_preg = hook.count("¿")
    if n_preg >= 4:
        ok(f"{n_preg} preguntas-loop en el hook")
    elif n_preg >= 2:
        warn(f"Solo {n_preg} preguntas (pide 4–5)")
        advertencias += 1
    else:
        error(f"Solo {n_preg} preguntas — insuficiente")
        errores += 1

    print("\n4. ARCO NARRATIVO (11 bloques):")
    for bloque, palabras in BLOQUES_ARCO1.items():
        if any(p in texto_lower for p in palabras):
            ok(bloque)
        else:
            error(f"Bloque ausente: {bloque}")
            errores += 1

    errores, advertencias = check_atribucion(texto, errores, advertencias, 5)
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 6)
    errores, advertencias = check_limpieza(texto, errores, advertencias)
    errores, advertencias = check_vivo_o_muerto(texto, nombre, errores, advertencias, 8)

    print("\n9. ENFOQUE EN RIQUEZA/LUJO:")
    palabras_riqueza = ["mansión", "propiedad", "millones", "fortuna", "lujo", "lujoso",
                        "colección", "auto", "carro", "avión", "yate", "rancho"]
    n_r = sum(texto_lower.count(p) for p in palabras_riqueza)
    if n_r >= 20:
        ok(f"{n_r} menciones de riqueza/lujo")
    elif n_r >= 10:
        warn(f"Solo {n_r} menciones de riqueza/lujo")
        advertencias += 1
    else:
        error(f"Solo {n_r} menciones — guion no cumple el nicho")
        errores += 1

    guardar_hook(nombre, formula, primera)
    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 2 — LA MUJER QUE CONTROLÓ LA VERSIÓN (8 beats)
# ─────────────────────────────────────────────────────────────────────────────

BEATS_ARCO2 = {
    "B1 Imagen icónica":   ["la conocemos como", "todo el mundo conoce a", "para el mundo es"],
    "B2 Secreto de poder": ["pero lo que nadie sabe", "lo que nadie imagina", "detrás de esa imagen"],
    "B3 Origen del control":["comenzó cuando", "todo empezó", "fue en ese momento"],
    "B4 El momento de quiebre":["hasta que", "fue entonces cuando", "todo cambió"],
    "B5 Estrategia revelada":["lo que hizo fue", "su estrategia", "así fue como"],
    "B6 Consecuencias":    ["el resultado fue", "lo que consiguió", "su poder creció"],
    "B7 Hoy":              ["hoy en día", "actualmente", "en la actualidad"],
    "B8 CTA":              ["comenta", "suscríbete", "cuéntanos"],
}

def validar_arco2(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()

    errores, advertencias = check_longitud(texto, 24500, 25500, errores, advertencias)

    print("\n2. BEATS NARRATIVOS (8 beats):")
    for beat, palabras in BEATS_ARCO2.items():
        if any(p in texto_lower for p in palabras):
            ok(beat)
        else:
            warn(f"Beat no detectado: {beat}")
            advertencias += 1

    print("\n3. HOOK — IMAGEN ICÓNICA:")
    primera = texto.strip().split("\n")[0].strip()
    indicadores_imagen = ["la conocemos", "todo el mundo conoce", "todos conocen",
                          "para millones", "una figura que", "el nombre de"]
    if any(p in primera.lower() for p in indicadores_imagen):
        ok("Hook establece imagen icónica")
    else:
        warn(f"Hook no establece imagen icónica con claridad: {primera[:80]}")
        advertencias += 1

    errores, advertencias = check_atribucion(texto, errores, advertencias, 4)
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 5)
    errores, advertencias = check_cta(texto, errores, advertencias, 6)
    errores, advertencias = check_limpieza(texto, errores, advertencias)
    errores, advertencias = check_vivo_o_muerto(texto, nombre, errores, advertencias, 8)

    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 3 — PVA / PORQUE VIVE ASÍ (9 bloques)
# ─────────────────────────────────────────────────────────────────────────────

BLOQUES_ARCO3 = {
    "B1 Hook pregunta":    ["¿por qué", "¿cómo es que", "¿qué llevó a"],
    "B2 La elección":      ["decidió", "eligió", "tomó la decisión", "optó por"],
    "B3 Infancia/origen":  ["nació", "creció", "infancia", "sus orígenes"],
    "B4 El contraste":     ["mientras otros", "cuando todos", "a diferencia de"],
    "B5 El momento clave": ["fue entonces", "todo cambió", "el punto de inflexión"],
    "B6 La filosofía":     ["su filosofía", "su forma de ver", "para él", "para ella"],
    "B7 Cómo vive hoy":    ["hoy vive", "actualmente vive", "su hogar", "su casa"],
    "B8 Críticas/defensa": ["muchos critican", "hay quienes dicen", "sin embargo"],
    "B9 CTA":              ["comenta", "suscríbete", "cuéntanos", "¿tú qué piensas"],
}

def validar_arco3(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()

    errores, advertencias = check_longitud(texto, 24500, 25500, errores, advertencias)

    print("\n2. BLOQUES PVA (9 bloques):")
    for bloque, palabras in BLOQUES_ARCO3.items():
        if any(p in texto_lower for p in palabras):
            ok(bloque)
        else:
            warn(f"Bloque no detectado: {bloque}")
            advertencias += 1

    print("\n3. HOOK EN PREGUNTA:")
    primera = texto.strip().split("\n")[0].strip()
    if "¿por qué" in primera.lower() or "¿cómo" in primera.lower() or "¿qué" in primera.lower():
        ok("Hook formula PVA (pregunta directa)")
    else:
        warn(f"Hook no es pregunta directa PVA: {primera[:80]}")
        advertencias += 1

    print("\n4. ENFOQUE EN ESTILO DE VIDA (no en riqueza):")
    palabras_pva = ["eligió", "decidió", "filosofía", "principios", "valores",
                    "simplicidad", "retiro", "privacidad", "familia", "naturaleza"]
    n_pva = sum(texto_lower.count(p) for p in palabras_pva)
    if n_pva >= 8:
        ok(f"{n_pva} menciones de estilo de vida / elección")
    else:
        warn(f"Solo {n_pva} menciones de estilo de vida — verificar enfoque PVA")
        advertencias += 1

    errores, advertencias = check_atribucion(texto, errores, advertencias, 5)
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 6)
    errores, advertencias = check_cta(texto, errores, advertencias, 7)
    errores, advertencias = check_limpieza(texto, errores, advertencias)
    errores, advertencias = check_vivo_o_muerto(texto, nombre, errores, advertencias, 9)

    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 4 — DETRÁS DE CÁMARAS / SERIES (13 bloques)
# ─────────────────────────────────────────────────────────────────────────────

BLOQUES_ARCO4 = {
    "B1 Hook producción":  ["la producción", "el rodaje", "el set de", "detrás de cámaras"],
    "B2 El proyecto":      ["la serie", "la película", "el programa", "la producción"],
    "B3 Casting/elenco":   ["el reparto", "el elenco", "fue elegido", "fue seleccionado"],
    "B4 Tensiones set":    ["tensión", "conflicto", "discusión", "diferencias"],
    "B5 Secretos técnicos":["efectos especiales", "truco", "cámara", "técnica"],
    "B6 Historias personales":["en su vida personal", "fuera del set", "entre bastidores"],
    "B7 El fracaso/éxito": ["fracasó", "fue cancelada", "éxito inesperado", "récord"],
    "B8 Hoy":              ["hoy", "actualmente", "años después", "en la actualidad"],
    "B9 CTA":              ["comenta", "suscríbete", "cuéntanos"],
}

def validar_arco4(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()

    errores, advertencias = check_longitud(texto, 20000, 22000, errores, advertencias)

    print("\n2. BLOQUES DETRÁS DE CÁMARAS:")
    for bloque, palabras in BLOQUES_ARCO4.items():
        if any(p in texto_lower for p in palabras):
            ok(bloque)
        else:
            warn(f"Bloque no detectado: {bloque}")
            advertencias += 1

    print("\n3. ENFOQUE EN PRODUCCIÓN/SET:")
    palabras_arco4 = ["set", "rodaje", "cámara", "director", "productor", "escena",
                      "personaje", "guion", "elenco", "reparto", "temporada"]
    n_a4 = sum(texto_lower.count(p) for p in palabras_arco4)
    if n_a4 >= 15:
        ok(f"{n_a4} menciones de producción/set")
    else:
        warn(f"Solo {n_a4} menciones — verificar enfoque en producción")
        advertencias += 1

    errores, advertencias = check_atribucion(texto, errores, advertencias, 4)
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 5)
    errores, advertencias = check_cta(texto, errores, advertencias, 6)
    errores, advertencias = check_limpieza(texto, errores, advertencias)

    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 5 — TRAGEDIA / CRISIS MÉDICA (9 bloques)
# ─────────────────────────────────────────────────────────────────────────────

BLOQUES_ARCO5 = {
    "B1 Hook urgencia":    ["acaba de", "hace apenas", "en estos momentos", "mientras grabamos", "confirmamos que"],
    "B2 Mañana normal":    ["esa mañana", "aquel día", "comenzó como", "nada hacía prever"],
    "B3 Síntomas/inicio":  ["síntomas", "comenzó a sentir", "los primeros signos", "repentinamente"],
    "B4 Dos pistas":       ["mientras tanto", "al mismo tiempo", "por otro lado", "paralelamente"],
    "B5 Sala de espera":   ["sala de espera", "hospital", "médicos", "comunicado"],
    "B6 Primer movimiento":["el primer paso", "los médicos decidieron", "la intervención"],
    "B7 Rehabilitación":   ["rehabilitación", "recuperación", "terapia", "proceso"],
    "B8 Pronóstico":       ["pronóstico", "los médicos indican", "se espera que", "las próximas horas"],
    "B9 Alta/promesa":     ["recibió el alta", "prometió", "regresará", "continuará"],
}

FRAMING_VIVO  = ["en estos momentos", "acaba de", "hace apenas", "mientras grabamos", "ahora mismo"]
FRAMING_MUERTO= ["falleció", "murió", "aquel día", "nos dejó", "en su memoria"]

def validar_arco5(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()

    errores, advertencias = check_longitud(texto, 24500, 25500, errores, advertencias)

    print("\n2. FRAMING CORRECTO (vivo vs fallecido):")
    es_muerto = sum(texto_lower.count(p) for p in FRAMING_MUERTO) >= 3
    es_vivo   = sum(texto_lower.count(p) for p in FRAMING_VIVO)   >= 2
    if es_muerto and es_vivo:
        warn("Mezcla de framing vivo + fallecido — verificar consistencia")
        advertencias += 1
    elif es_muerto:
        ok("Framing de HOMENAJE coherente (personaje fallecido)")
    elif es_vivo:
        ok("Framing de URGENCIA/BREAKING NEWS coherente (personaje vivo)")
    else:
        warn("Framing de urgencia/homenaje no detectado con claridad")
        advertencias += 1

    print("\n3. TESTIGO CENTRAL:")
    palabras_testigo = ["su esposa", "su esposo", "su hijo", "su hija", "su madre",
                        "su padre", "su hermano", "su hermana", "su pareja",
                        "quien estuvo", "que estuvo a su lado"]
    tiene_testigo = any(p in texto_lower for p in palabras_testigo)
    if tiene_testigo:
        ok("Testigo central presente")
    else:
        warn("Testigo central no detectado — verificar que haya un familiar/pareja narrador")
        advertencias += 1

    print("\n4. BLOQUES (9 bloques):")
    for bloque, palabras in BLOQUES_ARCO5.items():
        if any(p in texto_lower for p in palabras):
            ok(bloque)
        else:
            warn(f"Bloque no detectado: {bloque}")
            advertencias += 1

    print("\n5. TRIGGERS MÉDICOS (no de lujo):")
    triggers_medicos = ["hospital", "ambulancia", "uci", "médico", "cirugía",
                        "diagnóstico", "tratamiento", "enfermedad"]
    triggers_lujo    = ["mansión", "ferrari", "yate", "colección de autos"]
    n_medico = sum(texto_lower.count(p) for p in triggers_medicos)
    n_lujo   = sum(texto_lower.count(p) for p in triggers_lujo)
    if n_medico >= 5:
        ok(f"{n_medico} triggers médicos — correcto para Arco 5")
    else:
        warn(f"Solo {n_medico} triggers médicos — verificar enfoque")
        advertencias += 1
    if n_lujo >= 5:
        warn(f"{n_lujo} triggers de lujo — Arco 5 no debe enfocarse en riqueza")
        advertencias += 1

    errores, advertencias = check_atribucion(texto, errores, advertencias, 6)
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 7)
    errores, advertencias = check_cta(texto, errores, advertencias, 8)
    errores, advertencias = check_limpieza(texto, errores, advertencias)

    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 6 — TRAICIÓN / DRAMA DOMÉSTICO (13 bloques)
# ─────────────────────────────────────────────────────────────────────────────

BLOQUES_ARCO6 = {
    "B1 Hook":           ["aquella mañana", "fue entonces", "todo comenzó", "nadie imaginaba"],
    "B2 Matrimonio":     ["matrimonio", "casaron", "vida en pareja", "años juntos"],
    "B3 El tercero":     ["apareció", "conoció a", "entró en su vida", "el tercero"],
    "B4 Vida normal":    ["mientras tanto", "en apariencia", "todo parecía"],
    "B5 Primera señal":  ["primera señal", "primera sospecha", "algo cambió", "notó que"],
    "B6 Pistas":         ["encontró", "descubrió", "mensajes", "evidencia", "pistas"],
    "B7 Confirmación":   ["confirmó", "supo la verdad", "ya no había duda"],
    "B8 Evidencia":      ["la evidencia era", "las pruebas", "irrefutable"],
    "B9 Confrontación":  ["confrontó", "enfrentó", "la discusión", "la pelea"],
    "B10 Cronología":    ["todo había comenzado", "meses antes", "años antes"],
    "B11 Perspectiva":   ["desde su perspectiva", "según él", "según ella", "su versión"],
    "B12 Separación":    ["separación", "divorcio", "se fue", "terminó la relación"],
    "B13 Resolución":    ["hoy", "después de todo", "encontró", "aprendió", "resurge"],
}

def validar_arco6(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()

    errores, advertencias = check_longitud(texto, 24500, 25500, errores, advertencias)

    print("\n2. BLOQUES TRAICIÓN (13 bloques):")
    for bloque, palabras in BLOQUES_ARCO6.items():
        if any(p in texto_lower for p in palabras):
            ok(bloque)
        else:
            warn(f"Bloque no detectado: {bloque}")
            advertencias += 1

    print("\n3. FRAMING EN PASADO (no breaking news):")
    framing_pasado  = ["aquella mañana", "aquel día", "fue entonces", "años antes",
                       "meses antes", "todo había empezado"]
    framing_urgente = ["en estos momentos", "acaba de ocurrir", "hace apenas minutos"]
    n_pasado  = sum(texto_lower.count(p) for p in framing_pasado)
    n_urgente = sum(texto_lower.count(p) for p in framing_urgente)
    if n_pasado >= 3:
        ok(f"Framing en pasado correcto ({n_pasado} indicadores)")
    else:
        warn("Framing pasado débil — Arco 6 debe narrar en pasado")
        advertencias += 1
    if n_urgente >= 2:
        error("Framing de urgencia/breaking-news en Arco 6 — PROHIBIDO")
        errores += 1

    print("\n4. SIN TRIGGERS MÉDICOS (Arco 5):")
    triggers_medicos = ["hospital", "ambulancia", "uci", "diagnóstico médico", "operación médica"]
    encontrados_med = [p for p in triggers_medicos if p in texto_lower]
    if not encontrados_med:
        ok("Sin triggers médicos — correcto")
    else:
        error(f"Triggers médicos encontrados en Arco 6: {encontrados_med}")
        errores += 1

    print("\n5. SIN ROSTROS IA:")
    rostros = ["primer plano de su rostro", "close-up de", "close up de"]
    if not any(p in texto_lower for p in rostros):
        ok("Sin indicaciones de primer plano de rostro")
    else:
        warn("Posibles indicaciones de rostros en primer plano — verificar prompts")
        advertencias += 1

    errores, advertencias = check_atribucion(texto, errores, advertencias, 6)
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 7)
    errores, advertencias = check_cta(texto, errores, advertencias, 8)
    errores, advertencias = check_limpieza(texto, errores, advertencias)
    errores, advertencias = check_vivo_o_muerto(texto, nombre, errores, advertencias, 10)

    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# ARCO 7 — LEGADO / ÉPICA BIOGRÁFICA (7 fases)
# ─────────────────────────────────────────────────────────────────────────────

FASES_ARCO7 = {
    "F1 Hook — crisis presente": [
        "a sus", "años,", "quien ", "lo que", "romperá tu corazón",
        "fachada", "titán", "guerrero"
    ],
    "F2 Origen — infancia dolor": [
        "nació", "infancia", "creció", "barrio", "ciudad", "defecto",
        "bullying", "apodo", "abandono", "primer"
    ],
    "F3 Ascenso heroico": [
        "primer papel", "oportunidad", "éxito", "rodaje", "fracturó",
        "continuó", "a pesar del dolor", "millones", "récord"
    ],
    "F4 Caída — traición + pérdidas": [
        "traición", "robó", "falleció", "murió", "pérdida", "fracasó",
        "razzie", "quebró", "deuda", "demanda"
    ],
    "F5 Redención — regreso": [
        "redención", "nadie apostaba", "volvió", "regresó", "nominación",
        "premio", "ovación", "reconocimiento"
    ],
    "F6 Hoy — guerrero cansado": [
        "hoy", "actualmente", "cicatrices", "cirugías", "titanio",
        "clavos", "dolor crónico", "retiro", "guerrero cansado",
        "cuerpo que", "precio real", "pagó el precio", "lesiones",
        "alexandra grant", "alexandra", "su hermana", "benéfico",
        "gestos de despedida", "mensaje de despedida"
    ],
    "F7 Cierre filosófico + CTA triple": [
        "legado", "no se mide en", "enseñó al mundo", "suscríbete",
        "campana", "comenta", "comparte"
    ],
}

def validar_arco7(texto, nombre):
    errores = advertencias = 0
    texto_lower = texto.lower()
    primera = texto.strip().split("\n")[0].strip()

    errores, advertencias = check_longitud(texto, 22050, 26950, errores, advertencias)

    # ── Hook fórmula obligatoria ──────────────────────────────────────────────
    print("\n2. HOOK — FÓRMULA ARCO 7 (5 elementos obligatorios):")

    # Elemento 1: apertura con edad (dígitos o número escrito)
    numeros_escritos = ["treinta", "cuarenta", "cincuenta", "sesenta", "setenta",
                        "ochenta", "noventa", "cien"]
    apertura_ok = (re.search(r'a sus \d+', primera.lower()) or
                   any(f"a sus {n}" in primera.lower() for n in numeros_escritos))
    if apertura_ok:
        ok("Apertura 'A sus X años' presente")
    else:
        error(f"Falta apertura 'A sus X años': {primera[:80]}")
        errores += 1

    # Elemento 2: sufrimiento físico en el hook
    hook = texto[:2800]
    hook_lower = hook.lower()
    palabras_fisicas = ["cirugía", "cirugías", "titanio", "clavos", "fractura",
                        "columna", "rodilla", "rodillas", "dolor", "operación",
                        "operaciones", "cicatriz", "cicatrices", "herida", "lesión"]
    n_fisico = sum(hook_lower.count(p) for p in palabras_fisicas)
    if n_fisico >= 2:
        ok(f"Sufrimiento físico en el hook ({n_fisico} menciones)")
    else:
        error("Falta sufrimiento físico en el hook — debe ir en F1, NO en F6")
        errores += 1

    # Elemento 3: frase "romperá tu corazón"
    if "romperá tu corazón" in hook_lower:
        ok("Frase 'romperá tu corazón' presente")
    else:
        error("Falta frase obligatoria 'romperá tu corazón' en el hook")
        errores += 1

    # Elemento 4: contradicción titán/vulnerable
    contradiccion = ["fachada", "titán invencible", "guerrero indestructible",
                     "invencible", "detrás de esa imagen", "debajo de esa fachada"]
    if any(p in hook_lower for p in contradiccion):
        ok("Contradicción titán/vulnerabilidad presente")
    else:
        warn("Contradicción titán/vulnerable débil — revisar hook")
        advertencias += 1

    # Elemento 5: pregunta retórica
    n_preg = hook.count("¿")
    if n_preg >= 1:
        ok(f"{n_preg} pregunta(s) retórica(s) en el hook")
    else:
        warn("Sin pregunta retórica en el hook")
        advertencias += 1

    # ── 7 Fases ───────────────────────────────────────────────────────────────
    print("\n3. ESTRUCTURA 7 FASES:")
    for fase, palabras in FASES_ARCO7.items():
        encontrado = sum(1 for p in palabras if p in texto_lower)
        if encontrado >= 3:
            ok(f"{fase} ({encontrado}/{len(palabras)} indicadores)")
        elif encontrado >= 1:
            warn(f"{fase} — solo {encontrado}/{len(palabras)} indicadores, verificar")
            advertencias += 1
        else:
            error(f"{fase} — NO DETECTADA")
            errores += 1

    # ── Traición económica ───────────────────────────────────────────────────
    print("\n4. TRAICIÓN ECONÓMICA (obligatoria en F4):")
    traicion_palabras = ["robó", "estafó", "desvió", "traición", "contador",
                         "manager", "mánager", "socio", "abogado", "firma falsa",
                         "sin autorización", "falsificó", "falsificado", "forjó",
                         "sin su conocimiento", "comprometiéndolo", "sin consentimiento",
                         "sin que él supiera", "desvió fondos", "fue estafado",
                         "fue engañado", "lo traicionó", "se aprovechó"]
    n_traicion = sum(texto_lower.count(p) for p in traicion_palabras)
    if n_traicion >= 2:
        ok(f"Traición económica presente ({n_traicion} menciones)")
    else:
        warn("Traición económica débil o ausente — verificar F4")
        advertencias += 1

    # ── Dos pérdidas ─────────────────────────────────────────────────────────
    print("\n5. DOS PÉRDIDAS DE SERES QUERIDOS (mínimo):")
    perdidas = ["falleció", "murió", "nos dejó", "perdió a", "la muerte de",
                "su muerte", "el fallecimiento"]
    n_perdidas = sum(texto_lower.count(p) for p in perdidas)
    if n_perdidas >= 2:
        ok(f"{n_perdidas} referencias a pérdidas de seres queridos")
    else:
        warn(f"Solo {n_perdidas} referencias a pérdidas — Arco 7 pide mínimo 2")
        advertencias += 1

    # ── Papel rechazado ──────────────────────────────────────────────────────
    print("\n6. PAPEL RECHAZADO (reenganche F4):")
    papel = ["rechazó", "no aceptó", "declinó", "declinó el papel",
             "terminó en manos de", "que terminó siendo de",
             "no querer hacer", "no quiso hacer", "se negó a",
             "no quería hacer", "obligado a hacer", "forzado a",
             "comprometiéndolo legalmente"]
    if any(p in texto_lower for p in papel):
        ok("Papel rechazado presente")
    else:
        warn("Papel rechazado no detectado — revisar F4")
        advertencias += 1

    # ── Palabra clave F7 ─────────────────────────────────────────────────────
    print("\n7. PALABRA CLAVE EN F7:")
    palabras_clave = ["alma indestructible", "leyenda inmortal", "corazón eterno",
                      "espíritu inquebrantable", "guerrero eterno", "titán eterno",
                      "legado eterno", "alma de acero", "espíritu inmortal"]
    tiene_clave = any(p in texto_lower for p in palabras_clave)
    if tiene_clave:
        encontrada = next(p for p in palabras_clave if p in texto_lower)
        ok(f"Palabra clave presente: '{encontrada}'")
    else:
        warn("Palabra clave de 2 palabras emocionales no detectada en F7")
        advertencias += 1

    # ── Tono dramático ───────────────────────────────────────────────────────
    print("\n8. TONO DRAMÁTICO:")
    tono_dramático = ["desolador", "desgarrador", "devastador", "calvario",
                      "pesadilla", "asfixiante", "brutal", "destrozado",
                      "arrasó", "aplastó", "hundió"]
    n_tono = sum(texto_lower.count(p) for p in tono_dramático)
    if n_tono >= 5:
        ok(f"{n_tono} palabras de tono dramático")
    elif n_tono >= 2:
        warn(f"Solo {n_tono} palabras de tono dramático — el guion debe sonar intenso")
        advertencias += 1
    else:
        error(f"Tono dramático ausente — Arco 7 requiere intensidad emocional")
        errores += 1

    # ── CTA triple en F7 ─────────────────────────────────────────────────────
    print("\n9. CTA TRIPLE EN F7:")
    cta_triple = ["suscríbete", "campana", "comenta", "comparte", "like"]
    n_cta = sum(1 for p in cta_triple if p in texto_lower)
    if n_cta >= 4:
        ok(f"CTA triple completo ({n_cta}/5 elementos)")
    elif n_cta >= 2:
        warn(f"CTA incompleto ({n_cta}/5) — Arco 7 pide CTA de 5 capas en F7")
        advertencias += 1
    else:
        error("CTA triple ausente en F7")
        errores += 1

    # Arco 7 usa narrador omnisciente — atribución más laxa (warning, no error)
    print("\n10. ATRIBUCIÓN / FUENTES (estilo omnisciente):")
    texto_lower_a7 = texto.lower()
    attr_a7 = ["según", "se estima", "se calcula", "se informó", "trascendió",
               "fuentes", "medios", "reportes", "datos", "registros", "archivos",
               "documentos", "confirmó", "reveló", "admitió", "reconoció",
               "declaró", "afirmó", "señaló"]
    n_a7 = sum(texto_lower_a7.count(a) for a in attr_a7)
    if n_a7 >= 5:
        ok(f"{n_a7} referencias a fuentes/atribución")
    elif n_a7 >= 2:
        warn(f"Solo {n_a7} referencias a fuentes — narrador omnisciente es válido pero revisar")
        advertencias += 1
    else:
        warn(f"Sin atribución explícita — verificar que las cifras sean verificables")
        advertencias += 1
    errores, advertencias = check_reanzuelos(texto, errores, advertencias, 11)
    errores, advertencias = check_datos_numericos(texto, errores, advertencias, 12)
    errores, advertencias = check_limpieza(texto, errores, advertencias)
    errores, advertencias = check_vivo_o_muerto(texto, nombre, errores, advertencias, 14)

    return errores, advertencias


# ─────────────────────────────────────────────────────────────────────────────
# DESPACHO PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

ARCO_NOMBRES = {
    1: "Riqueza / Lujo",
    2: "La Mujer Que Controló la Versión",
    3: "PVA / Porque Vive Así",
    4: "Detrás de Cámaras",
    5: "Tragedia / Crisis Médica",
    6: "Traición / Drama Doméstico",
    7: "Legado / Épica Biográfica",
}

VALIDADORES = {
    1: validar_arco1,
    2: validar_arco2,
    3: validar_arco3,
    4: validar_arco4,
    5: validar_arco5,
    6: validar_arco6,
    7: validar_arco7,
}

def main():
    parser = argparse.ArgumentParser(
        description="Validador unificado de guiones — todos los arcos narrativos"
    )
    parser.add_argument("carpeta", help="Ruta a la carpeta del personaje (ej: riqueza/keanu_reeves/)")
    parser.add_argument("--arco", "-a", type=int, required=True, choices=range(1, 8),
                        help="Número de arco narrativo (1–7)")
    args = parser.parse_args()

    carpeta = pathlib.Path(args.carpeta)
    nombre  = carpeta.name
    txt     = carpeta / f"{nombre}.txt"

    if not txt.exists():
        print(f"{ROJO}ERROR: No encontré {txt}{RESET}")
        sys.exit(1)

    texto = txt.read_text(encoding="utf-8")

    arco_nombre = ARCO_NOMBRES[args.arco]
    print(f"\n{'='*62}")
    print(f"  {AZUL}VALIDACIÓN — {nombre.upper()}{RESET}")
    print(f"  Arco {args.arco}: {arco_nombre}")
    print(f"{'='*62}\n")

    fn_validar = VALIDADORES[args.arco]
    errores, advertencias = fn_validar(texto, nombre)

    print(f"\n{'='*62}")
    if errores == 0 and advertencias == 0:
        print(f"  {VERDE}✓ GUION APROBADO — listo para TTS{RESET}")
    elif errores == 0:
        print(f"  {AMARILLO}⚠ APROBADO CON {advertencias} ADVERTENCIA(S){RESET}")
        print(f"  Revisar advertencias antes de TTS")
    else:
        print(f"  {ROJO}✗ RECHAZADO — {errores} error(es), {advertencias} advertencia(s){RESET}")
        print(f"  Corregir antes de TTS para no gastar créditos")
    print(f"{'='*62}\n")

    return errores

if __name__ == "__main__":
    errores = main()
    sys.exit(0 if errores == 0 else 1)

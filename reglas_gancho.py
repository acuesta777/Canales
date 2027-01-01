"""reglas_gancho.py — UNA tabla central: cada arco declara cómo abre y cada forma de abrir tiene su regla y su verificador.
  ARCO_TIPO: arco → forma de gancho.   TIPOS: forma → regla para el escritor y verificador del semáforo.
Un arco que no está en ARCO_TIPO NO recibe ninguna regla inventada: el semáforo avisa «sin regla de gancho» para que se decida UNA vez.
Para dar de alta otro arco: ponlo en ARCO_TIPO (con una forma que ya exista, o crea la forma nueva en TIPOS)."""
import re

# Promesas afirmativas = lo que hacen los canales de referencia (Hijos del Poder y José Hernández, medido en 16 videos):
# 3 o 4 promesas «vas a ver / oír / entender» con un dato concreto, y el puente «para entender X, hay que volver a [fecha, lugar]».
PROMETE = r"(vas a (ver|o[ií]r|leer|escuchar|entender|descubrir|conocer|saber)|te (vamos|voy) a (contar|revelar|mostrar|decir)|ver[aá]s|o[ií]r[aá]s|escuchar[aá]s|conocer[aá]s|sabr[aá]s|entender[aá]s|descubrir[aá]s)"
PUENTE = r"(para entender[^.]{0,220}(volver|regresar|retroceder|remontar)|hay que (volver|regresar|retroceder) a)"
CIERRE = r"(abajo|comentarios|escr[ií]be|cu[eé]ntame|cu[eé]ntaselo|d[ií]me|m[aá]nd[aá](le|selo|sela)|comp[aá]rte(lo|la)|env[ií]a(le|selo)|\bsi t[úu] (tambi[eé]n )?|\bsi (en tu casa|alguna vez|conoces|est[aá]s oyendo)|acu[eé]rdate|abr[aá]zal[oa]|p[ií]dele|ded[ií]cale|esta noche|antes de dormir)"

TIPOS = {
    "promesas_afirmativas": {"nombre": "promesas afirmativas + puente",
        "regla": None},       # su texto vive en escritor_guion.gancho()
    "preguntas_numeradas": {"nombre": "cuatro preguntas numeradas", "regla": None},       # su texto vive en escritor_guion.gancho()
    "lista_rafaga": {"nombre": "lista de propiedades en ráfaga",
                     "regla": "El gancho lista propiedades en ráfaga, cada una con nombre + ciudad + precio (estilo Raphael), y sembrando la tragedia sin revelarla antes del B7."},
    "crisis_presente": {"nombre": "crisis del presente",
                        "regla": "El gancho abre SIEMPRE en la crisis del PRESENTE (edad + situación límite + dato concreto + secreto prometido), nunca en el pasado glorioso."},
    "momento_fallecimiento": {"nombre": "momento del fallecimiento",
                              "regla": "El gancho ancla al momento exacto del fallecimiento conocido (fecha y, si se sabe, hora), con una frase que despierte la pregunta del video."},
    "escena_operativo": {"nombre": "escena del operativo", "regla": "El gancho abre con la escena más dramática del operativo (puerta, arresto) o la perspectiva de alguien afectado."},
    "tres_cosas": {"nombre": "resumen en una frase de 3 cosas", "regla": "El gancho resume en una frase 3 cosas concretas que se van a ver, dice quién es y cierra con una frase que enganche."},
    "pregunta_explicaciones": {"nombre": "testigo, pregunta y explicaciones",
                               "regla": "El gancho abre con un testigo real (alguien que estuvo cerca de la decisión, con su nombre) en una escena con fecha y lugar donde ve la conducta que nadie entiende. Nunca se inventa un testigo. Dice qué no encaja, hace la pregunta del título (¿Por qué…?) y enseguida propone de dos a cuatro explicaciones posibles, sin resolverlas. Cierra con el puente «para entender…, hay que volver a [fecha, lugar]». Todo dentro del primer 5 % del guion."},
}
ARCO_TIPO = {"2": "promesas_afirmativas", "5": "momento_fallecimiento", "7": "crisis_presente", "8": "escena_operativo", "10": "lista_rafaga", "11": "tres_cosas", "14": "pregunta_explicaciones"}


def tipo(arco):
    n = str(arco or "").split(" ")[0]
    try:
        import arcos_fichas
        t = arcos_fichas.tipo_gancho(n)       # lo que decidió la pestaña «Validar arco» (con tu OK) manda sobre la tabla
        if t in TIPOS:
            return t
    except Exception:
        pass
    return ARCO_TIPO.get(n)


def usa(arco):
    return tipo(arco) == "preguntas_numeradas"


def afirmativas(arco):
    return tipo(arco) == "promesas_afirmativas"


def cierre_fila(arco, guion):
    """Fila extra del semáforo: el cierre de los guiones con promesas afirmativas invita a comentar o compartir (no pide like ni suscripción)."""
    if tipo(arco) == "pregunta_explicaciones":      # arco 14: la pregunta vuelve, se responde y se le pregunta al público
        fin, cola = guion[-max(1800, len(guion) * 15 // 100):], guion[-1300:]
        vuelve = bool(re.search(r"¿[^?]*por qu[eé]\b", fin, re.I))
        publico = bool(re.search(r"¿[^?]+\?", cola)) and bool(re.search(r"\b(t[úu]|usted|ustedes|tu|su lugar|habr[ií]as|hubieras|comentarios|cu[eé]ntame|escr[ií]be\w*)\b", cola, re.I))
        rinde = re.search(r"(nunca|jam[aá]s) (?:lo )?(?:sabremos|vamos a saber)|no tiene respuesta|quedar[aá] sin respuesta", fin, re.I)
        return ("✅" if vuelve and publico and not rinde else "❌",
                f"Cierre (pregunta y respuesta): vuelve la pregunta «¿Por qué…?» {'sí' if vuelve else 'NO'}, pregunta a quien escucha {'sí' if publico else 'NO'}" + (f", y se rinde con «{rinde.group(0)}»: el arco siempre responde" if rinde else ""))
    if not afirmativas(arco):
        return None
    ok = bool(re.search(CIERRE, guion[-900:], re.I))
    return ("✅" if ok else "❌", "Cierre: termina hablándole a quien escucha para que haga algo hoy («si tú también…, cuéntaselo/abrázala hoy», comentar o compartir), sin pedir like ni suscripción")


def regla(arco):
    t = tipo(arco)
    return (TIPOS.get(t) or {}).get("regla") or ""


def verificar(arco, guion):
    """Fila para el semáforo (emoji, texto) según la forma de gancho del arco; None si no hay arco."""
    if not str(arco or "").strip():
        return None
    t = tipo(arco)
    if t is None:
        return ("⚠️", f"Aviso (no bloquea): el arco {str(arco).split(' ')[0]} no tiene regla de gancho en reglas_gancho.py; decide una vez cómo abre y se aplica solo")
    nombre = TIPOS[t]["nombre"]
    if t == "promesas_afirmativas":
        n = len(re.findall(PROMETE, guion[:5000], re.I))
        puente = bool(re.search(PUENTE, guion[:9000], re.I))
        return ("✅" if n >= 3 and puente else "❌",
                f"Gancho ({nombre}): {n} promesas «vas a ver/oír/entender…» en los primeros 5.000 caracteres (mín. 3) y puente «para entender…, hay que volver a…» {'sí' if puente else 'NO'}")
    if t == "preguntas_numeradas":
        num = re.findall(r"(?im)^(?:\[\w+\]\s*)?n[úu]mero (?:uno|dos|tres|cuatro):\s*¿[^?\n]+\?", guion[:6000])
        exp = re.findall(r"(?im)^\[confusion\]\s*n[úu]mero (?:uno|dos|tres|cuatro):\s*¿", guion[:6000])
        return ("✅" if len(num) >= 4 and len(exp) >= 4 else "❌", f"Gancho ({nombre}): {len(num)} de 4 preguntas «Número uno: ¿…?», {len(exp)} con [confusion]")
    if t == "pregunta_explicaciones":
        ini = guion[:max(2500, len(guion) * 7 // 100)]
        pq, n, puente = bool(re.search(r"¿[^?]*por qu[eé]\b", ini, re.I)), len(re.findall(r"¿[^?]+\?", ini)), bool(re.search(PUENTE, ini, re.I))
        return ("✅" if pq and n >= 3 and puente else "❌",
                f"Gancho ({nombre}): pregunta «¿Por qué…?» {'sí' if pq else 'NO'}, {n} preguntas al inicio (mín. 3: la del título y dos explicaciones) y puente «para entender…, hay que volver a…» {'sí' if puente else 'NO'}")
    if t == "lista_rafaga":
        n = len(re.findall(r"millones", guion[:1200], re.I))
        return ("✅" if n >= 3 else "❌", f"Gancho ({nombre}): {n} precios en los primeros 1.200 caracteres (mín. 3)")
    return ("ℹ️", f"Gancho ({nombre}): lo define el archivo del arco; sin verificador automático")

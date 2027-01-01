"""reglas_triggers.py — UNA tabla central: cada arco declara SUS triggers y cuáles de ellos van a Flow.
  VALIDOS[arco] : triggers que ese arco puede usar (lo que antes tenía cada generar_timeline_*.py por su lado).
  FLOW[arco]    : de esos, los que van con imagen de Flow = escenas MUY ESPECÍFICAS que no se encuentran en la web.
Todo trigger válido que NO esté en FLOW[arco] no lleva Flow: su hueco lo cubren clips de YT, imágenes reales buscadas, fotos y planos.
REGLA: los triggers de Flow de cada arco los decide el USUARIO. Al crear un arco (o tocar su primer video) se le PREGUNTA cuáles son;
nunca se copian de otro arco y se dejan así. Un arco entra en CONFIRMADOS solo cuando el usuario dijo cuáles; mientras tanto la tabla es
provisional y cada corrida lo avisa en voz alta.
Para cambiar qué va a Flow: edita FLOW, nada más. cerrar_timeline.cerrar() lo aplica a todos los arcos que pasan por él."""

_RIQUEZA = "money property place possessions poverty romance funeral illness hospital press cinema radio concert accident document interior".split()
_MEDICO = "hospital ambulance icu waiting_room medical_equipment rehabilitation exit_hospital past_scene family_reunion".split()

VALIDOS = {
    "riqueza": _RIQUEZA,
    "3": "money property place possessions poverty funeral illness hospital press cinema radio concert accident".split(),
    "5": _MEDICO + "place poverty romance funeral press interior document".split(),
    "6": "home_exterior living_room bedroom kitchen garden car_interior night_city office wealth poverty discovery document loneliness".split(),
    "8": "raid arrest pursuit place house_interior crime_scene hidden_money document evidence coffin funeral mourning witness accused press interior night_operation".split(),
    "10": _RIQUEZA + _MEDICO,
}
VALIDOS["2"] = VALIDOS["riqueza"]
VALIDOS["4"] = VALIDOS["3"]
VALIDOS["9"] = VALIDOS["riqueza"]

# Flow = escenas específicas difíciles de hallar. Lo demás (lugares, prensa, radio, cine, conciertos, dinero, documentos…) va con material real.
FLOW = {
    "riqueza": "funeral accident hospital illness poverty interior".split(),
    "3": "funeral accident hospital illness poverty".split(),
    "5": _MEDICO + "funeral poverty".split(),
    "6": "bedroom kitchen living_room garden car_interior discovery loneliness night_city".split(),
    "8": "raid arrest pursuit crime_scene coffin mourning night_operation".split(),
    "10": "funeral accident hospital illness poverty interior ambulance icu rehabilitation".split(),
}
FLOW["2"] = "funeral accident hospital illness poverty".split()      # lo dijo el usuario (2026-12-29)
FLOW["4"] = FLOW["3"]
FLOW["9"] = FLOW["riqueza"]

# Arco 14 «¿Por qué lo hizo?»: los cuatro tipos que aprobó el usuario (2026-12-31). Nunca personas, accidentes ni funerales.
VALIDOS["14"] = "objeto_recordado interior_vacio carta_telefono ambiente_epoca".split()
FLOW["14"] = list(VALIDOS["14"])

# Qué significa cada trigger nuevo, para la IA que etiqueta los tramos (los de una palabra conocida se explican solos)
EXPLICA = {
    "objeto_recordado": "el tramo nombra un objeto concreto: una silla de ruedas, una maleta, unas gafas, un sombrero, un vaso; muestra SOLO ese objeto",
    "interior_vacio": "el tramo ocurre en un cuarto o recinto cerrado: habitación, pasillo, camerino, oficina, salón de fiesta; muéstralo VACÍO, de su época",
    "carta_telefono": "el tramo habla de una carta, un telegrama, un sobre, un contrato, un guion o una llamada; muestra el papel de lejos, sin texto que se lea, o el teléfono",
    "ambiente_epoca": "el tramo describe con palabras el clima, la noche o una calle, puerto, estación o carretera SIN nombre propio; muéstralo vacío, de su época",
}


CONFIRMADOS = {"2", "14"}      # arcos cuyos triggers de Flow ya dijo el usuario (el resto de la tabla es provisional)

# Flow = COSAS, nunca personas: si el prompt trae gente, ese segmento va con imagen real
PERSONAS = r"\b(person|people|man|men|woman|women|boy|girl|child|children|figure|figures|silhouette|silhouettes|mourners?|crowd|doctors?|nurses?|patients?|hands?|couple|family|singer|actor|actress|worker|workers|persona|gente|hombre|mujer)\b"


def _clave(arco):
    n = str(arco or "").split(" ")[0].strip()
    return n if n in FLOW else "riqueza"


def validos(arco):
    return set(VALIDOS[_clave(arco)])


def flow(arco):
    return set(FLOW[_clave(arco)])


def solo_flow_especifico(segmentos, arco):
    """Quita el Flow de los segmentos cuyo trigger no es de escena específica; su hueco lo cubre material real."""
    n = str(arco or "").split(" ")[0].strip()
    if n not in CONFIRMADOS:
        print(f"  ⛔ arco {n or '?'}: SUS triggers de Flow NO están confirmados por el usuario (uso provisionales: {', '.join(sorted(flow(arco)))}). "
              "PREGUNTA cuáles disparan Flow en este arco y ponlo en CONFIRMADOS de reglas_triggers.py.")
    import re
    permitidos, fuera, con_gente = flow(arco), [], 0
    out = []
    for s in segmentos:
        if s.get("source") == "flow" and str(s.get("trigger_type", "")).lower() not in permitidos:
            fuera.append(s)
            continue
        if s.get("source") == "flow" and re.search(PERSONAS, re.sub(r"no faces visible", "", str(s.get("ia_prompt", ""))), re.I):
            fuera.append(s); con_gente += 1      # el prompt trae personas: Flow solo hace cosas
            continue
        out.append(s)
    if con_gente:
        print(f"  {con_gente} Flow traían personas en el prompt: pasan a imagen real (Flow es solo para cosas)")
    if fuera:
        from collections import Counter
        print(f"  Flow solo para escenas específicas: {len(out) and sum(1 for s in out if s.get('source') == 'flow')} se quedan; "
              f"{len(fuera)} pasan a material real ({', '.join(f'{k} {v}' for k, v in Counter(str(s.get('trigger_type')) for s in fuera).most_common())})")
    return out

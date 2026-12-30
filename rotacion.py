"""Frases y rótulos que antes eran fijos: cada video de un canal toma los siguientes, para que no suene a plantilla."""
import json
import pathlib

from nombres import limpio

ARCHIVO = pathlib.Path(__file__).parent / "config" / "rotacion.json"

# los re-anzuelos salen de la lista que reconoce el validador
ANZUELOS = ["pero hay algo", "presta atención", "lo que casi nadie sabe", "pero antes de", "ya llegaremos", "aquí es donde",
            "como veremos más adelante", "da un giro", "pero lo que nadie esperaba", "lo que descubrió después", "pero lo verdaderamente", "en un momento te"]
OPINION = ["Y aquí quiero dar mi opinión.", "Déjame decirte lo que yo veo.", "Te voy a ser sincero con esto.", "Yo, escuchando todo esto, me quedo con una cosa."]
CLIP = ["Escúchalo con sus propias palabras", "Así lo contó delante de las cámaras", "Y no lo digo yo, escucha", "Mira cómo lo dijo"]
ROTULO = ["HABLA SU {}", "SU {} LO CUENTA", "EN VOZ DE SU {}", "LO DICE SU {}"]
COLOR = ["#8b3df0", "#c0392b", "#1f6f50", "#1d4f91"]


def turno(canal, personaje):
    """Número de este video dentro de su canal (el mismo si se vuelve a pedir)."""
    datos = json.loads(ARCHIVO.read_text(encoding="utf-8")) if ARCHIVO.exists() else {}
    lista = datos.setdefault(limpio(canal or ""), [])
    yo = limpio(personaje or "")
    if yo not in lista:
        lista.append(yo)
        ARCHIVO.parent.mkdir(exist_ok=True)
        ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return lista.index(yo)


def toca(lista, canal, personaje):
    return lista[turno(canal, personaje) % len(lista)]


def anzuelos(canal, personaje, n=5):
    i = turno(canal, personaje) * n
    return [ANZUELOS[(i + k) % len(ANZUELOS)] for k in range(n)]

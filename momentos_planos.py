#!/usr/bin/env python3
"""TABLA: qué estilo de plano animado encaja con qué MOMENTO del guion (PROPUESTA, el usuario la corrige).

La IA (timeline_etiquetar.py) solo dice el `momento` de cada tramo; el código elige un estilo de su lista que no se haya usado en el video.
Los nombres son los del Atlas (agregar_planos / planos_nuevos). Un momento que no esté aquí = no lleva plano (queda clip de YT).
Periódico, mapas, Año Gigante, Plano Técnico, Topográfico y Collage salen por lo que dice la frase: disparadores.py.
"""
MOMENTOS = {
    "viaje":       ("Se va, se muda o viaja de un lugar a otro",          ["Recorrido en Mapa", "Mapa de Transporte"]),
    "monto":       ("Una cifra de dinero, fortuna, precio, deuda",         ["Año Gigante", "Gráfico Editorial", "Terminal de Fósforo", "Etiqueta de Color"]),
    "fecha":       ("Una fecha o una época concreta",                      ["Cuaderno con Birome", "Carta Estelar"]),
    "cita":        ("Alguien dijo una frase textual",                      ["Linograbado", "Pared de Post-its", "Tipografía Cinética", "Tinta Sumi-e"]),
    "lista":       ("Una lista de cosas o pasos (tres razones, cuatro…)",  ["Clase en Pizarrón", "Afiche Bauhaus", "Ciencia Vectorial"]),
    "comparacion": ("Dos versiones o dos personas enfrentadas",            ["Comparación", "Cine Negro"]),
    "secreto":     ("Misterio, duda, algo oculto o una prueba que falta",  ["Cine Negro", "Cámara Térmica", "Agujero Negro", "Teatro de Sombras"]),
    "giro":        ("Un golpe dramático: muerte, traición, escándalo",     ["Página de Manga", "Arcade Vectorial", "Cartel de Neón", "Afiche Psicodélico"]),
    "pregunta":    ("Una pregunta abierta al espectador",                  ["Brillo Tech", "Synthwave", "Campo de Flujo"]),
}


def estilos_de(momento):
    return MOMENTOS.get(momento, ("", []))[1]

"""Receta de movimiento de cada plano: se añade al prompt base del Atlas.
Cada lista gira por turno, así dos planos seguidos nunca entran, mueven la cámara ni revelan igual."""
import zlib

ENTRADAS = ("desde la DERECHA hacia el centro", "desde la IZQUIERDA hacia el centro", "desde ABAJO subiendo",
            "desde ARRIBA cayendo con rebote", "desde el FONDO, creciendo de pequeño a grande")
CAMARAS = ("acercamiento lento", "alejamiento que descubre la escena", "paneo de izquierda a derecha", "paneo de derecha a izquierda",
           "subida vertical (tilt)", "leve giro de la cámara mientras avanza", "golpe de zoom seco en el dato clave", "órbita con perspectiva 3D")
REVELADOS = ("palabra por palabra", "trazos que se dibujan solos", "una máscara que barre la pantalla", "piezas sueltas que se arman",
             "zoom que nace en un detalle y abre al conjunto", "capas que se apilan una sobre otra")
COMPOSICIONES = ("motivo grande a la izquierda y texto a la derecha", "motivo grande a la derecha y texto a la izquierda",
                 "todo centrado con el texto abajo", "pantalla partida en diagonal", "texto gigante arriba y motivo debajo",
                 "texto abajo a la izquierda y motivo que sangra por arriba", "rejilla de tres bloques")


def receta(video, n):
    """n = número de orden del plano dentro del video (0, 1, 2…). Cada video arranca en otro punto."""
    base = zlib.crc32(video.encode())
    turno = lambda lista: lista[(base + n) % len(lista)]
    return ("\n\nMOVIMIENTO OBLIGATORIO DE ESTE PLANO (manda sobre lo que diga el estilo; conserva del estilo solo su look):\n"
            f"- Los elementos principales entran {turno(ENTRADAS)}.\n- Cámara: {turno(CAMARAS)}.\n"
            f"- La información aparece con {turno(REVELADOS)}.\n- Composición: {turno(COMPOSICIONES)}.\n")

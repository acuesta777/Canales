"""Lo que NO es noticia aunque nombre un medio (usuario, 2027-01-01): la respuesta de alguien o su versión de los hechos.
Regla única para todos los videos: la usan disparadores.py, agregar_planos.py, timeline_nuevo.py y timeline_planos.py antes de poner un Diario Antiguo."""
import re

_NO = (r"\b(?:seg[úu]n|en) (?:su|la) (?:propia )?versi[óo]n|\bseg[úu]n (?:él|ella|ellos|ellas)\b"      # la versión de alguien
       r"|(?<!en )\b(?:respuesta|contestaci[óo]n|respondi[óo]|respondieron|contest[óo]|contestaron|le preguntaron)\b"                                # una respuesta
       r"|\bno (?:hablo|voy a hablar|quiero hablar|comento|tengo nada que decir)\b|\bsin comentarios\b")


def no_es_noticia(texto):
    return bool(re.search(_NO, texto or "", re.I))

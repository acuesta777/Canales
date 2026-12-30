"""La carpeta de un video lleva el código y el nombre del canal (maradona_c1008_tras_la_verdad); para mostrarlo o buscarlo se quitan."""
import json
import pathlib
import re
import unicodedata

RESERVADAS = {"config", "logs", "assets", "memory", "pruebas", "radar", "referencias", "voces", "series", "ideas", "atlas_prompts", "atlas_templates", "musica", "musica_banco"}


def limpio(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", t).strip("_")


def sin_codigo(nombre):
    return re.sub(r"_c\d{4}(_(?!(?:v\d+|arco\d+|integrado)(?:_|$))[a-z0-9]+)*", "", nombre)


def nicho(carpeta):
    """Tipo de video (riqueza, futbol…). La carpeta de arriba es el canal, así que manda metadata.json; los videos viejos caen en su carpeta."""
    c = pathlib.Path(carpeta).resolve()
    try:
        return json.loads((c / "metadata.json").read_text(encoding="utf-8")).get("nicho") or c.parent.name
    except (OSError, ValueError, AttributeError):
        return c.parent.name


def carpeta_canal(canal):
    """«Tras la verdad» → tras_la_verdad. No puede pisar una carpeta del programa."""
    t = limpio(canal)
    return f"{t}_canal" if t in RESERVADAS else t

"""Casillas del panel: "intro" (arco 8) y "opinion" (mi opinión al final). Encendidas salvo que metadata.json diga false."""
import json, pathlib


def puesta(carpeta, clave):
    m = pathlib.Path(carpeta) / "metadata.json"
    return not (m.exists() and json.loads(m.read_text(encoding="utf-8")).get(clave) is False)

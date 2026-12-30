"""Voces de «Crear video»: las 6 voces clonadas en ai33 y la fija de cada canal (_config/voces_canales.json)."""
import json, pathlib

from flask import abort, send_from_directory

RAIZ = pathlib.Path(__file__).resolve().parent
VOCES = {f"4.{i}": f"clone_{n}" for i, n in enumerate((2771983, 2771986, 2771988, 2771989, 2771990, 2771991), 1)}
MUESTRAS = RAIZ / "voces"


def asignadas():
    f = RAIZ / "_config" / "voces_canales.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def con_clave():
    return any(pathlib.Path.home().glob(".ai33*key*"))     # solo se mira que exista, no se lee


def muestra(nombre):
    archivo = next(MUESTRAS.glob(f"Voice {nombre} - *.mp3"), None) if nombre in VOCES else None
    if not archivo:
        abort(404)
    return send_from_directory(MUESTRAS, archivo.name)

#!/usr/bin/env python3
"""fotos_personaje.py — Trae las fotos del personaje a <carpeta>/fotos_protagonista/ (se COPIAN, el original no se toca).
Busca la carpeta del personaje en ~/Downloads/Varios/personajes/ por nombre (sin tildes ni mayúsculas); también acepta
"fotos_dir" en metadata.json. Si la carpeta del video ya tiene fotos, no hace nada.  Uso: python3 fotos_personaje.py <carpeta>"""
import json, pathlib, re, shutil, sys, unicodedata

EXTS = (".jpg", ".jpeg", ".png", ".webp", ".avif")
BASE = pathlib.Path.home() / "Downloads" / "Varios" / "personajes"


def _norm(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def hay(carpeta):
    d = pathlib.Path(carpeta) / "fotos_protagonista"
    return d.is_dir() and any(f.suffix.lower() in EXTS for f in d.iterdir())


def _nombre(carpeta, m):
    return _norm(m.get("personaje") or re.sub(r"(_v\d+|_integrado|_arco\d+|_c\d{4}\w*)+$", "", carpeta.name).replace("_", " "))


def dudosa(carpeta):
    """La carpeta de donde saldrán las fotos si solo se parece en parte al personaje («maria» para María Félix); None si es exacta o ya hay fotos."""
    carpeta = pathlib.Path(carpeta)
    if hay(carpeta) or not (o := origen(carpeta)):
        return None
    m = json.loads((carpeta / "metadata.json").read_text(encoding="utf-8")) if (carpeta / "metadata.json").exists() else {}
    return None if m.get("fotos_dir") or _norm(o.name) == _nombre(carpeta, m) else o


def origen(carpeta):
    carpeta = pathlib.Path(carpeta)
    m = json.loads((carpeta / "metadata.json").read_text(encoding="utf-8")) if (carpeta / "metadata.json").exists() else {}
    if m.get("fotos_dir") and pathlib.Path(m["fotos_dir"]).is_dir():
        return pathlib.Path(m["fotos_dir"])
    nombre = _nombre(carpeta, m)
    if not nombre or not BASE.is_dir():
        return None
    carpetas = [d for d in BASE.iterdir() if d.is_dir()]
    for d in carpetas:                       # nombre igual
        if _norm(d.name) == nombre:
            return d
    for d in carpetas:                       # la carpeta tiene el nombre completo dentro, o al revés
        n = _norm(d.name)
        if len(n) > 4 and (f" {n} " in f" {nombre} " or f" {nombre} " in f" {n} "):      # palabras enteras: «prueba» no es «pruebasem»
            return d
    return None


def traer_fotos(carpeta, log=print):
    """Copia las fotos del personaje a fotos_protagonista/. Devuelve cuántas hay en la carpeta del video."""
    carpeta = pathlib.Path(carpeta)
    if hay(carpeta):
        return len([f for f in (carpeta / "fotos_protagonista").iterdir() if f.suffix.lower() in EXTS])
    o = origen(carpeta)
    if not o:
        return 0
    destino = carpeta / "fotos_protagonista"
    destino.mkdir(exist_ok=True)
    n = 0
    for f in sorted(o.iterdir()):
        if f.is_file() and f.suffix.lower() in EXTS:
            shutil.copy2(f, destino / f.name)
            n += 1
    log(f"Fotos del personaje: {n} copiadas de {o} a {destino}")
    return n


if __name__ == "__main__":
    c = pathlib.Path(sys.argv[1]).resolve()
    if "--ver" in sys.argv:
        print("origen:", origen(c), "| ya hay en el video:", hay(c))
    else:
        print(traer_fotos(c), "fotos")

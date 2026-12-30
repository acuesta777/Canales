#!/usr/bin/env python3
"""Qué estructura narrativa toca, para no repetir. Lee la tabla «Clave | Estructura | Bloques» del archivo del arco.
  python3 rotar_estructura.py 12                 → la que toca (la menos usada recientemente)
  python3 rotar_estructura.py 12 --usar viaje    → la anota como usada"""
import json, pathlib, re, sys

ARCOS = pathlib.Path.home() / ".claude/skills/pipeline/arcos"
HECHAS = pathlib.Path(__file__).resolve().parent / "_config" / "estructuras_rotacion.json"


def tabla(arco):
    t = (ARCOS / f"arco_{arco}.md").read_text(encoding="utf-8")
    return {m[1]: (m[2].strip(), m[3].strip()) for m in re.finditer(r"(?m)^\| (\w+) \| ([^|]+)\| ([^|]+→[^|]+)\|", t)}


def leer():
    return json.loads(HECHAS.read_text(encoding="utf-8")) if HECHAS.exists() else {}


def siguiente(arco):
    usadas = leer().get(arco, [])
    ultima = lambda k: max((i for i, x in enumerate(usadas) if x == k), default=-1)
    return min(tabla(arco), key=ultima)          # empate: el orden de la tabla


if __name__ == "__main__":
    arco = sys.argv[1]
    t = tabla(arco)
    if not t:
        sys.exit(f"El arco {arco} no tiene tabla de estructuras")
    if "--usar" in sys.argv:
        k = sys.argv[sys.argv.index("--usar") + 1]
        if k not in t:
            sys.exit(f"Clave desconocida: {k}. Hay: {', '.join(t)}")
        d = leer(); d.setdefault(arco, []).append(k)
        HECHAS.parent.mkdir(exist_ok=True)
        HECHAS.write_text(json.dumps(d, indent=1), encoding="utf-8")
        print("Anotada:", t[k][0])
    else:
        k = siguiente(arco)
        print(f"Toca: {k} — {t[k][0]}\n{t[k][1]}")

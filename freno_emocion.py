#!/usr/bin/env python3
"""Freno de emoción: no dejar que un canal viva de tragedia, traición y escándalo.

Uso: python3 freno_emocion.py --canal riqueza --arco 10 [--canal-yt NombreCanal] [--titulo "..."]
Sale con 0 si se puede seguir y con 1 si está bloqueado. Solo lee el historial.
"""
import argparse, json, pathlib, re, sys, unicodedata

HISTORIAL = pathlib.Path.home() / ".claude/historial_pipeline/_historial.json"
VENTANA = 10          # últimos videos, contando el nuevo
MAX_SENSIBLES = 4     # de esos 10
MAX_SEGUIDOS = 2      # sensibles seguidos

# Tono de cada arco. Los que no están son neutros (riqueza, mujer, porqué vive así, elenco, legado, dinastía).
TONO_ARCO = {"5": "tragedia", "6": "traición", "8": "escándalo", "10": "tragedia"}
ARCOS_NEUTROS = {"1", "2", "3", "4", "7", "9", "14"}      # decididos; un arco nuevo va aquí o en TONO_ARCO (lo revisa checklist_arco.py)
NEUTROS = "1 Riqueza, 2 La Mujer, 3 Porque Vive Así, 4 Detrás de Cámaras, 7 Legado, 9 Dinastía, 14 ¿Por qué lo hizo?"
# Un título puede volver sensible un arco neutro.
PALABRAS = r"muri|\bmori(?:a|r)|muerte|falleci|funeral|tragedia|enferm|hospital|cancer|arrest|captur|preso|carcel|allan|traicion|infiel|escandal|denunci|abuso"


def sin_tildes(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--canal", required=True)
    ap.add_argument("--canal-yt", dest="canal_yt")
    ap.add_argument("--arco", required=True)
    ap.add_argument("--titulo", default="")
    a = ap.parse_args()

    import historial
    videos = historial.con_los_de_la_app(json.loads(HISTORIAL.read_text(encoding="utf-8"))) if HISTORIAL.exists() else []
    del_nicho = [v for v in videos if v.get("canal") == a.canal or v.get("canal_yt") == a.canal_yt and a.canal_yt]
    propios = [v for v in del_nicho if a.canal_yt and v.get("canal_yt") == a.canal_yt]
    usados = propios if len(propios) >= 5 else del_nicho
    # Un mismo video registrado dos veces cuenta una sola vez
    unicos = {(v.get("fecha"), v.get("personaje"), v.get("arco"), v.get("version")): v for v in usados}
    previos = sorted(unicos.values(), key=lambda v: str(v.get("fecha")))[-(VENTANA - 1):]

    tono = TONO_ARCO.get(str(a.arco))
    if not tono and re.search(PALABRAS, sin_tildes(a.titulo)):
        tono = "sensible por el título"

    tonos = [TONO_ARCO.get(str(v.get("arco"))) for v in previos]
    sensibles = sum(bool(t) for t in tonos)
    seguidos = 0
    for t in reversed(tonos):
        if not t:
            break
        seguidos += 1

    base = f"canal {a.canal_yt}" if usados is propios and a.canal_yt else f"nicho {a.canal} (mezcla canales)"
    print(f"Freno de emoción — {base}: {sensibles} sensibles en los últimos {len(previos)}, {seguidos} seguidos.")
    if len(previos) < 5:
        print("⚠ Hay poco historial: el freno todavía no es confiable.")
    if not tono:
        print("✅ Tema neutro: se puede seguir.")
        return 0
    motivos = []
    if sensibles + 1 > MAX_SENSIBLES:
        motivos.append(f"serían {sensibles + 1} sensibles de {len(previos) + 1} (máximo {MAX_SENSIBLES} de {VENTANA})")
    if seguidos + 1 > MAX_SEGUIDOS:
        motivos.append(f"serían {seguidos + 1} sensibles seguidos (máximo {MAX_SEGUIDOS})")
    if motivos:
        print(f"⛔ BLOQUEADO ({tono}): " + "; ".join(motivos))
        print(f"   Arcos neutros disponibles: {NEUTROS}")
        return 1
    print(f"✅ Tema {tono}: todavía hay margen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Base de temas ganadores: de los títulos de un canal saca qué pleitos interesan y cómo buscarlos para cualquier personaje.
  python3 base_angulos.py <titulos.txt: vistas|título>"""
import json, pathlib, statistics, sys

import angulo_web

ARCHIVO = pathlib.Path(__file__).parent / "config" / "temas_ganadores.json"

if __name__ == "__main__":
    filas = [(int(v), t) for v, _, t in (l.strip().partition("|") for l in open(sys.argv[1], encoding="utf-8")) if v.isdigit() and t]
    r = angulo_web.claude(
        "Estos son los títulos de un canal de famosos. Agrúpalos en 10 a 16 TEMAS de conflicto reutilizables para cualquier personaje, como "
        "«pelea con sus hijos», «infidelidad», «hijo no reconocido», «odia a otros famosos». Para cada tema: «busquedas»: 3 frases como las escribiría "
        "la gente, con {nombre} (ej.: «{nombre} pelea con sus hijas»), y «numeros»: los números de TODOS los títulos de ese tema (cada título en uno solo).\n"
        'JSON: {"temas": [{"tema": "...", "busquedas": ["..."], "numeros": [1]}]}\n\n' + "\n".join(f"{i}. {t}" for i, (_, t) in enumerate(filas)),
        modelo="sonnet", segundos=900)
    temas = []
    for x in r["temas"]:
        v = [filas[i] for i in x["numeros"] if 0 <= i < len(filas)]
        if v:
            temas.append({"tema": x["tema"], "busquedas": x["busquedas"], "videos": len(v), "vistas_tipicas": int(statistics.median(a for a, _ in v)),
                          "ejemplo": max(v)[1]})
    temas.sort(key=lambda t: -t["vistas_tipicas"])
    ARCHIVO.write_text(json.dumps({"titulos": len(filas), "temas": temas}, ensure_ascii=False, indent=1), encoding="utf-8")
    for t in temas:
        print(f'{t["vistas_tipicas"]:>8} | {t["videos"]:>3} | {t["tema"]} | {t["busquedas"][0]}')

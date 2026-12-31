#!/usr/bin/env python3
"""conteo_clips.py — ¿sirve buscar un clip de YT para cada frase? Lleva la cuenta por video y el total, para decidir con números si se quita.
Cada video guarda 05-montaje/conteo_clips.json: huecos, encontrados, revisados, aceptados y cuántos muestran DE VERDAD lo que dice la frase.
Uso: python3 conteo_clips.py   (tabla de todos los videos)"""
import json, pathlib

RAIZ = pathlib.Path(__file__).resolve().parent
PASO = "Clips de YT"


def anotar(carpeta, **datos):
    f = pathlib.Path(carpeta) / "05-montaje" / "conteo_clips.json"
    d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    d.update(datos)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def de_juez(juicios):
    """Cuenta los juicios de juez_vision. «de_verdad» = la imagen muestra algo concreto que dice la frase (no solo al personaje)."""
    v = list(juicios.values())
    return dict(revisados=len(v), aceptados=sum(bool(x.get("ok")) for x in v), medidos=sum("ilustra" in x for x in v),
                de_verdad=sum(bool(x.get("ok")) and x.get("ilustra") == "si" for x in v))


def de_video(carpeta):
    m = pathlib.Path(carpeta) / "05-montaje"
    try:
        d = json.loads((m / "conteo_clips.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    try:
        x = json.loads((m / "estado_armar.json").read_text(encoding="utf-8")).get("tiempos", {}).get(PASO, [])
        if len(x) > 1:
            d["segundos"] = round(x[1] - x[0])
    except (OSError, ValueError):
        pass
    return d


def _min(seg):
    return f"{int(seg) // 60}:{int(seg) % 60:02d} min"


def _pct(a, b):
    return f"{round(100 * a / b)} %" if b else "0 %"


def linea(d):
    if not d or not d.get("medidos"):
        return ""
    t = f" · tardó {_min(d['segundos'])}" + (f" ({round(d['segundos'] / d['de_verdad'])} s por cada acierto)" if d.get("de_verdad") else "") if d.get("segundos") else ""
    return (f"🎯 Clips buscados en este video: {d['de_verdad']} de {d['medidos']} van de verdad con la frase ({_pct(d['de_verdad'], d['medidos'])}) · "
            f"{d['aceptados']} aceptados · {d.get('encontrados', '?')} encontrados de {d.get('huecos', '?')} huecos{t}")


def todos():
    return {f.parent.parent.name: de_video(f.parent.parent) for f in sorted(RAIZ.glob("*/*/05-montaje/conteo_clips.json"))}


def total():
    v = [d for d in todos().values() if d and d.get("medidos")]
    if len(v) < 2:
        return ""
    s = lambda k: sum(d.get(k) or 0 for d in v)
    con = [d["segundos"] for d in v if d.get("segundos")]
    return (f"📊 Total de {len(v)} videos: {s('de_verdad')} de {s('medidos')} clips van de verdad con la frase ({_pct(s('de_verdad'), s('medidos'))})"
            + (f" · {_min(sum(con))} en total, {_min(sum(con) / len(con))} por video" if con else ""))


if __name__ == "__main__":
    for n, d in todos().items():
        print(n, "→", linea(d) or "sin medir todavía")
    print(total())

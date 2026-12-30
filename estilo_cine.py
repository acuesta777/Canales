#!/usr/bin/env python3
"""Un estilo de cine por canal (fichas de la skill prompt-cine) para las imágenes de Flow y las miniaturas.
Mismo estilo en todo el canal y distinto entre canales. No gasta créditos: solo añade texto al final de la descripción.
  python3 estilo_cine.py <carpeta>      muestra el estilo del canal (para armar la miniatura)"""
import json, pathlib, sys

RAIZ = pathlib.Path(__file__).resolve().parent
KB = pathlib.Path.home() / ".claude/skills/prompt-cine/kb"
REGISTRO = RAIZ / "_config" / "estilo_cine.json"
# referencias que sirven para biografías; la luz va redactada sin lugares, para no forzar el escenario
REFERENCIAS = (("fotografo-alex-webb", "harsh tropical sun, deep black shadows"),
               ("dp-roger-deakins", "single soft directional light"),
               ("serie-the-crown", "soft diffused window light, painterly"),
               ("pelicula-the-social-network", "warm low-key tungsten light"),
               ("pintor-edward-hopper", "hard low-angle sunlight, sharp shadows"),
               ("pelicula-there-will-be-blood", "hard natural sunlight"),
               ("dp-emmanuel-lubezki", "natural light, golden hour"),
               ("pelicula-the-godfather", "soft top light, rich shadows"))
VIEJO = ", vintage warm color, faded film look"   # la coletilla fija de antes: chocaría con el estilo del canal


def _color(ficha):
    for f in KB.glob("*.json"):
        for x in json.loads(f.read_text(encoding="utf-8")):
            if x.get("id") == ficha:
                return (x.get("color") or [{}])[0].get("en", "")
    return ""


def estilo(carpeta):
    """-> (id de la ficha, coletilla). El canal conserva el suyo; un canal nuevo toma el siguiente libre."""
    carpeta = pathlib.Path(carpeta).resolve()
    meta = carpeta / "metadata.json"
    canal = (json.loads(meta.read_text()).get("canal_yt") if meta.exists() else None) or __import__('nombres').nicho(carpeta)
    base = json.loads(REGISTRO.read_text()) if REGISTRO.exists() else {}
    if canal not in base:
        libres = [r for r, _ in REFERENCIAS if r not in base.values()]
        base[canal] = libres[0] if libres else REFERENCIAS[len(base) % len(REFERENCIAS)][0]
        REGISTRO.parent.mkdir(exist_ok=True)
        REGISTRO.write_text(json.dumps(base, ensure_ascii=False, indent=2))
    ficha = base[canal]
    return ficha, ", ".join(x for x in (dict(REFERENCIAS)[ficha], _color(ficha)) if x)


def aplicar(segments, carpeta):
    """Añade el estilo a las descripciones de Flow (una sola vez). Devuelve cuántas cambió."""
    pend = [s for s in segments if s.get("type", "flow") == "flow" and s.get("ia_prompt") and not s.get("estilo_cine")]
    if (pathlib.Path(carpeta) / "05-montaje" / "sin_estilo").exists():     # «Ninguno» en la página
        return 0
    import estilos
    clonados = estilos.de_video(carpeta)
    if not pend or (not clonados and not KB.is_dir()):
        return 0
    ficha, cola = (None, None) if clonados else estilo(carpeta)
    for i, s in enumerate(pend):
        if clonados:
            e = clonados[i % len(clonados)]
            ficha, cola = e["slug"], e["prompt_imagen"][:300]
        s["ia_prompt"] = s["ia_prompt"].replace(VIEJO, "").rstrip(" .") + ", " + cola
        s["estilo_cine"] = ficha
    return len(pend)


if __name__ == "__main__":
    print("%s: %s" % estilo(sys.argv[1]))

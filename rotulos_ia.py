#!/usr/bin/env python3
"""ROTULOS IA — texto relevante encima del clip, en el segundo EXACTO en que se menciona (pedido del usuario 2026-12-30).

Cuando el guion nombra a alguien (o a su parentesco: «las hijas de José Luis» → LILIANA Y LILIBETH), una fecha, un año o un monto,
sale un rótulo estilo «tercio inferior» (franja de claqueta + nombre + línea pequeña) abajo a la izquierda, durante unos 3,5 s.

  · La IA (Claude haiku) solo lee los tramos del guion y dice QUÉ rotular y con qué palabra exacta empieza (ancla).
  · El CÓDIGO pone el segundo: busca el ancla en los tiempos por palabra de Whisper. Nunca la IA.
  · No hay rótulo sobre planos animados ni fichas (ya traen su texto). Máximo uno cada ~9 s; nunca dos a la vez.
Resultado: lista [{"t","fin","titulo","texto","tercio":True}] — se guarda en 05-montaje/rotulos_ia.json y la usa rotulos.poner().
"""
import json, pathlib, re, subprocess, sys, unicodedata

DURA, SEPARACION = 3.5, 9.0
LOTE = 40


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def _palabras(carpeta):
    f = carpeta / "05-montaje" / "whisper_palabras.json"
    if f.exists():
        return [(float(a), float(b), t) for a, b, t in json.loads(f.read_text(encoding="utf-8"))["palabras"]]
    import timeline_segmentar
    return timeline_segmentar.palabras(carpeta)


def _claude(pide):
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--strict-mcp-config", "--setting-sources", "", "--tools", "",
                        "--system-prompt", "Respondes solo JSON."], input=pide, capture_output=True, text=True, timeout=600)
    m = re.search(r"\[.*\]", r.stdout, re.S)
    if not m:
        raise RuntimeError((r.stdout or r.stderr)[:160])
    return json.loads(m.group(0))


def _pregunta(nombre, alias, lote):
    return (
        f"Video documental sobre {nombre}" + (f" (apodo: {', '.join(alias)})" if alias else "") + ". Abajo, tramos numerados del guion narrado.\n"
        "Elige los tramos donde se NOMBRA algo que conviene escribir en pantalla en ese instante y di qué rotular:\n"
        "- PERSONAS: una persona con nombre, o un parentesco que se resuelve con nombres que SÍ aparecen en el guion (p. ej. «las hijas del cantante» → «LILIANA Y LILIBETH» + «HIJAS DE JOSÉ LUIS RODRÍGUEZ»).\n"
        "- AÑOS, FECHAS y MONTOS: «2023», «11 de octubre», «53 años», «dos millones de dólares».\n"
        "REGLAS: usa SOLO datos que están en el texto de los tramos (nada inventado); no acuses a nadie ni afirmes delitos; titulo en MAYÚSCULAS, máximo 28 caracteres; "
        "texto (línea pequeña) en MAYÚSCULAS, máximo 30 caracteres: qué es (HIJAS DEL CANTANTE, FECHA, EDAD, MONTO…); ancla = las 1 a 3 primeras palabras EXACTAS del tramo con las que se dice eso "
        "(copiadas tal cual); no repitas el mismo rótulo; no pongas más de 1 por tramo ni más de 14 en total en este grupo; al protagonista solo rotúlalo la primera vez que aparece.\n"
        'Responde SOLO un JSON: [{"n": 3, "ancla": "las hijas", "titulo": "LILIANA Y LILIBETH", "texto": "HIJAS DEL CANTANTE", "persona": true, "de": "otra"}]  (persona: true si el titulo es el nombre de una o varias personas; si no, false. de: «protagonista» si el dato es suyo; «otra» si es de otra persona o nombra a otra, también por parentesco (la edad al morir de otro, «LA MADRE»); «nadie» si es una fecha, un lugar o un monto de nadie en concreto)\n\n'
        + "\n".join(f"[{t['n']}] {t['texto']}" for t in lote))


def _tiempo(pal, ancla, t0, t1):
    """Segundo exacto en que se dice `ancla` dentro de [t0-0.6, t1+0.6]."""
    toks = [_norm(x) for x in ancla.split() if _norm(x)]
    ventana = [(i, p) for i, p in enumerate(pal) if t0 - 0.6 <= p[0] <= t1 + 0.6]
    for k, (i, p) in enumerate(ventana):
        if toks and _norm(p[2]) == toks[0] and all(i + j < len(pal) and _norm(pal[i + j][2]) == toks[j] for j in range(len(toks))):
            return p[0]
    for i, p in ventana:                                    # ancla no exacta: la primera palabra que coincide
        if toks and _norm(p[2]) == toks[0]:
            return p[0]
    return None


def generar(carpeta, forzar=False):
    carpeta = pathlib.Path(carpeta).resolve()
    salida = carpeta / "05-montaje" / "rotulos_ia.json"
    if salida.exists() and not forzar:
        return json.loads(salida.read_text(encoding="utf-8"))
    tr_p = carpeta / "05-montaje" / "tramos.json"
    if tr_p.exists():
        tramos = json.loads(tr_p.read_text(encoding="utf-8"))
    else:
        import timeline_segmentar
        tramos = timeline_segmentar.segmentar(carpeta)
    for i, t in enumerate(tramos):
        t["n"] = i + 1
    from generar_clips_remotion import _nombre_personaje
    import personas_reales
    nombre = _nombre_personaje(carpeta)
    alias = personas_reales._alias([t["texto"] for t in tramos], nombre)
    pal = _palabras(carpeta)
    tl_p = carpeta / "05-montaje" / "timeline.json"
    planos = [(s["start_seconds"], s["end_seconds"]) for s in json.loads(tl_p.read_text(encoding="utf-8"))["visual_timeline"]
              if s.get("type") == "plano_animado"] if tl_p.exists() else []
    crudos = []
    for i in range(0, len(tramos), LOTE):
        lote = tramos[i:i + LOTE]
        try:
            crudos += _claude(_pregunta(nombre, alias, lote))
        except Exception as e:
            print(f"  ⚠ rótulos: la IA no respondió el lote {i // LOTE + 1} ({str(e)[:80]})")
    out = []
    for x in sorted(crudos, key=lambda x: int(x.get("n", 0)) if str(x.get("n", "")).isdigit() else 0):
        if not str(x.get("n", "")).isdigit() or not (1 <= int(x["n"]) <= len(tramos)):
            continue
        tr = tramos[int(x["n"]) - 1]
        titulo, texto = str(x.get("titulo", "")).strip().upper()[:28], str(x.get("texto", "")).strip().upper()[:30]
        t = _tiempo(pal, str(x.get("ancla", "")), tr["inicio"], tr["fin"])
        if not titulo or t is None:
            continue
        if any(a <= t < b - 0.3 for a, b in planos):         # sobre un plano animado o una ficha no: ya traen su texto
            continue
        if out and t - out[-1]["t"] < SEPARACION:
            continue
        out.append({"t": round(t, 2), "fin": round(t + DURA, 2), "titulo": titulo, "texto": texto, "tercio": True, **({"persona": x["persona"]} if isinstance(x.get("persona"), bool) else {}), **({"de": x["de"]} if x.get("de") in ("protagonista", "otra", "nadie") else {})})
    for a, b in zip(out, out[1:]):
        a["fin"] = min(a["fin"], round(b["t"] - 0.2, 2))
    salida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    for r in generar(sys.argv[1], forzar="--forzar" in sys.argv):
        print(f"{r['t']:7.2f}-{r['fin']:7.2f}  {r['titulo']:30} {r['texto']}")

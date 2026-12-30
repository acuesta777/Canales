#!/usr/bin/env python3
"""Resumen de qué tipos de plano lleva un video: cantidad, tiempo y % del total.
Se imprime al final de cada render y se guarda en resumen_tipos.md. Uso: resumen_tipos.py <carpeta>"""
import collections, json, pathlib, subprocess, sys


def _dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]) or 0)


def tipo(n):
    if n.startswith("collage_"):
        return "YT dentro de collage"
    if n.startswith("foto_g_"):
        return "Foto grande (zoompan)"
    if n.startswith("foto_"):
        return "Foto con diseño"
    if n.startswith("web_"):
        return "Imagen web (zoompan)"
    return "Clip YT normal"


def resumen(carpeta, total=None):
    c = pathlib.Path(carpeta)
    mp3 = next(c.glob("*.mp3"), None)
    total = total or (_dur(mp3) if mp3 else 0)
    tl_p = c / "05-montaje" / "timeline.json"
    segs = json.loads(tl_p.read_text(encoding="utf-8"))["visual_timeline"] if tl_p.exists() else []
    seg_t = lambda L: sum(s["end_seconds"] - s["start_seconds"] for s in L)
    planos = [s for s in segs if s.get("type") == "plano_animado"]
    web = [s for s in segs if s.get("type") == "imagen_web"]
    manual = [s for s in segs if s.get("type") == "imagen_real_x"]
    flow = [s for s in segs if s.get("type") not in ("plano_animado", "imagen_web", "imagen_real_x")
            and (c / "03-imagenes" / f"flow_{int(s['segment_id']):04d}_zp.mp4").exists()]
    filas = [("Planos animados", len(planos), seg_t(planos)), ("Flow", len(flow), seg_t(flow)),
             ("Imagen web", len(web), seg_t(web)), ("Imagen real X (manual)", len(manual), seg_t(manual))]
    usados = []
    u = c / "render_used_order.json"
    if u.exists():
        usados = json.loads(u.read_text()).get("clips_used_render", [])
    por = collections.Counter(tipo(n) for n in usados)
    relleno = max(total - seg_t(planos) - seg_t(flow) - seg_t(web) - seg_t(manual), 0)
    peso = sum(por.values()) or 1
    for t in ("Clip YT normal", "YT dentro de collage", "Foto grande (zoompan)", "Foto con diseño", "Imagen web (zoompan)"):
        if por[t]:
            filas.append((t, por[t], relleno * por[t] / peso))
    g = {"Planos animados": 0, "Flow": 0, "Imágenes web": 0, "Imágenes reales X": 0, "Clips de YT (normales + en collage)": 0, "Fotos (zoompan + diseño + web)": 0}
    for n, k, t in filas:
        n = {"Imagen web": "Imágenes web", "Imagen real X (manual)": "Imágenes reales X"}.get(n, n)
        g[n if n in g else "Clips de YT (normales + en collage)" if n.startswith(("Clip YT", "YT dentro")) else "Fotos (zoompan + diseño + web)"] += t
    L = [f"Resumen de planos — {c.name} ({total / 60:.1f} min)", "",
         "En resumen: " + ", ".join(f"{100 * t / total:.0f}% {n.split(' (')[0].lower()}" for n, t in g.items()), "",
         f"{'Tipo':<26}{'Cant.':>6}{'Tiempo':>9}{'% del video':>13}"]
    for n, k, s in filas:
        L.append(f"{n:<26}{k:>6}{s:>8.0f}s{100 * s / total:>12.1f}%")
    rep = []
    for pre, nombre in (("foto_g_", "fotos grandes"), ("foto_0", "fotos con diseño")):
        v = [n for n in usados if n.startswith(pre)]
        if v:
            rep.append(f"{len(v)} usos de {len(set(v))} {nombre} distintas")
    if rep:
        L += ["", "Repetición: " + "; ".join(rep)]
    if total and planos and max(s["end_seconds"] for s in segs) < total - 30:
        L += ["", f"⚠ Planos y Flow solo llegan hasta {max(s['end_seconds'] for s in segs) / 60:.1f} min; el resto es relleno."]
    texto = "\n".join(L)
    (c / "resumen_tipos.md").write_text(texto + "\n", encoding="utf-8")
    return texto


if __name__ == "__main__":
    print(resumen(sys.argv[1]))

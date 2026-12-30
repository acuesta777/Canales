#!/usr/bin/env python3
"""
perfil_estilo.py — Mide el ritmo y el color de un video referente. GENÉRICO, gratis (ffmpeg + yt-dlp).

  python3 perfil_estilo.py <url | archivo.mp4> [--umbral 0.30] [--nombre slug]

Mide: cortes por minuto, duración de plano (mediana, p25, p75), ritmo por tramos (0-5, 5-15, 15+ min),
saturación, brillo y % de planos en blanco y negro.
Guarda config/referentes/<slug>_perfil.json. Es una GUÍA de ritmo ("nos inspiramos"), no para calcar.
Límite: detecta cortes secos; los fundidos lentos se cuentan de menos.
"""
import argparse, json, pathlib, re, statistics, subprocess, sys, tempfile

RAIZ = pathlib.Path(__file__).resolve().parent
YT = "/opt/homebrew/bin/yt-dlp"


def descargar(url: str) -> pathlib.Path:
    d = pathlib.Path(tempfile.mkdtemp(prefix="perfil_"))
    out = d / "ref.mp4"
    subprocess.run([YT, "-f", "bv*[height<=360]/b[height<=360]", "-o", str(out), url, "--no-warnings", "-q"], timeout=1800)
    if not out.exists():
        sys.exit(f"❌ no se pudo descargar {url}")
    return out


def duracion(v) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)]).decode().strip())


def cortes(v, umbral) -> list:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(v), "-an", "-vf", f"select='gt(scene,{umbral})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    t = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    out = []
    for x in t:                      # flashes: dos cortes a <0.4 s son uno
        if not out or x - out[-1] >= 0.4:
            out.append(x)
    return out


def color(v) -> dict:
    """Un fotograma cada 2 s → saturación y brillo medios."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(v), "-an", "-vf", "fps=0.5,signalstats,metadata=print:file=-", "-f", "null", "-"],
                       capture_output=True, text=True)
    sat = [float(x) for x in re.findall(r"signalstats\.SATAVG=([\d.]+)", r.stdout)]
    luz = [float(x) for x in re.findall(r"signalstats\.YAVG=([\d.]+)", r.stdout)]
    if not sat:
        return {}
    return {"saturacion_media": round(statistics.mean(sat), 1), "brillo_medio": round(statistics.mean(luz), 1),
            "pct_blanco_y_negro": round(100 * sum(s < 6 for s in sat) / len(sat), 1)}


def perfil(v: pathlib.Path, umbral=0.30) -> dict:
    dur = duracion(v)
    c = cortes(v, umbral)
    bordes = [0.0] + c + [dur]
    planos = [b - a for a, b in zip(bordes, bordes[1:]) if b - a > 0.05]
    q = statistics.quantiles(planos, n=4) if len(planos) > 3 else [planos[0]] * 3
    tramos = {}
    for nombre, a, b in (("0-5 min", 0, 300), ("5-15 min", 300, 900), ("15+ min", 900, dur)):
        fin = min(b, dur)
        if fin - a >= 30:
            n = sum(a <= x < fin for x in c)
            tramos[nombre] = {"cortes_por_min": round(n / ((fin - a) / 60), 1), "plano_medio_s": round((fin - a) / (n + 1), 1)}
    return {"duracion_s": round(dur), "cortes": len(c), "cortes_por_min": round(len(c) / (dur / 60), 1),
            "plano_mediana_s": round(statistics.median(planos), 1), "plano_p25_s": round(q[0], 1), "plano_p75_s": round(q[2], 1),
            "por_tramo": tramos, **color(v)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fuente", help="URL de YouTube o archivo de video")
    ap.add_argument("--umbral", type=float, default=0.30, help="sensibilidad de corte (menor = detecta más)")
    ap.add_argument("--nombre", help="slug del perfil")
    a = ap.parse_args()
    es_url = a.fuente.startswith("http")
    v = descargar(a.fuente) if es_url else pathlib.Path(a.fuente).expanduser()
    if not v.exists():
        sys.exit(f"❌ no existe {v}")
    p = perfil(v, a.umbral)
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([\w-]{11})", a.fuente)
    slug = a.nombre or (m.group(1) if m else v.stem)
    p = {"fuente": a.fuente, **p}
    out = RAIZ / "config" / "referentes" / f"{slug}_perfil.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"duración {p['duracion_s']}s · {p['cortes']} cortes · {p['cortes_por_min']}/min")
    print(f"plano: mediana {p['plano_mediana_s']}s (la mitad entre {p['plano_p25_s']} y {p['plano_p75_s']}s)")
    for k, t in p["por_tramo"].items():
        print(f"  {k}: {t['cortes_por_min']} cortes/min · plano medio {t['plano_medio_s']}s")
    if "saturacion_media" in p:
        print(f"color: saturación {p['saturacion_media']} · brillo {p['brillo_medio']} · B/N {p['pct_blanco_y_negro']}%")
    print(f"guía relleno: huecos de ~{p['plano_mediana_s']}s (mín 3, máx 10) → {out}")


if __name__ == "__main__":
    main()

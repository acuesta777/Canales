#!/usr/bin/env python3
"""Busca en YouTube (gratis, yt-dlp) un clip de 4-7 s que encaje con lo que se narra en un hueco.

  python3 buscar_clip_yt.py <carpeta> <segundo_del_hueco> [--dur 5] [--n 3] [--consulta "texto"] [--visual "descripción de lo que se ve"]

Genérico: el nombre del personaje sale de la carpeta; el texto, del SRT. Sin créditos ni APIs de pago:
yt-dlp (búsqueda) → título debe nombrar al personaje → baja 360p → un fotograma por segundo → CLIP local
puntúa cada fotograma contra lo narrado → la ventana con mejor promedio → se corta solo ese tramo."""
import json, pathlib, re, subprocess, sys, tempfile

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
YT = "/opt/homebrew/bin/yt-dlp"


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", s.lower().translate(str.maketrans("áéíóúñü", "aeiounu")))


def buscar_videos(consulta, n=10):
    r = subprocess.run([YT, f"ytsearch{n}:{consulta}", "--flat-playlist", "--dump-json", "--no-warnings"],
                       capture_output=True, text=True, timeout=120)
    out = []
    for l in r.stdout.splitlines():
        try:
            d = json.loads(l)
        except ValueError:
            continue
        out.append(dict(id=d["id"], titulo=d.get("title", ""), dur=d.get("duration") or 0, canal=d.get("channel", "")))
    return out


def fotogramas(video, destino):
    destino.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf", "fps=1,scale=336:-2", "-q:v", "4",
                    str(destino / "f_%04d.jpg")], check=True)
    return sorted(destino.glob("f_*.jpg"))


def mejor_ventana(puntos, largo):
    """Índice (segundo) de inicio de la ventana de `largo` fotogramas con mejor promedio."""
    if len(puntos) <= largo:
        return 0, sum(puntos) / max(len(puntos), 1)
    mejor, mi = -1.0, 0
    suma = sum(puntos[:largo])
    for i in range(len(puntos) - largo + 1):
        if i:
            suma += puntos[i + largo - 1] - puntos[i - 1]
        if suma / largo > mejor:
            mejor, mi = suma / largo, i
    return mi, mejor


def clip_para_hueco(carpeta, t_hueco, dur=5, n_videos=3, consulta=None, visual=None):
    from armar_relleno import _srt
    from generar_clips_remotion import _nombre_personaje
    from web_relleno import consulta as _q
    from clip_semantico import puntuar_imagenes
    carpeta = pathlib.Path(carpeta).resolve()
    nombre = _nombre_personaje(carpeta)
    texto = " ".join(t for a, b, t in _srt(carpeta) if b > t_hueco - 2 and a < t_hueco + dur + 2)
    import identidad
    ficha = identidad.ficha(carpeta)
    base, que = identidad.completo(ficha), _q(nombre, texto)
    q = consulta or f"{base if que == nombre else que} {(ficha['videos'] or ['entrevista'])[0]}"
    print(f"hueco {t_hueco}s | texto: {texto[:120]}\nconsulta: {q}")
    tokens = [t for t in _norm(nombre).split() if len(t) > 2]
    cand = []
    for qq in dict.fromkeys([q, *(f"{base} {x}" for x in [*ficha["videos"][:2], "entrevista"])]):   # de lo específico a lo general
        cand = [v for v in buscar_videos(qq, 12) if any(t in _norm(v["titulo"]) for t in tokens + _norm(ficha["apodo"]).split()[-1:]) and not any(identidad.llano(x) in identidad.llano(v["titulo"] + " " + v["canal"]) for x in ficha["tocayos"]) and 20 <= v["dur"] <= 900][:n_videos]
        if cand:
            break
        print("  sin candidatos con:", qq)
    print("candidatos:", [(v["id"], v["titulo"][:40], v["dur"]) for v in cand])
    cache = carpeta / "yt_busqueda"
    cache.mkdir(exist_ok=True)
    resultados = []
    for v in cand:
        mp4 = cache / f"{v['id']}_360.mp4"
        if not mp4.exists():
            subprocess.run([YT, "-f", "bv*[height<=360]/b[height<=360]", "-o", str(mp4), f"https://youtu.be/{v['id']}",
                            "--no-warnings", "-q"], timeout=600)
        if not mp4.exists():
            continue
        fr = fotogramas(mp4, pathlib.Path(tempfile.mkdtemp(prefix="yt_fr_")))
        fila = puntuar_imagenes([dict(texto=visual or texto, rutas=[str(f) for f in fr])])[0]   # `visual`: lo que se VE (CLIP ve imágenes, no ideas)
        i, p = mejor_ventana(list(fila), dur)
        resultados.append((p, v, i))
        print(f"  {v['id']} mejor ventana {i}-{i+dur}s afinidad {p:.3f}")
    if not resultados:
        return None
    p, v, i = max(resultados, key=lambda r: r[0])
    sal = carpeta / "yt_busqueda" / f"hueco_{int(t_hueco)}.mp4"
    sal.unlink(missing_ok=True)   # yt-dlp no sobrescribe: sin esto queda el corte anterior
    subprocess.run([YT, "-f", "bv*[height<=720]/b[height<=720]", "--download-sections", f"*{i}-{i+dur}", "--force-keyframes-at-cuts",
                    "-o", str(sal), f"https://youtu.be/{v['id']}", "--no-warnings", "-q"], timeout=600)
    print(f"→ {sal.name} de «{v['titulo'][:50]}» ({v['canal']}) {i}-{i+dur}s afinidad {p:.3f}")
    return dict(archivo=str(sal), video=v["id"], titulo=v["titulo"], inicio=i, fin=i + dur, afinidad=round(p, 3))


if __name__ == "__main__":
    a = sys.argv
    get = lambda k, d: a[a.index(k) + 1] if k in a else d
    r = clip_para_hueco(a[1], float(a[2]), int(get("--dur", 5)), int(get("--n", 3)), get("--consulta", None), get("--visual", None))
    print(json.dumps(r, ensure_ascii=False))

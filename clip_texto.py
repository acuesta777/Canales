#!/usr/bin/env python3
"""clip_texto.py — ¿el clip trae texto quemado (subtítulos, rótulos del video original)? Si lo trae NO se voltea (hflip lo deja al revés).

Mira 3 fotogramas (25 %, 50 %, 75 %) con el lector de texto de macOS (`leer_texto`) y cuenta letras. Resultado en caché: <carpeta del clip>/_con_texto.json.
"""
import json, os, pathlib, subprocess, tempfile

import threading
_lock = threading.Lock()
RAIZ = pathlib.Path(__file__).resolve().parent
MIN_LETRAS = 8


def tiene_texto(clip):
    clip = pathlib.Path(clip)
    cache_p = clip.parent / "_con_texto.json"
    try:
        cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    except Exception:
        cache = {}
    if clip.name in cache:
        return cache[clip.name]
    lector = RAIZ / "leer_texto"
    res = False
    try:
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)]).decode().strip())
        with tempfile.TemporaryDirectory() as tmp:
            rutas = []
            for i, f in enumerate((.25, .5, .75)):
                p = f"{tmp}/f{i}.png"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * f:.2f}", "-i", str(clip), "-frames:v", "1", p], check=True)
                rutas.append(p)
            out = subprocess.run([str(lector), *rutas], capture_output=True, text=True, timeout=60).stdout
            letras = max(sum(c.isalpha() for c in l.split("\t", 1)[1]) if "\t" in l else 0 for l in out.splitlines() or [""])
            res = letras >= MIN_LETRAS
    except Exception:
        res = False
    with _lock:
        try:
            cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
        except Exception:
            cache = {}
        cache[clip.name] = res
        try:
            cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
        except Exception:
            pass
    return res


def puede_voltear(clip):
    """¿Se puede poner el clip en espejo? Solo si NO se lee ninguna letra (rótulos, carteles, logos: «EL PUMA» en espejo se nota).
    Más estricto que `tiene_texto`: 2 fotogramas por segundo y bastan 2 letras seguidas. Ante la duda o un error: no se voltea.
    Caché: <carpeta del clip>/_voltear.json (cambia si cambia el archivo)."""
    import re
    clip = pathlib.Path(clip)
    try:
        import tramos_protagonista
        if tramos_protagonista.con_letras(clip):
            return False
    except Exception:
        pass
    cache_p = clip.parent / "_voltear.json"
    try:
        st = clip.stat()
        clave = f"{clip.name}|{st.st_size}|{int(st.st_mtime)}"
    except OSError:
        return False
    def leer():
        try:
            return json.loads(cache_p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    cache = leer()
    if clave in cache:
        return cache[clave]
    try:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-vf", "fps=2", "-frames:v", "16", f"{tmp}/%02d.png"], check=True)
            rutas = sorted(str(p) for p in pathlib.Path(tmp).glob("*.png"))
            r = subprocess.run([str(RAIZ / "leer_texto"), *rutas], capture_output=True, text=True, timeout=120)
            if not rutas or r.returncode:
                return False
            leido = " ".join(l.split("\t", 1)[1] for l in r.stdout.splitlines() if "\t" in l)
            res = not re.search(r"[^\W\d_]{2,}", leido)
    except Exception:
        return False
    with _lock:
        cache = leer()
        cache[clave] = res
        try:
            cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=0), encoding="utf-8")
        except Exception:
            pass
    return res


def filtrar(carpeta, nombres, minimo=40):
    """Descarta los clips con texto quemado (subtítulos del video de referencia). Si quedaran menos de `minimo`, no se descarta nada.
    Primera vez: ~1 s por clip, en paralelo; después sale de la caché."""
    from concurrent.futures import ThreadPoolExecutor
    carpeta = pathlib.Path(carpeta)

    def ruta(n):
        return next((p for d in ("", "yt", "google") if (p := carpeta / "clips" / d / n).exists()), None)
    pares = [(n, ruta(n)) for n in nombres]
    with ThreadPoolExecutor(6) as ex:
        marca = list(ex.map(lambda np_: bool(np_[1]) and tiene_texto(np_[1]), pares))
    limpios = [n for (n, _), t in zip(pares, marca) if not t]
    print(f"  Clips sin subtítulos quemados: {len(limpios)} de {len(nombres)} (se descartan {len(nombres) - len(limpios)})")
    return limpios if len(limpios) >= minimo else list(nombres)


LOGO = "crop=iw*0.08:ih*0.17:iw*0.915:0"            # marca de agua del video de referencia (arriba a la derecha)
SUBT = "crop=iw*0.78:ih*0.13:iw*0.11:ih*0.84"       # franja donde van los subtítulos quemados (abajo, centro)


def _filtro_base(texto):
    g = f"[0:v]split={3 if texto else 2}[a][b]" + ("[c]" if texto else "") + f";[b]{LOGO},gblur=sigma=28[l];[a][l]overlay=W*0.915:0"
    if texto:
        g += f"[t];[c]{SUBT},gblur=sigma=70:steps=4,eq=contrast=0.85[s];[t][s]overlay=W*0.11:H*0.84"
    return g


def analizar_referencia(video, carpeta, muestras=16):
    """¿El VIDEO de referencia trae subtítulos quemados? Se mira una sola vez (10 fotogramas de la franja de subtítulos, lector de texto de macOS)
    y queda en <carpeta>/05-montaje/referencia_limpieza.json. Más rápido y más seguro que mirar clip por clip."""
    video, carpeta = pathlib.Path(video), pathlib.Path(carpeta)
    cache_p = carpeta / "05-montaje" / "referencia_limpieza.json"
    huella = [video.stat().st_size, int(video.stat().st_mtime), int(os.environ.get("CLIPS_HASTA") or 0)]
    try:
        cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    except Exception:
        cache = {}
    if cache.get(video.name, {}).get("huella") == huella:
        return cache[video.name]["modo"]
    subt, hits = False, 0
    try:
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]).decode().strip())
        if os.environ.get("CLIPS_HASTA"):
            dur = min(dur, float(os.environ["CLIPS_HASTA"]))
        with tempfile.TemporaryDirectory() as tmp:
            rutas = []
            for i in range(muestras):
                p = f"{tmp}/f{i}.png"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{dur * (0.05 + 0.9 * i / max(muestras - 1, 1)):.2f}", "-i", str(video),
                                "-frames:v", "1", "-vf", SUBT, p], check=True)
                rutas.append(p)
            out = subprocess.run([str(RAIZ / "leer_texto"), *rutas], capture_output=True, text=True, timeout=90).stdout
            por_foto = {}
            for l in out.splitlines():
                if "\t" in l:
                    k, t = l.split("\t", 1)
                    por_foto[k] = max(por_foto.get(k, 0), sum(c.isalpha() for c in t))
            hits = sum(1 for v in por_foto.values() if v >= MIN_LETRAS)
            subt = hits
    except Exception:
        subt = 0
    # «todo»: subtítulos en buena parte del video → se tapa la franja en todos los clips. «ninguno»: no hay. «algunos»: salen a ratos →
    # solo se tapan los clips que de verdad los traen (así no queda un rectángulo borroso sobre paisajes limpios).
    modo = "todo" if hits >= 0.4 * muestras else "ninguno" if hits == 0 else "algunos"
    cache[video.name] = {"huella": huella, "modo": modo, "fotogramas_con_texto": hits, "de": muestras}
    cache_p.parent.mkdir(exist_ok=True)
    cache_p.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    txt = {"todo": f"subtítulos quemados en {hits} de {muestras} fotogramas: se tapa la franja en todos los clips",
           "algunos": f"subtítulos solo a ratos ({hits} de {muestras} fotogramas): se tapan solo los clips que los traen", "ninguno": "sin subtítulos quemados"}[modo]
    print(f"  Video de referencia {video.name[:40]}: {txt}; la marca de agua siempre se tapa", flush=True)
    return modo


def filtro_referencia(video, carpeta, extra=""):
    """filter_complex de ffmpeg que tapa con blur la marca de agua y, solo si el video trae subtítulos, esa franja. Sale [o] (con `extra` al final,
    p. ej. 'scale=-2:720'). Los clips cortados así ya salen limpios y se anota cuándo empezó (clips/_limpios_desde.txt) para no tapar dos veces."""
    carpeta = pathlib.Path(carpeta)
    marca = carpeta / "clips" / "_limpios_desde.txt"
    if not marca.exists():
        marca.parent.mkdir(exist_ok=True)
        marca.write_text("los clips más nuevos que este archivo ya salieron con la marca de agua y los subtítulos tapados", encoding="utf-8")
    return _filtro_base(analizar_referencia(video, carpeta) == "todo") + ",format=yuv420p" + ("," + extra if extra else "") + "[o]"


def tapar_en_sitio(clip, video, carpeta):
    """Modo «algunos»: si ESTE clip trae subtítulos, se tapa la franja y el clip se reemplaza por la versión limpia (el logo ya salió tapado al cortar)."""
    clip = pathlib.Path(clip)
    if analizar_referencia(video, carpeta) != "algunos" or not tiene_texto(clip):
        return False
    tmp = clip.with_name("_s_" + clip.name)
    g = f"[0:v]split=2[a][c];[c]{SUBT},gblur=sigma=70:steps=4,eq=contrast=0.85[s];[a][s]overlay=W*0.11:H*0.84,format=yuv420p[o]"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-filter_complex", g, "-map", "[o]", "-map", "0:a?", "-c:a", "copy",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(tmp)], capture_output=True, text=True)
    if r.returncode or not tmp.exists():
        tmp.unlink(missing_ok=True)
        return False
    tmp.replace(clip)
    return True


def ya_limpio(clip):
    """True si el clip se cortó con el filtro de referencia (es más nuevo que clips/_limpios_desde.txt, buscándola en la carpeta del clip y en la de arriba)."""
    clip = pathlib.Path(clip)
    for d in (clip.parent, clip.parent.parent):
        m = d / "_limpios_desde.txt"
        if m.exists():
            return clip.stat().st_mtime >= m.stat().st_mtime
    return False


def limpiar(clip):
    """Devuelve el clip con la marca de agua tapada con blur y, si trae subtítulos quemados, también ellos (pedido del usuario).
    Va a clips/_tapados/<nombre> (caché); si algo falla devuelve el clip original."""
    clip = pathlib.Path(clip)
    if ya_limpio(clip):
        return clip
    out = clip.parent / "_tapados" / clip.name
    if out.exists() and out.stat().st_size > 0:
        return out
    out.parent.mkdir(exist_ok=True)
    texto = tiene_texto(clip)
    g = _filtro_base(texto) + ",format=yuv420p[o]"
    tmp = out.with_name("_t_" + out.name)
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-filter_complex", g, "-map", "[o]", "-map", "0:a?", "-c:a", "copy",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(tmp)], capture_output=True, text=True)
    if r.returncode or not tmp.exists():
        tmp.unlink(missing_ok=True)
        return clip
    tmp.replace(out)
    return out


if __name__ == "__main__":
    import sys
    for a in sys.argv[1:]:
        print(a, tiene_texto(a))

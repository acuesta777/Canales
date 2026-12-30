#!/usr/bin/env python3
"""clip_texto.py — ¿el clip trae texto quemado (subtítulos, rótulos del video original)? Si lo trae NO se voltea (hflip lo deja al revés).

Mira 3 fotogramas (25 %, 50 %, 75 %) con el lector de texto de macOS (`leer_texto`) y cuenta letras. Resultado en caché: <carpeta del clip>/_con_texto.json.
"""
import json, pathlib, subprocess, tempfile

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
    cache[clip.name] = res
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


def limpiar(clip):
    """Devuelve el clip con la marca de agua tapada con blur y, si trae subtítulos quemados, también ellos (pedido del usuario).
    Va a clips/_tapados/<nombre> (caché); si algo falla devuelve el clip original."""
    clip = pathlib.Path(clip)
    out = clip.parent / "_tapados" / clip.name
    if out.exists() and out.stat().st_size > 0:
        return out
    out.parent.mkdir(exist_ok=True)
    texto = tiene_texto(clip)
    g = f"[0:v]split={3 if texto else 2}[a][b]" + ("[c]" if texto else "") + f";[b]{LOGO},gblur=sigma=28[l];[a][l]overlay=W*0.915:0"
    if texto:
        g += f"[t];[c]{SUBT},gblur=sigma=70:steps=4,eq=contrast=0.85[s];[t][s]overlay=W*0.11:H*0.84"
    g += ",format=yuv420p[o]"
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

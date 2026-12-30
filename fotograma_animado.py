#!/usr/bin/env python3
"""fotograma_animado.py — Toma el fotograma más nítido de un clip de YouTube y lo anima con zoom + paneo (zoompan_clip.make_zoompan, z=1.5 fijo),
como a una imagen. Es un tipo más del relleno («Fotograma animado» en la mezcla). Sale como clips/fotos/collage_fotograma_<clip>.mp4 (el render no lo voltea).

  1. el clip se limpia primero (marca de agua y subtítulos tapados: clip_texto.limpiar)
  2. se miden ~14 fotogramas: gana el de más detalle (bordes), sin cuadros oscuros, quemados ni de transición
  3. se aplica el cambio anti-huella de siempre (armar_relleno.alterar_para) al fotograma y se anima
"""
import hashlib, json, pathlib, subprocess, sys, tempfile

from PIL import Image, ImageFilter, ImageStat

RAIZ = pathlib.Path(__file__).resolve().parent
PREFIJO = "collage_fotograma_"


def _dur(clip):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(clip)]).decode().strip())


def mejor_instante(clip, n=14):
    """Segundo del clip con el fotograma más nítido (más bordes) y bien expuesto."""
    dur = _dur(clip)
    mejor, t_mejor = -1.0, dur / 2
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(n):
            t = dur * (.06 + .88 * i / max(n - 1, 1))
            p = f"{tmp}/f{i}.png"
            r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(clip), "-frames:v", "1", "-vf", "scale=480:-2", p], capture_output=True)
            if r.returncode or not pathlib.Path(p).exists():
                continue
            g = Image.open(p).convert("L")
            brillo = ImageStat.Stat(g).mean[0]
            if brillo < 28 or brillo > 232:        # negro o quemado (transición)
                continue
            detalle = ImageStat.Stat(g.filter(ImageFilter.FIND_EDGES)).mean[0]
            # un fotograma con movimiento borroso tiene pocos bordes; el centro de la imagen pesa más que los lados
            if detalle > mejor:
                mejor, t_mejor = detalle, t
    return t_mejor


def _spec(salida, clip):
    """Marco (fondo, color y estilo) que no repite el de ninguna imagen web / Flow / fotograma de este video."""
    import marco_flow
    carpeta = salida.resolve().parent.parent.parent
    usados = set()
    for j in list((carpeta / "03-imagenes" / "_sin_marco").glob("*.json")) + list((carpeta / "clips" / "fotos").glob("collage_fotograma_*.json")):
        try:
            d = json.loads(j.read_text(encoding="utf-8")); d = d.get("spec", d)
            usados.add((d.get("estilo"), d.get("paleta")))
        except Exception:
            pass
    semilla = int(hashlib.md5(clip.name.encode()).hexdigest()[:6], 16) % 10 ** 6
    for sp in marco_flow.plan(900, semilla, oscuras=(carpeta / "05-montaje" / "tramos.json").exists()):
        if (sp["estilo"], sp["paleta"]) not in usados:
            return sp
    return marco_flow.plan(1, semilla)[0]


def crear(clip, salida, dur=None):
    """clip → salida.mp4 (foto animada de `dur` segundos, 1920x1080). True si salió."""
    clip, salida = pathlib.Path(clip), pathlib.Path(salida)
    sys.path.insert(0, str(RAIZ))
    import armar_relleno, clip_texto, zoompan_clip
    lim = clip_texto.limpiar(clip)
    dur = float(dur or _dur(lim))
    t = mejor_instante(lim)
    idx = int(hashlib.md5(clip.name.encode()).hexdigest()[:4], 16)
    with tempfile.TemporaryDirectory() as tmp:
        jpg = pathlib.Path(tmp) / "f.jpg"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(lim), "-frames:v", "1", "-vf", armar_relleno.alterar_para(lim), "-q:v", "2", str(jpg)], capture_output=True)
        if r.returncode or not jpg.exists():
            return False
        salida.parent.mkdir(parents=True, exist_ok=True)
        # la foto va ENTERA dentro de un marco (como una imagen web): fondo desenfocado + zoom suave, nunca estirada ni recortada
        import agregar_imagenes, marco_flow
        crudo = pathlib.Path(tmp) / "crudo.mp4"
        if not agregar_imagenes._clip_desde_imagen(jpg, crudo, dur) or not crudo.exists():
            return False
        spec = _spec(salida, clip)
        tmp_out = salida.with_name("_tmp_" + salida.name)
        if not marco_flow.enmarcar(crudo, tmp_out, spec, "", tmp=salida.parent) or not tmp_out.exists():
            tmp_out.unlink(missing_ok=True)
            return False
        tmp_out.replace(salida)
        salida.with_suffix(".json").write_text(json.dumps({"fotograma": True, "clip": clip.name, "spec": spec}, ensure_ascii=False), encoding="utf-8")
    return True


def nombre_para(clip):
    return f"{PREFIJO}{pathlib.Path(clip).stem}.mp4"


if __name__ == "__main__":
    ok = crear(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else None)
    print("ok" if ok else "falló")

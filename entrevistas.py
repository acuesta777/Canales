"""Ángulo desde lo que dijo un familiar: busca las entrevistas, comprueba la frase en los subtítulos, recorta el clip
y lo mete en el video (dentro de un plano, con su sonido) justo después de la frase CLAVE del guion."""
import glob, json, pathlib, re, shutil, subprocess, sys, tempfile

import rotacion
import seguimiento_web as seg

RAIZ = pathlib.Path(__file__).parent
CITAS = RAIZ / "config" / "citas"
FAMILIA = re.compile(r"pap[aá]|padre|mam[aá]|madre|hij[ao]|espos[ao]|marido|abandon|familia|nunca me|jam[aá]s", re.I)


def llano(t):
    return re.sub(r"[^a-z0-9ñ ]", " ", (t or "").lower().translate(str.maketrans("áéíóúü", "aeiouu")))


def con_tiempos(vid):
    """[(segundo, línea)] de los subtítulos en español."""
    d = tempfile.mkdtemp()
    try:
        subprocess.run([seg.YTDLP, "--skip-download", "--write-auto-subs", "--write-subs", "--sub-langs", "es.*", "--sub-format", "vtt",
                        "-o", d + "/s", "https://www.youtube.com/watch?v=" + vid], capture_output=True, text=True, timeout=180)
        salida, t = [], 0
        for f in sorted(glob.glob(d + "/*.vtt"))[:1]:
            for l in pathlib.Path(f).read_text(errors="ignore").splitlines():
                m = re.match(r"(\d\d):(\d\d):(\d\d)\.\d+ -->", l)
                if m:
                    t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
                    continue
                l = re.sub(r"<[^>]+>", "", l).strip()
                if l and not re.match(r"(WEBVTT|Kind:|Language:)", l) and l not in [x for _, x in salida[-2:]]:
                    salida.append((t, l))
        return salida
    finally:
        shutil.rmtree(d, ignore_errors=True)


def buscar(consultas, fuera, maximo=11):
    """Videos de YouTube con subtítulos que salen de las búsquedas (no el de referencia)."""
    vistos, salida = {fuera}, []
    listas = []
    for q in consultas[:9]:
        r = subprocess.run([seg.YTDLP, "-J", "--flat-playlist", f"ytsearch5:{q}"], capture_output=True, text=True, timeout=120)
        listas.append(json.loads(r.stdout or "{}").get("entries") or [])
    for turno in range(5):
        for l in listas:
            if turno >= len(l) or len(salida) >= maximo or l[turno]["id"] in vistos:
                continue
            e = l[turno]
            vistos.add(e["id"])
            if (e.get("duration") or 0) > 5400:
                continue
            lineas = con_tiempos(e["id"])
            if lineas:
                salida.append({"id": e["id"], "titulo": e.get("title", ""), "canal": e.get("channel") or "", "lineas": lineas})
    return salida


def texto(video, tope=16000):
    """Transcripción con el segundo al principio de cada línea; si es larga, solo lo que rodea a la familia."""
    ls = video["lineas"]
    if sum(len(l) + 6 for _, l in ls) > tope:
        cerca = {j for i, (_, l) in enumerate(ls) if FAMILIA.search(l) for j in range(i - 4, i + 7)}
        ls = [x for i, x in enumerate(ls) if i in cerca]
    return "\n".join(f"[{t}] {l}" for t, l in ls)[:tope]


def comprobar(cita, videos):
    """El recorte solo vale si la frase está de verdad en los subtítulos, en esos segundos."""
    try:
        v = next(v for v in videos if v["id"] == cita["id"])
        ini, fin = float(cita["inicio"]), float(cita["fin"])
        dicho = set(llano(" ".join(l for t, l in v["lineas"] if ini - 8 <= t <= fin + 8)).split())
        frase = llano(cita["frase"]).split()
        if len(frase) < 4 or sum(p in dicho for p in frase) / len(frase) < 0.7:
            return None
    except (StopIteration, KeyError, TypeError, ValueError):
        return None
    return {"id": v["id"], "titulo": v["titulo"], "canal": v["canal"], "quien": str(cita.get("quien", "")), "frase": cita["frase"],
            "inicio": max(0, int(ini)), "fin": int(min(max(fin, ini + 5), ini + 20))}


def recortar(pid, cita):
    CITAS.mkdir(parents=True, exist_ok=True)
    mp4 = CITAS / f"{pid}.mp4"
    mp4.unlink(missing_ok=True)
    r = subprocess.run([seg.YTDLP, "-q", "--no-warnings", "--download-sections", f"*{cita['inicio']}-{cita['fin']}", "--force-keyframes-at-cuts",
                        "-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4", "-o", str(mp4),
                        "https://www.youtube.com/watch?v=" + cita["id"]], capture_output=True, text=True, timeout=600)
    if not mp4.exists():
        raise RuntimeError("No se pudo recortar el clip: " + r.stderr[-200:])
    (CITAS / f"{pid}.json").write_text(json.dumps(cita, ensure_ascii=False, indent=1), encoding="utf-8")


def llevar(pid, carpeta):
    """Copia el clip recortado a la carpeta del video."""
    for ext in ("mp4", "json"):
        origen = CITAS / f"{pid}.{ext}"
        if origen.exists():
            shutil.copy2(origen, carpeta / f"cita.{ext}")


def run(*a, **k):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=k.pop("timeout", 3600), **k)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout)[-1200:])
    return r.stdout


def sonda(f, que, flujo=None):
    return run("ffprobe", "-v", "error", *(["-select_streams", flujo] if flujo else []), "-show_entries", que, "-of", "csv=p=0", f).strip()


def momento(srt):
    """Segundo donde termina de decirse la frase CLAVE en el .srt del video."""
    seg_ = lambda t: sum(float(x) * m for x, m in zip(t.replace(",", ".").split(":"), (3600, 60, 1)))
    todo, fines = "", []
    for a, b, t in re.findall(r"(\d\d:\d\d:\d\d,\d+) --> (\d\d:\d\d:\d\d,\d+)\n(.*?)(?=\n\n|\Z)", srt.read_text(encoding="utf-8"), re.S):
        todo += " ".join(llano(t).split()) + " "
        fines.append((len(todo), seg_(b)))
    for frase in rotacion.CLIP:
        clave = " ".join(llano(frase).split())
        i = todo.find(clave)
        if i >= 0:
            return next(fin for largo, fin in fines if largo >= i + len(clave))


def plano(clip, rotulo, salida, ancho, alto, fps, color="#8b3df0"):
    """El clip con su sonido dentro del plano «Etiqueta» (el mismo de la prueba de Tin Tan)."""
    base = RAIZ / "atlas_templates"
    w = pathlib.Path(tempfile.mkdtemp())
    try:
        (w / "public").mkdir()
        run("ffmpeg", "-v", "error", "-y", "-i", clip, "-an", "-vf", "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,fps=30",
            "-c:v", "libx264", "-crf", "19", w / "public" / "c.mp4")
        cuadros = int(float(sonda(clip, "format=duration")) * 30)
        props = {"video": "c.mp4", "texto": rotulo, "color": color}
        tsx = (base / "vidrush.tsx").read_text() + ('\nimport {Composition, registerRoot} from "remotion";\nregisterRoot(()=><Composition id="C" component={()=>'
               f'<Etiqueta {{...{json.dumps(props, ensure_ascii=False)}}}/>}} durationInFrames={{{cuadros}}} fps={{30}} width={{1920}} height={{1080}}/>);\n')
        (w / "index.tsx").write_text(tsx)
        (w / "node_modules").symlink_to(base / "_base" / "node_modules")
        shutil.copy2(base / "_base" / "package.json", w / "package.json")
        run("npx", "remotion", "render", "index.tsx", "C", w / "v.mp4", "--scale=0.6666666666666666", cwd=w, timeout=900)
        run("ffmpeg", "-v", "error", "-y", "-i", w / "v.mp4", "-i", clip, "-map", "0:v", "-map", "1:a", "-vf", f"scale={ancho}:{alto},fps={fps}",
            "-af", "loudnorm=I=-15:TP=-1.5,aresample=48000,apad", "-t", cuadros / 30, "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ac", "2", salida)
    finally:
        shutil.rmtree(w, ignore_errors=True)


def poner(carpeta, video):
    """Mete el clip en el video terminado. Devuelve el texto para el registro del render (None si no hay clip)."""
    carpeta, video = pathlib.Path(carpeta), pathlib.Path(video)
    clip, ficha = carpeta / "cita.mp4", carpeta / "cita.json"
    if not (clip.exists() and ficha.exists()):
        return None
    srt = carpeta / f"{carpeta.name}.srt"
    t = momento(srt) if srt.exists() else None
    if t is None:
        return f"NO se puso: el guion no trae la frase que presenta el clip («{json.loads(ficha.read_text()).get('clave', rotacion.CLIP[0])}»)"
    datos = json.loads(ficha.read_text())
    quien = datos.get("quien", "").split(" (")[0]
    ancho, alto, fps = sonda(video, "stream=width,height,r_frame_rate", "v:0").split(",")[:3]
    pieza, nuevo = carpeta / "_cita_plano.mp4", video.with_name("_con_cita.mp4")
    plano(clip, (datos.get("rotulo", "HABLA SU {}").format(quien.upper()) if quien else "EN SUS PALABRAS")[:32], pieza, ancho, alto, fps, datos.get("color", "#8b3df0"))
    f = (f"[0:v]split[a][b];[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit[c][d];"
         f"[a]trim=0:{t},setpts=PTS-STARTPTS,setsar=1[v0];[c]atrim=0:{t},asetpts=PTS-STARTPTS[a0];"
         f"[1:v]setpts=PTS-STARTPTS,setsar=1[v1];[1:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a1];"
         f"[b]trim=start={t},setpts=PTS-STARTPTS,setsar=1[v2];[d]atrim=start={t},asetpts=PTS-STARTPTS[a2];"
         f"[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][s]")
    run("ffmpeg", "-v", "error", "-y", "-i", video, "-i", pieza, "-filter_complex", f, "-map", "[v]", "-map", "[s]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", nuevo, timeout=7200)
    nuevo.replace(video)
    pieza.unlink()
    return f"puesto en el segundo {t:.0f}"

#!/usr/bin/env python3
"""Para los huecos de clip YT de la propuesta de relleno, busca en YouTube (gratis, yt-dlp) un tramo que encaje con lo narrado.

  python3 clips_buscados.py <carpeta> [--desde 0] [--hasta 900] [--max 80] [--umbral 0.20] [--videos 8]
                            [--urls URL1 URL2 ...] [--videos-dir CARPETA_MP4] [--solo-fuentes]

  --urls / --videos-dir: analiza ESOS videos (de YouTube o archivos tuyos) en vez de buscar; corta la mejor ventana
  libre para cada hueco. Si ninguna pasa el umbral, el hueco conserva su clip del pool (fallback).
  --solo-fuentes: no añade videos buscados en YouTube, solo los dados.

Solo antes del minuto 15 (--hasta 900): después la retención baja y el relleno va sin cuadrar con el audio.

Genérico (nombre del personaje desde la carpeta, texto desde el SRT). Sin créditos ni APIs de pago.
Pasos: busca videos que nombren al personaje → baja 360p (caché) → un fotograma por segundo → CLIP local puntúa cada ventana
contra una descripción VISUAL del hueco (el nombre del personaje se quita: si no, CLIP elige rótulos con su nombre)
→ reparte sin repetir tramos → baja 720p solo de los videos usados y corta (ffmpeg).
Los clips quedan en clips/google/buscado_*.mp4 y se registran en clips/google/_buscados.json (hueco → archivo);
armar_relleno.py los aplica a esos turnos. Después: python3 armar_relleno.py <carpeta> --propuesta"""
import json, os, pathlib, re, subprocess, sys, tempfile

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
from buscar_clip_yt import buscar_videos, fotogramas, _norm, YT

# lo que se VE según lo que se narra (CLIP entiende imágenes, no ideas); se prueba en orden y gana la primera que aparece
VISUAL = [
    (r"atrap|fild|pelota|defens|torpedero|campocorto|guante|jugada|lanz", "un jugador de béisbol campocorto lanzándose a atrapar una pelota rodada en el campo"),
    (r"bate|batead|jonr[óo]n|hit\b|swing|conect", "un bateador de béisbol golpeando la pelota con el bate"),
    (r"premio|trofeo|guante de oro|galard|ceremonia|homenaje", "un jugador de béisbol recibiendo un trofeo en una ceremonia"),
    (r"estadio|afici|multitud|p[úu]blico|ovaci", "un estadio de béisbol lleno de aficionados"),
    (r"entrevist|dijo|declar|conferencia|rueda de prensa", "un hombre hablando en una entrevista de televisión"),
    (r"entrena|prepar|pr[áa]ctica", "jugadores de béisbol entrenando en el campo"),
    (r"familia|esposa|hij[oa]|madre|padre", "un hombre con su familia sonriendo"),
]


def visual_de(texto, nombre):
    for pat, v in VISUAL:
        if re.search(pat, _norm(texto)):
            return v
    toks = {t for t in _norm(nombre).split() if len(t) > 2}
    sin = " ".join(w for w in texto.split() if _norm(w) not in toks)
    return f"escena de video: {sin[:160]}"


def _id_url(u):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([\w-]{11})", u)
    return m.group(1) if m else None


def _fuentes_dadas(urls, vdir, cache):
    """Videos dados por el usuario → lista [{id, titulo, dur}] y deja _360/_720 en caché si son archivos locales."""
    out = []
    for u in urls or []:
        i = _id_url(u)
        if i:
            out.append({"id": i, "titulo": u, "dur": 0})
        else:
            print("  URL no reconocida:", u)
    if vdir:
        for f in sorted(pathlib.Path(vdir).expanduser().glob("*.mp4")):
            vid = "L" + re.sub(r"[^A-Za-z0-9]", "", f.stem)[:14]
            for h in (360, 720):
                dst = cache / f"{vid}_{h}.mp4"
                if not dst.exists():
                    subprocess.run(["ffmpeg", "-y", "-v", "error", *(["-t", os.environ["CLIPS_HASTA"]] if os.environ.get("CLIPS_HASTA") else []),
                                    "-i", str(f), "-vf", f"scale=-2:{h}", "-an", "-c:v", "libx264",
                                    "-preset", "veryfast", "-crf", "23", str(dst)], check=True)
            out.append({"id": vid, "titulo": f.name, "dur": 0})
    return out


def main(carpeta, desde=0, max_huecos=80, umbral=0.20, n_videos=8, urls=None, vdir=None, solo=False, hasta=900):
    from generar_clips_remotion import _nombre_personaje
    from clip_semantico import matriz
    carpeta = pathlib.Path(carpeta).resolve()
    nombre = _nombre_personaje(carpeta)
    prop = json.loads((carpeta / "05-montaje" / "relleno_propuesta.json").read_text(encoding="utf-8"))
    huecos = [h for h in prop if h["tipo"] in ("yt", "collage") and desde <= h["inicio"] < hasta][:max_huecos]
    print(f"{len(huecos)} huecos de clip YT entre {desde}s y {hasta}s")
    toks = [t for t in _norm(nombre).split() if len(t) > 2]
    cache = carpeta / "yt_busqueda"
    cache.mkdir(exist_ok=True)

    # 1) videos candidatos (consultas generales: el filtrado fino lo hace CLIP por fotograma)
    dados = _fuentes_dadas(urls, vdir, cache)
    vistos, cand = {v["id"] for v in dados}, list(dados)
    import identidad
    ficha = identidad.ficha(carpeta)
    base = " ".join(x for x in (nombre, ficha["apodo"]) if x) if ficha["apodo"] else identidad.completo(ficha)
    consultas = [] if solo else [f"{base} {x}" for x in dict.fromkeys([*ficha["videos"], "entrevista", "historia"])]      # según su oficio: conciertos, goles, discursos…
    for q in consultas:
        for v in buscar_videos(q, 12):
            if v["id"] not in vistos and identidad.es_de_el(ficha, v["titulo"], v["canal"], q if not ficha["tocayos"] else "") and any(t in _norm(v["titulo"]) for t in toks + _norm(ficha["apodo"]).split()[-1:]) and 20 <= v["dur"] <= 900:
                vistos.add(v["id"]); cand.append(v)
    cand = cand[:n_videos + len(dados)]
    print("videos:", [(v["id"], v["titulo"][:35], v["dur"]) for v in cand])

    # 2) fotogramas (1/s) de cada video, en 360p y con caché
    rutas, indice = [], []   # indice[k] = (id_video, segundo)
    for v in cand:
        mp4 = cache / f"{v['id']}_360.mp4"
        if not mp4.exists():
            subprocess.run([YT, "-f", "bv*[height<=360]/b[height<=360]", *(["--download-sections", f"*0-{os.environ['CLIPS_HASTA']}"] if os.environ.get("CLIPS_HASTA") else []), "-o", str(mp4), f"https://youtu.be/{v['id']}", "--no-warnings", "-q"], timeout=900)
        if not mp4.exists():
            continue
        d = cache / "frames" / v["id"]
        fr = sorted(d.glob("f_*.jpg")) if d.exists() else []
        if not fr:
            fr = fotogramas(mp4, d)
        for i, f in enumerate(fr):
            rutas.append(str(f)); indice.append((v["id"], i))
    print(f"{len(rutas)} fotogramas")
    if not rutas or not huecos:
        return

    # 3) un solo cálculo CLIP: todos los textos visuales contra todos los fotogramas
    textos = [visual_de(h["texto"], nombre) for h in huecos]
    import tele_referencia as tr      # tramos con un televisor dibujado en el video original: no se eligen
    M = matriz(textos + tr.TELE + tr.OTRO, rutas)
    S, T, O = M[:len(textos)], M[len(textos):len(textos) + len(tr.TELE)], M[len(textos) + len(tr.TELE):]
    con_tele = {k for k in range(len(rutas)) if max(f[k] for f in T) - max(f[k] for f in O) >= tr.MARGEN}
    print(f"{len(con_tele)} fotogramas con televisor: no se usan")

    # 4) reparto sin repetir tramos
    por_video = {}
    for k, (vid, i) in enumerate(indice):
        por_video.setdefault(vid, []).append(k)
    usados, elegidos = [], {}
    import clip_texto, letreros      # ventanas con un letrero ajeno escrito encima: no se eligen (se lee solo la que se va a usar)
    leidos, con_subt = {}, {}

    def con_letrero(vid, ks):
        if vid not in con_subt:
            con_subt[vid] = clip_texto.analizar_referencia(cache / f"{vid}_360.mp4", carpeta) == "todo"
        faltan = [k for k in ks if k not in leidos]
        if faltan:      # en tamaño completo: en las miniaturas de `frames` no se lee la letra pequeña
            a = indice[faltan[0]][1]
            with tempfile.TemporaryDirectory() as tmp:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a), "-i", str(cache / f"{vid}_360.mp4"), "-t", str(indice[faltan[-1]][1] - a + 1),
                                "-vf", "fps=2,scale=640:-2", "-q:v", "3", f"{tmp}/%03d.jpg"], check=True)
                fotos = sorted(pathlib.Path(tmp).glob("*.jpg"))
                r = letreros._leer(fotos) if fotos else {}
                malos = {a + n // 2 for n, f in enumerate(fotos) if letreros.es_letrero(r[str(f)], con_subt[vid])}
            leidos.update({k: indice[k][1] in malos for k in faltan})
        return {k for k in ks if leidos[k]}
    orden = sorted(range(len(huecos)), key=lambda j: huecos[j]["inicio"])
    for j in orden:
        h = huecos[j]
        largo = max(3, min(7, -int(-(h["fin"] - h["inicio"]) // 1)))
        while True:
            mejor = (-1.0, None, 0)
            for vid, ks in por_video.items():
                fila = [S[j][k] for k in ks]
                suma = sum(fila[:largo])
                for i in range(0, max(len(fila) - largo, 0) + 1):
                    if i:
                        suma += fila[i + largo - 1] - fila[i - 1]
                    if suma / largo > mejor[0] and not any(x in con_tele for x in ks[i:i + largo + 1]) and not any(vid == u[0] and i < u[2] + 8 and u[1] < i + largo + 8 for u in usados):
                        mejor = (suma / largo, vid, i)
            p, vid, i = mejor
            escritos = con_letrero(vid, por_video[vid][i:i + largo + 1]) if vid and p >= umbral else set()
            if not escritos:
                break
            con_tele |= escritos      # vetados: se busca la siguiente mejor ventana
        if vid and p >= umbral:
            usados.append((vid, i, i + largo))
            elegidos[j] = (vid, i, largo, p)
    print(f"{len(elegidos)} de {len(huecos)} huecos con tramo (umbral {umbral})")

    # 5) cortar: 720p solo de los videos usados (una descarga por video), ffmpeg para cada tramo
    destino = carpeta / "clips" / "google"
    destino.mkdir(parents=True, exist_ok=True)
    reg_p = destino / "_buscados.json"
    reg = json.loads(reg_p.read_text(encoding="utf-8")) if reg_p.exists() else {}
    for j, h in enumerate(huecos):      # un clip de una pasada anterior que hoy se descartaría por su letrero no se queda
        m = re.match(r"buscado_(.+)_(\d+)\.mp4$", reg.get(str(round(h["inicio"])), ""))
        if j not in elegidos and m and m[1] in por_video and con_letrero(m[1], por_video[m[1]][int(m[2]):int(m[2]) + 8]):
            reg.pop(str(round(h["inicio"])))
    for vid in sorted({e[0] for e in elegidos.values()}):
        mp4 = cache / f"{vid}_720.mp4"
        if not mp4.exists():
            subprocess.run([YT, "-f", "bv*[height<=720]/b[height<=720]", *(["--download-sections", f"*0-{os.environ['CLIPS_HASTA']}"] if os.environ.get("CLIPS_HASTA") else []), "-o", str(mp4), f"https://youtu.be/{vid}", "--no-warnings", "-q"], timeout=1200)
    hechos = 0
    for j, (vid, i, largo, p) in sorted(elegidos.items()):
        mp4 = cache / f"{vid}_720.mp4"
        if not mp4.exists():
            continue
        h = huecos[j]
        out = destino / f"buscado_{vid}_{i:04d}.mp4"
        import clip_texto
        try:
            filtro = clip_texto.filtro_referencia(mp4, carpeta)     # logo (y subtítulos, si el video los trae) tapados al cortar
        except Exception:
            filtro = "[0:v]null[o]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(i), "-i", str(mp4), "-t", f"{huecos[j]['fin'] - huecos[j]['inicio'] + 0.2:.2f}", "-an",
                        "-filter_complex", filtro, "-map", "[o]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", str(out)], check=True)
        try:
            clip_texto.tapar_en_sitio(out, mp4, carpeta)
        except Exception:
            pass
        reg[str(round(h["inicio"]))] = out.name
        hechos += 1
        print(f"  {h['inicio']:7.1f}s ← {vid} {i}-{i+largo}s afinidad {p:.3f} | {textos[j][:55]}")
    reg_p.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"listo: {hechos} clips en {destino}")
    __import__("conteo_clips").anotar(carpeta, huecos=len(huecos), encontrados=hechos)


if __name__ == "__main__":
    a = sys.argv
    g = lambda k, d: a[a.index(k) + 1] if k in a else d
    def lista(k):
        if k not in a:
            return []
        i, out = a.index(k) + 1, []
        while i < len(a) and not a[i].startswith("--"):
            out.append(a[i]); i += 1
        return out
    vd = lista("--videos-dir")
    main(a[1], float(g("--desde", 0)), int(g("--max", 80)), float(g("--umbral", 0.20)), int(g("--videos", 8)),
         urls=lista("--urls"), vdir=vd[0] if vd else None, solo="--solo-fuentes" in a, hasta=float(g("--hasta", 900)))

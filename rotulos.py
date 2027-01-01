"""Rótulos sobre lo que esté en pantalla: parentescos, fuentes y fechas cuando se mencionan; y sobre cada imagen,
de dónde sale (IMAGEN ILUSTRATIVA en las de banco, FOTO autor/web en las demás; las hechas con IA no llevan rótulo).
La lista queda en 05-montaje/timeline.json -> "rotulos" (se puede editar; borrarla para recalcular)."""
import json, re, subprocess, tempfile
from pathlib import Path

DURA = 3.5
ENTRA, SALE = 0.35, 0.6      # el rótulo entra deslizándose y se va desvaneciendo; antes desaparecía de golpe
QUEDA = 4.5                  # segundos que dura el tercio inferior, con la entrada y la salida
# sitios del tercio inferior, por turnos: abajo izquierda, abajo derecha, abajo centro, arriba centro -> (x, y, de qué lado entra)
LUGARES = (("W/24", "H-h-H/9", -1), ("W-w-W/24", "H-h-H/9", 1), ("(W-w)/2", "H-h-H/12", 0), ("(W-w)/2", "H/14", 0))
NOMBRE = r"((?:[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+(?: (?=[A-ZÁÉÍÓÚÑ]))?){2,4})"
REGLAS = (  # (patrón, título, texto fijo o None = el nombre capturado)
    (rf"\b[Ss]u padre,? (?:{NOMBRE})?", "SU PADRE", None),
    (rf"\b[Ss]u madre,? (?:{NOMBRE})?", "SU MADRE", None),
    (rf"\b[Ss]e casó con {NOMBRE}", "SE CASÓ CON", None),
    (r"\b[Tt]iene \w+ hijos\b|\b[Ss]us hijos\b", "SUS HIJOS", ""),
    (r"\bThe Athletic\b", "FUENTE", "The Athletic"),
    (r"\bSun[- ]Times\b", "FUENTE", "Chicago Sun-Times"),
    (r"\bdocumentos (?:judiciales|ante la justicia)\b", "FUENTE", "Documentos judiciales"),
)


def detectar(palabras):
    """palabras: [(inicio, fin, palabra)] -> [{"t", "fin", "titulo", "texto"}]"""
    texto, donde = "", []
    for t, _, w in palabras:
        donde.append((len(texto), t))
        texto += w + " "
    out = []
    for patron, titulo, fijo in REGLAS:
        for m in re.finditer(patron, texto):
            t = next(t for p, t in reversed(donde) if p <= m.start())
            valor = fijo if fijo is not None else (next((g for g in m.groups() if g), "") or "").strip()
            if not any(o["titulo"] == titulo and o["texto"] == valor and t - o["t"] < 40 for o in out):
                out.append({"t": round(t, 2), "fin": round(t + DURA, 2), "titulo": titulo, "texto": valor})
    meses = dict(zip("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
                     "ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split()))
    for m in re.finditer(rf"\b(\d{{1,2}}) de ({'|'.join(meses)})(?: del? (\d{{4}}))?", texto, re.I):
        t = next(t for p, t in reversed(donde) if p <= m.start())
        valor = " ".join(x for x in (m[1], meses[m[2].lower()], m[3]) if x)
        if not any(o["texto"] == valor and t - o["t"] < 40 for o in out):
            out.append({"t": round(t, 2), "fin": round(t + DURA, 2), "titulo": "FECHA", "texto": valor})
    out.sort(key=lambda o: o["t"])
    for a, b in zip(out, out[1:]):
        a["fin"] = min(a["fin"], b["t"])
    return out


def _dibujar_tercio(titulo, texto, ancho, destino):
    """Tercio inferior: franja de claqueta arriba, nombre en grande y una línea pequeña debajo (rotulos_ia.py)."""
    from PIL import Image, ImageDraw, ImageFont
    from numeros import FUENTE
    k = ancho / 1280
    a, b = ImageFont.truetype(FUENTE, int(30 * k)), ImageFont.truetype(FUENTE, int(17 * k))
    cuerpo = int(max(a.getlength(titulo), b.getlength(texto or " ")) + 44 * k)
    franja, alto = int(12 * k), int(78 * k)
    img = Image.new("RGBA", (cuerpo, alto), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, franja, cuerpo, alto), fill=(18, 32, 64, 235))
    d.rectangle((0, 0, cuerpo, franja), fill=(245, 245, 245, 255))
    for x in range(-franja, cuerpo + franja, int(franja * 1.6)):
        d.polygon([(x, franja), (x + franja // 2, 0), (x + int(franja * 1.1), 0), (x + int(franja * 0.6), franja)], fill=(18, 18, 22, 255))
    d.text((20 * k, franja + (alto - franja) * 0.38), titulo, font=a, fill="white", anchor="lm")
    if texto:
        d.text((20 * k, franja + (alto - franja) * 0.78), texto, font=b, fill=(196, 206, 224, 255), anchor="lm")
    img.save(destino)


def _dibujar(titulo, texto, ancho, destino, tercio=False):
    if tercio:
        return _dibujar_tercio(titulo, texto, ancho, destino)
    from PIL import Image, ImageDraw, ImageFont
    from numeros import FUENTE
    k = ancho / 1280
    a, b = ImageFont.truetype(FUENTE, int(30 * k)), ImageFont.truetype(FUENTE, int(42 * k))
    # una sola línea delgada: va en la esquina de arriba, donde no tapa lo escrito en planos y fichas
    a, b = ImageFont.truetype(FUENTE, int(20 * k)), ImageFont.truetype(FUENTE, int(24 * k))
    sep = int(14 * k) if texto else 0
    caja, alto = int(a.getlength(titulo) + (b.getlength(texto) if texto else 0) + sep + 38 * k), int(40 * k)
    img = Image.new("RGBA", (caja, alto), (0, 0, 0, 185))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, int(6 * k), alto), fill="#FFD400")
    d.text((22 * k, alto / 2), titulo, font=a, fill="#FFD400", anchor="lm")
    if texto:
        d.text((22 * k + a.getlength(titulo) + sep, alto / 2), texto, font=b, fill="white", anchor="lm")
    img.save(destino)


def _origen(carpeta, ruta, seg):
    """(título, texto) del rótulo de una imagen, o None si no lleva (clips de YouTube, planos, fotos propias)."""
    img = (seg or {}).get("imagen") or ""
    if not img.startswith("web_candidatas/"):
        return None
    ficha = (carpeta / img).with_suffix(".json")
    d = json.loads(ficha.read_text(encoding="utf-8")) if ficha.exists() else {}
    fuente, autor, lic = d.get("fuente", ""), re.sub(r"<[^>]+>", "", d.get("autor") or "").strip(), d.get("licencia") or ""
    if fuente in ("pexels", "pixabay"):
        return ("IMAGEN ILUSTRATIVA", "")
    web = re.sub(r"^https?://(www\.)?", "", d.get("pagina") or "").split("/")[0]
    texto = " · ".join(x for x in (autor[:32], lic) if x) if lic else web[:40]
    if not lic and re.search(r"pinterest|pinimg|blogspot|amazonaws|cloudfront|googleusercontent|wp\.com", web):
        return None   # son repositorios, no el origen de la foto
    return ("FOTO", texto) if texto else None


ROTULO_ORIGEN_FOTOS = False   # pedido del usuario (2026-12-24): sin "FOTO · autor · licencia" sobre las imágenes; los créditos van en la descripción (creditos.py)


def rotulos_de_imagen(carpeta, segmentos, en_pantalla=None):
    """en_pantalla: [(inicio, duración, ruta)] tal como lo arma el render. Sin ella se usa el timeline."""
    if not ROTULO_ORIGEN_FOTOS:
        return []

    def clip(s):
        return Path(s.get("clip_path") or carpeta / "03-imagenes" / f"imagen_{s.get('type')}_{s.get('segment_id')}.mp4")
    por_clip = {clip(s).resolve(): s for s in segmentos if s.get("imagen")}
    if en_pantalla is None:
        en_pantalla = [(s["start_seconds"], s["end_seconds"] - s["start_seconds"], clip(s)) for s in segmentos if s.get("imagen")]
    out = []
    for t, dur, ruta in en_pantalla:
        ruta = Path(ruta).resolve()
        rotulo = _origen(carpeta, ruta, por_clip.get(ruta))
        if rotulo:
            out.append({"t": round(t, 2), "fin": round(t + dur - 0.04, 2), "titulo": rotulo[0], "texto": rotulo[1], "abajo": True})
    return out


def numeros_sin_repetir(nums, rots):
    """Manda el rótulo de abajo a la izquierda: si hay uno en pantalla, la cifra grande no se pinta (aunque sea otro número). Nunca dos textos a la vez."""
    return [n for n in nums if not any(n["t"] < r["fin"] and n["fin"] > r["t"] for r in rots)]


def _solo_el(carpeta, rutas):
    """{ruta: True si en esa foto hay UNA cara y es la del protagonista}. Se mira una vez por foto (05-montaje/caras_rotulos.json)."""
    import caras_protagonista
    f = carpeta / "05-montaje" / "caras_rotulos.json"
    memo = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    clave = {r: f"{Path(r).name}|{(carpeta / r).stat().st_size}" for r in set(rutas) if (carpeta / r).exists()}
    faltan = [r for r, k in clave.items() if k not in memo]
    if faltan:
        try:
            caras = subprocess.run([str(caras_protagonista.RAIZ / "leer_caras"), *(str(carpeta / r) for r in faltan)], capture_output=True, text=True, check=True).stdout
            cuantas = {Path(l.partition("\t")[0]).name: len([c for c in l.partition("\t")[2].split(";") if c.strip()]) for l in caras.splitlines()}
            d = caras_protagonista.parecidos(carpeta, [carpeta / r for r in faltan])
            for r in faltan:
                n = Path(r).name
                memo[clave[r]] = bool(d) and cuantas.get(n) == 1 and d["cuadros"].get(n, 0) >= d["limite"]
            f.write_text(json.dumps(memo, ensure_ascii=False, indent=0), encoding="utf-8")
        except Exception as e:      # sin guardar: la próxima vez se vuelve a mirar
            print(f"  ⚠ rótulos: no se pudieron comparar las caras ({str(e)[:100]})")
    return {r: memo.get(k, False) for r, k in clave.items()}


def sin_nombre_ajeno(carpeta, segmentos, rots):
    """El nombre de otra persona solo se escribe sobre una imagen buscada para ESA persona. Sobre un clip o una foto del protagonista parecería
    que él es ella («LILA MORILLO, ESPOSA DEL CANTANTE» sobre el Puma). Fechas, cifras y el nombre del protagonista no cambian."""
    import identidad, validar_fotos
    f = carpeta / "05-montaje" / "identidad.json"
    d = {"nombre": "", "apodo": "", "oficio": "", **(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {})}
    suyo = set(identidad.llano(f"{d['nombre']} {d['apodo']} de la los las el y").split())
    tr = carpeta / "05-montaje" / "tramos.json"
    gente = [t.get("busqueda") for t in (json.loads(tr.read_text(encoding="utf-8")) if tr.exists() else []) if t.get("persona") in ("familiar", "otra")]
    gente += [f"{s.get('mencion', '')} {s.get('busqueda', '')}" for s in segmentos if s.get("persona") in ("familiar", "otra")]
    conocidos = {n for q in gente for n in validar_fotos.nombres_propios(q, d)}

    def ajeno(r):
        """Nombres de otra persona que lleva el rótulo; vacío si es una fecha, una cifra o el protagonista."""
        texto = r["texto"] if r["titulo"] in ("SU PADRE", "SU MADRE", "SE CASÓ CON") else r["titulo"]
        w = {x for x in identidad.llano(texto).split() if x not in suyo and len(x) > 2}
        if r.get("de") == "otra" and not r.get("persona"):      # «53 AÑOS, EDAD AL MORIR», «LA MADRE»: dato de otra persona
            return w | {"(dato de otra persona)"}
        return w if r.get("persona") or (r.get("persona") is None and w & conocidos) else set()

    def debajo(r, w):
        return next((s for s in segmentos if s.get("type") == "imagen_web" and s["start_seconds"] <= r["t"] + 0.6 and s["end_seconds"] >= r["t"] + 1.5
                     and "(no se halló" not in (s.get("ia_prompt") or "") and w & set(identidad.llano(f"{s.get('mencion', '')} {s.get('busqueda', '')}").split())), None)
    def confirmada(s):
        """¿La página de donde salió esa foto habla de esa persona? Sin ficha de origen no se puede saber: vale."""
        exige = validar_fotos.exigencia(s.get("busqueda", ""), s.get("persona", ""), d) if d["nombre"] else None
        o = validar_fotos.origen(carpeta / s["imagen"]) if s.get("imagen") else ("", "")
        return not exige or not any(o) or exige(*o)

    pares = [(r, w, debajo(r, w) if w else None) for r in rots for w in [ajeno(r)]]
    solo = _solo_el(carpeta, [s["imagen"] for _, _, s in pares if s and s.get("imagen")])
    out = []
    for r, w, s in pares:
        if not w:
            out.append(r)
        elif s and not solo.get(s.get("imagen")) and confirmada(s):
            out.append({**r, "fin": min(r["fin"], round(s["end_seconds"], 2))})
    return out


def durar(rots, segmentos):
    """El tercio inferior dura QUEDA segundos, sin pisar al rótulo siguiente ni meterse en un plano animado (ya trae su texto)."""
    planos = [s["start_seconds"] for s in segmentos if s.get("type") == "plano_animado"]
    out = []
    for r in rots:
        if r.get("tercio") and abs(r["fin"] - r["t"] - DURA) < 0.05:      # si alguien le puso otra duración, se respeta
            tope = min([x["t"] - 0.2 for x in rots if x["t"] > r["t"]] + [p for p in planos if p > r["t"]] + [r["t"] + QUEDA])
            r = {**r, "fin": round(max(tope, r["t"] + 1), 2)}
        out.append(r)
    return out


def colocar(carpeta, rots):
    """El sitio de cada tercio inferior: va rotando por LUGARES. Durante la opinión se queda abajo a la izquierda (arriba y a la derecha ya hay algo)."""
    f = carpeta / "opinion_tramo.json"
    op = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    turno, out = 0, []
    for r in rots:
        if r.get("tercio"):
            en_op = op and r["t"] < op["fin"] and r["fin"] > op["inicio"]
            r = {**r, "lugar": 0 if en_op else turno % len(LUGARES)}
            turno += 1
        out.append(r)
    return out


def lista_rotulos(carpeta):
    """Los rótulos del video (los mismos que pone el render): timeline.json -> "rotulos"; si no existen se calculan y se guardan.
    El dashboard los usa para mostrarlos sobre cada card. -> (data, lista) o (data, None) si no hay con qué calcularlos."""
    carpeta = Path(carpeta).resolve()
    ruta = carpeta / "05-montaje" / "timeline.json"
    data = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    srt = next(iter(sorted(carpeta.glob("*.srt"))), None)
    if "rotulos" not in data and (carpeta / "05-montaje" / "tramos.json").exists():
        import rotulos_ia           # timeline nuevo: rótulos por IA en el segundo exacto (nombres, años, montos)
        data["rotulos"] = rotulos_ia.generar(carpeta)
        if ruta.exists():
            ruta.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if "rotulos" not in data:
        if not srt:
            return data, None
        import generar_timeline_atlas as atlas
        data["rotulos"] = detectar(atlas.palabras(atlas.parse_srt(str(srt))))
        if ruta.exists():
            ruta.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    segs = data.get("visual_timeline", [])
    return data, colocar(carpeta, sin_nombre_ajeno(carpeta, segs, durar(data["rotulos"], segs)))


def poner(carpeta, video, en_pantalla=None):
    carpeta, video = Path(carpeta).resolve(), Path(video).resolve()
    ruta = carpeta / "05-montaje" / "timeline.json"
    data, _lst = lista_rotulos(carpeta)
    if _lst is None:
        return 0
    info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                                               "stream=width:format=duration", "-of", "json", str(video)]))
    ancho, dur = info["streams"][0]["width"], float(info["format"]["duration"])
    lista = [r for r in _lst if r["t"] < dur - 0.5]
    tramo = carpeta / "opinion_tramo.json"
    op = json.loads(tramo.read_text()) if tramo.exists() else None
    if op and op["inicio"] < dur - 0.5:   # que se sepa quién habla: rótulo durante toda la opinión, arriba a la derecha
        lista.append({"t": op["inicio"], "fin": op["fin"], "titulo": "OPINIÓN DEL CREADOR DEL CANAL", "texto": "", "derecha": True})
    else:
        op = None
    lista += [r for r in rotulos_de_imagen(carpeta, data.get("visual_timeline", []), en_pantalla)
              if r["t"] < dur - 0.5 and not (op and r["t"] < op["fin"] and r["fin"] > op["inicio"])]
    if not lista:
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        cmd, grafo, prev = ["ffmpeg", "-y", "-v", "error", "-i", str(video)], [], "0:v"
        grupos = {}   # un solo dibujo por rótulo distinto: con cientos de imágenes no se abren cientos de entradas
        tercios = [r for r in lista if r.get("tercio")]
        for r in lista:
            if r.get("tercio"):
                continue
            lugar = "W-w-W/50:H-h-H/30" if r.get("abajo") else "W-w-W/50:H/40" if r.get("derecha") else "W/50:H/40"
            grupos.setdefault((r["titulo"], r["texto"], lugar), []).append(f"between(t,{r['t']},{r['fin']})")
        for i, ((titulo, texto_r, lugar), cuando) in enumerate(grupos.items()):
            _dibujar(titulo, texto_r, ancho, f"{tmp}/{i}.png")
            __import__("estilos").rotulo(f"{tmp}/{i}.png", carpeta)
            cmd += ["-i", f"{tmp}/{i}.png"]
            grafo.append(f"[{prev}][{i + 1}:v]overlay={lugar}:enable='{'+'.join(cuando)}'[v{i}]")
            prev = f"v{i}"
        n = len(grupos)
        for j, r in enumerate(tercios):      # cada uno con su entrada, su salida y su sitio
            dura = r["fin"] - r["t"]
            entra, sale = min(ENTRA, dura / 4), min(SALE, dura / 3)
            x, y, lado = LUGARES[r["lugar"]]
            frena = f"pow(max(0,1-(t-{r['t']})/{entra:.2f}),2)"
            x, y = (f"{x}+({lado})*W/20*{frena}", y) if lado else (x, f"{y}{'-' if y == 'H/14' else '+'}H/20*{frena}")
            _dibujar(r["titulo"], r["texto"], ancho, f"{tmp}/t{j}.png", True)
            __import__("estilos").rotulo(f"{tmp}/t{j}.png", carpeta)
            cmd += ["-loop", "1", "-framerate", "30", "-t", f"{dura:.2f}", "-i", f"{tmp}/t{j}.png"]
            grafo.append(f"[{n + j + 1}:v]format=rgba,fade=t=in:st=0:d={entra:.2f}:alpha=1,fade=t=out:st={dura - sale:.2f}:d={sale:.2f}:alpha=1,setpts=PTS+{r['t']}/TB[r{j}]")
            grafo.append(f"[{prev}][r{j}]overlay=x='{x}':y='{y}':eof_action=pass:enable='between(t,{r['t']},{r['fin']})'[w{j}]")
            prev = f"w{j}"
        clip = next((carpeta / f"opinion_video.{e}" for e in ("mp4", "mov", "m4v") if (carpeta / f"opinion_video.{e}").exists()), None)
        if op and clip:   # recuadro tuyo hablando, abajo a la derecha, sincronizado con tu audio
            k = len(grupos) + len(tercios) + 1
            cmd += ["-i", str(clip)]
            ancho_pip = int(ancho * 0.27) // 2 * 2
            grafo.append(f"[{k}:v]setpts=PTS-STARTPTS+{op['inicio']}/TB,scale={ancho_pip}:-2,pad=iw+8:ih+8:4:4:white[pip]")
            grafo.append(f"[{prev}][pip]overlay=W-w-W/40:H-h-H/30:eof_action=pass:enable='between(t,{op['inicio']},{op['fin']})'[vpip]")
            prev = "vpip"
        salida = video.with_name(video.stem + "_rot.mp4")
        subprocess.run(cmd + ["-filter_complex", ";".join(grafo), "-map", f"[{prev}]", "-map", "0:a?", "-c:a", "copy",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                              "-movflags", "+faststart", str(salida)], check=True)
        salida.replace(video)
    return len(lista)

#!/usr/bin/env python3
"""Tu opinión con tu voz clonada, dentro del audio del narrador.

  python3 voz_opinion.py clonar ~/Downloads/mi_voz.mp3   (una sola vez)
  python3 voz_opinion.py estado
  python3 voz_opinion.py generar <nicho>/<personaje>/    (reemplaza a tts_single.py)

`generar` busca en el guion el párrafo guardado en opinion.md, manda lo de antes
y lo de después a la voz del canal, el párrafo a tu voz, y une todo en un MP3.
"""
import hashlib, json, pathlib, re, subprocess, sys, time, uuid, urllib.request

import tts_single

VOZ_MIA = pathlib.Path.home() / ".ai33_voice_mia"
KEY = pathlib.Path.home() / ".ai33_key"
CONFIG = pathlib.Path(__file__).parent / "_config"
PAUSA = 0.4  # segundos de silencio antes y después de la opinión
UNION = 0.5  # pausa entre las 2 partes del narrador (más los bordes ≈ 0,6 s, la pausa normal entre párrafos)
DISTINTA = 1.15  # una parte suena a otra voz si su tono normal se aleja más de esto de la otra


def salir(msg):
    print(f"⛔ {msg}")
    sys.exit(1)


def clonar(ruta):
    muestra = pathlib.Path(ruta).expanduser()
    if not muestra.is_file():
        salir(f"No existe el archivo: {muestra}")
    if muestra.stat().st_size > 10 * 1024 * 1024:
        salir("La muestra pesa más de 10 MB.")
    if VOZ_MIA.exists():
        salir(f"Ya hay una voz guardada en {VOZ_MIA}. Borra ese archivo si quieres crear otra.")
    b = uuid.uuid4().hex
    cuerpo = (f'--{b}\r\nContent-Disposition: form-data; name="voice_name"\r\n\r\nMi voz\r\n'
              f'--{b}\r\nContent-Disposition: form-data; name="audio_file"; filename="mi_voz{muestra.suffix}"\r\n'
              'Content-Type: audio/mpeg\r\n\r\n').encode() + muestra.read_bytes() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request("https://api.ai33.pro/v3/text-to-speech/voice-clone", data=cuerpo, method="POST",
                                 headers={"xi-api-key": KEY.read_text().strip(),
                                          "Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=180) as r:
        resp = json.loads(r.read().decode())
    voz = str((resp.get("data") or {}).get("voice_id") or "")
    if not resp.get("success") or not voz:
        salir(f"ai33pro no creó la voz: {resp}")
    VOZ_MIA.write_text(f"clone_{voz}")
    print(f"✅ Voz creada: clone_{voz} (guardada en {VOZ_MIA})")


def partir(guion, opinion):
    """Devuelve (antes, opinión, después). El párrafo debe aparecer exactamente una vez."""
    patron = r"\s+".join(map(re.escape, opinion.split()))
    hallazgos = list(re.finditer(patron, guion))
    if not opinion.split() or len(hallazgos) != 1:
        salir(f"El párrafo de opinion.md aparece {len(hallazgos) if opinion.split() else 0} veces en el guion; debe aparecer una.")
    m = hallazgos[0]
    return guion[:m.start()].strip(), m.group().strip(), guion[m.end():].strip()


def revisar(texto):
    import validar_guion_tts
    malas = validar_guion_tts.errores_etiquetas(texto) + validar_guion_tts.errores_ingles(texto)
    if malas:
        salir("Etiqueta de emoción demasiado larga (el tono se arrastra y salta):\n  " + "\n  ".join(malas[:5]))
    if webs := validar_guion_tts.errores_web(texto):
        salir("El guion lee direcciones de internet y en voz alta no se entienden: " + ", ".join(sorted(set(webs))) + ". Cámbialas por el nombre del medio (ej.: «según un medio chileno»).")
    if re.search(r"\b\d+\b", texto):
        salir("Hay números en dígitos: escríbelos en letras.")
    for linea in texto.splitlines():
        if re.match(r"^(B[1-9]\s*[—–-]|\[.+\]$)", linea.strip()):
            salir(f"Queda una línea que no es narración: {linea.strip()[:60]}")


def voz_del_canal(nicho):
    cfg = CONFIG / f"{nicho}.json"
    if cfg.exists():
        return json.loads(cfg.read_text()).get("voz", {}).get("voice_id", "")
    return ""


def sintetizar(texto, voz, destino):
    """Genera una parte; si ya existe con el mismo texto y voz, no vuelve a gastar créditos."""
    marca = destino.with_suffix(".sha")
    firma = hashlib.sha1(f"{voz}\n{texto}".encode()).hexdigest()
    if destino.exists() and marca.exists() and marca.read_text() == firma:
        print(f"✓ {destino.name} ya estaba generado")
        return
    if destino.exists():      # un audio ya pagado no se pisa: se guarda
        viejo = destino.parent.parent / "_backup" / "partes_voz"
        viejo.mkdir(parents=True, exist_ok=True)
        destino.replace(viejo / f"{destino.stem}_{time.strftime('%Y%m%d_%H%M%S')}.mp3")
        marca.unlink(missing_ok=True)
    cfg = tts_single.PROVIDERS["AI33"]
    cfg.pop("_canal_voice_id", None)
    if voz:
        cfg["_canal_voice_id"] = voz
    if not tts_single.run_tts("AI33", texto, str(destino)):
        salir(f"ai33pro no generó {destino.name}. No se usó otra voz. Vuelve a correr el comando.")
    marca.write_text(firma)


def trozos(texto, tope=10**9):
    """Un solo envío (lo usa la prueba de 5 minutos). El video completo va en 2 partes: en_dos()."""
    out = [""]
    for linea in texto.split("\n"):
        if out[-1].strip() and len(out[-1]) + len(linea) > tope:
            out.append("")
        out[-1] += linea + "\n"
    return [t.strip() for t in out if t.strip()]


def en_dos(texto):
    """El guion en 2 partes parecidas, cortado entre párrafos (pedido del usuario, 2026-12-31). No separa una pregunta de su respuesta."""
    ps = [p.strip() for p in re.split(r"\n\s*\n", texto) if p.strip()]
    if len(ps) < 2:
        return [texto.strip()] if texto.strip() else []
    total, van, mejor = sum(map(len, ps)), 0, None
    for k, p in enumerate(ps[:-1], 1):
        van += len(p)
        costo = abs(van - total / 2) + (total if p.endswith("?") else 0)
        if mejor is None or costo < mejor[0]:
            mejor = (costo, k)
    return ["\n\n".join(ps[:mejor[1]]), "\n\n".join(ps[mejor[1]:])]


def misma_velocidad(tmp):
    """Las 2 partes y los párrafos regrabados van a la misma velocidad: la primera vez se anota; después se repite."""
    import os
    f = pathlib.Path(tmp) / "velocidad.txt"
    if f.exists() and not os.environ.get("TTS_SPEED"):
        tts_single.SPEED = f.read_text().strip()
    elif f.parent.is_dir():
        f.write_text(str(tts_single.SPEED))


def video_opinion(c):
    """<carpeta>/opinion_video.mp4|mov: tú leyendo el párrafo de opinion.md (opcional)."""
    return next((c / f"opinion_video.{e}" for e in ("mp4", "mov", "m4v") if (c / f"opinion_video.{e}").exists()), None)


def duracion(ruta):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)]))


def volumen(ruta):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(ruta), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    vals = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(vals[-1]) if vals else None


def _bordes(ruta):
    """(dónde empieza a hablar, dónde termina) dentro de una parte: para que la unión tenga una pausa normal."""
    import voz_rara
    n = duracion(ruta)
    s = voz_rara._silencios(ruta, 0, n, 0.05)
    a = s[0][1] if s and s[0][0] < 0.05 else 0.0
    b = s[-1][0] if s and s[-1][1] > n - 0.08 else n
    return (max(0.0, a - 0.03), min(n, b + 0.05)) if b - a > 0.5 else (0.0, n)


def unir(partes, i_opinion, salida):
    """Une las partes: la opinión al volumen del narrador, y las partes del narrador al mismo volumen entre sí y con una pausa normal.
    Devuelve el segundo en que empieza cada parte."""
    vols = [volumen(p) for p in partes]
    ref = [v for i, v in enumerate(vols) if i != i_opinion and v is not None]
    cmd, filtros, inicios, t = ["ffmpeg", "-y", "-v", "error"], [], [], 0.0
    narra = lambda i: 0 <= i < len(partes) and i != i_opinion
    for i, p in enumerate(partes):
        cmd += ["-i", str(p)]
        f, largo = f"[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono", duracion(p)
        inicios.append(t)
        if i == i_opinion:
            ganancia = max(-12, min(12, sum(ref) / len(ref) - vols[i])) if ref and vols[i] is not None else 0
            ms = int(PAUSA * 1000)
            f += f",volume={ganancia:.2f}dB,alimiter=limit=0.95:level=false,adelay={ms},apad=pad_dur={PAUSA}"
            largo += 2 * PAUSA
        elif narra(i - 1) or narra(i + 1):
            a, b = _bordes(p)
            a, b = (a if narra(i - 1) else 0.0), (b if narra(i + 1) else largo)
            f += f",atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS"
            dif = ref[0] - vols[i] if vols[i] is not None else 0
            if abs(dif) > 0.3:
                f += f",volume={max(-6, min(6, dif)):.2f}dB,alimiter=limit=0.95:level=false"
            largo = b - a
            if narra(i + 1):
                f += f",apad=pad_dur={UNION}"
                largo += UNION
        t += largo
        filtros.append(f + f"[a{i}]")
    filtros.append("".join(f"[a{i}]" for i in range(len(partes))) + f"concat=n={len(partes)}:v=0:a=1[out]")
    tmp = salida.with_name("_uniendo.mp3")
    subprocess.run(cmd + ["-filter_complex", ";".join(filtros), "-map", "[out]", "-b:a", "192k", str(tmp)], check=True)
    tmp.replace(salida)
    return inicios


def avisar_tono(c, partes, i_opinion, inicios):
    """Apenas llega el audio: ¿la voz cambia de tono dentro de una parte, o una parte suena distinta de la otra? Solo avisa."""
    import voz_rara
    m = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    print("🔎 Revisando el tono de la voz…", flush=True)
    datos = [(i, *voz_rara.agudos(p)) for i, p in enumerate(partes) if i != i_opinion]
    normales = [n for _, n, _ in datos if n]
    avisos = []
    if len(normales) > 1 and max(normales) > DISTINTA * min(normales):
        i, n, _ = datos[-1]
        avisos.append(f"La segunda parte de la voz (desde {m(inicios[i])}) suena más {'aguda' if n > normales[0] else 'grave'} que la primera: escucha la unión")
    if puntos := [m(inicios[i] + a) for i, _, tramos in datos for a, _ in tramos]:
        avisos.append("La voz cambia de tono en " + ", ".join(puntos))
    f = c / "_partes_voz" / "aviso_tono.json"
    f.write_text(json.dumps({"audio": (c / f"{c.name}.mp3").stat().st_size, "partes": [a for a in avisos if a.startswith("La segunda")]}, ensure_ascii=False), encoding="utf-8")
    for a in avisos:
        print("⚠ " + a, flush=True)
    if not avisos:
        print("✓ La voz no cambia de tono", flush=True)
    else:
        aviso = json.dumps(" · ".join(avisos)[:200], ensure_ascii=False)
        subprocess.run(["osascript", "-e", f'display notification {aviso} with title "Voz de {c.name}" sound name "Glass"'], capture_output=True)


def generar(carpeta, rehacer=False):
    c = pathlib.Path(carpeta).resolve()
    guion_txt, op = c / f"{c.name}.txt", c / "opinion.md"
    import opciones_video
    con_opinion = opciones_video.puesta(c, "opinion")
    if con_opinion and not VOZ_MIA.exists():
        salir("Falta tu voz clonada. Corre primero: python3 voz_opinion.py clonar <tu_audio.mp3>")
    if not guion_txt.exists() or (con_opinion and not op.exists()):
        salir(f"Faltan {guion_txt.name} u opinion.md en {c}")
    salida = c / f"{c.name}.mp3"
    if salida.exists() and not rehacer:
        salir(f"{salida.name} ya existe. Usa --confirmar para sobrescribirlo.")
    texto_guion = guion_txt.read_text(encoding="utf-8").strip()
    antes, mia, despues = partir(texto_guion, op.read_text(encoding="utf-8").strip()) if con_opinion else (texto_guion, "", "")
    revisar("\n".join([antes, mia, despues]))
    import checklist_monetizacion
    checklist_monetizacion.exigir_voz(c)
    tmp = c / "_partes_voz"
    tmp.mkdir(exist_ok=True)
    narrador, propia = tts_single.voz_por_canal(c) or voz_del_canal(__import__('nombres').nicho(c)), VOZ_MIA.read_text().strip() if con_opinion else ""
    misma_velocidad(tmp)
    partes, i_opinion = [], -1
    video = video_opinion(c)
    # 2 partes del narrador: con opinión ya son dos (antes y después); sin ella, el guion se parte por la mitad
    dos = lambda t, otro: trozos(t) if otro else en_dos(t)
    bloques = [(f"1_antes_{k:02d}", t, narrador) for k, t in enumerate(dos(antes, despues), 1)] + ([("2_opinion", mia, propia)] if con_opinion else []) + \
              [(f"3_despues_{k:02d}", t, narrador) for k, t in enumerate(dos(despues, antes), 1)]
    cuantas, va = sum(n != "2_opinion" for n, _, _ in bloques), 0
    for nombre, texto, voz in bloques:
        destino = tmp / f"{nombre}.mp3"
        if nombre == "2_opinion":
            i_opinion = len(partes)
            if video:   # tu video leyendo la opinión: se usa tu audio real, así labios y voz coinciden
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn", "-b:a", "192k", str(destino)], check=True)
                destino.with_suffix(".sha").unlink(missing_ok=True)
            else:
                sintetizar(texto, voz, destino)
        else:
            va += 1
            print(f"→ Parte {va} de {cuantas}: {len(texto)} caracteres", flush=True)
            sintetizar(texto, voz, destino)      # una sola vez; si la 2 falla, la 1 queda guardada y no se vuelve a pagar
        partes.append(destino)
    inicios = unir(partes, i_opinion, salida)
    try:
        avisar_tono(c, partes, i_opinion, inicios)
    except Exception as e:      # el audio ya está pagado y listo: que falle la revisión no puede perderlo
        print(f"⚠ No pude revisar el tono: {e}", flush=True)
    if not con_opinion:
        (c / "opinion_tramo.json").unlink(missing_ok=True)
        print(f"✅ Audio listo, sin opinión: {salida}")
        return
    inicio = inicios[i_opinion] + PAUSA
    (c / "opinion_tramo.json").write_text(json.dumps({"inicio": round(inicio, 2), "fin": round(inicio + duracion(partes[i_opinion]), 2)}))
    print(f"✅ Audio listo con tu opinión en tu voz: {salida}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["clonar"] and len(a) == 2:
        clonar(a[1])
    elif a == ["estado"]:
        print(f"Tu voz: {VOZ_MIA.read_text().strip()}" if VOZ_MIA.exists() else "PENDIENTE: falta grabar y clonar tu voz.")
    elif a[:1] == ["generar"] and len(a) >= 2:
        generar(a[1], "--confirmar" in a)
    else:
        print(__doc__)
        sys.exit(1)

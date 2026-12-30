#!/usr/bin/env python3
"""Tu opinión con tu voz clonada, dentro del audio del narrador.

  python3 voz_opinion.py clonar ~/Downloads/mi_voz.mp3   (una sola vez)
  python3 voz_opinion.py estado
  python3 voz_opinion.py generar <nicho>/<personaje>/    (reemplaza a tts_single.py)

`generar` busca en el guion el párrafo guardado en opinion.md, manda lo de antes
y lo de después a la voz del canal, el párrafo a tu voz, y une todo en un MP3.
"""
import hashlib, json, pathlib, re, subprocess, sys, uuid, urllib.request

import tts_single

VOZ_MIA = pathlib.Path.home() / ".ai33_voice_mia"
KEY = pathlib.Path.home() / ".ai33_key"
CONFIG = pathlib.Path(__file__).parent / "_config"
PAUSA = 0.4  # segundos de silencio antes y después de la opinión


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
    cfg = tts_single.PROVIDERS["AI33"]
    cfg.pop("_canal_voice_id", None)
    if voz:
        cfg["_canal_voice_id"] = voz
    if not tts_single.run_tts("AI33", texto, str(destino)):
        salir(f"ai33pro no generó {destino.name}. No se usó otra voz. Vuelve a correr el comando.")
    marca.write_text(firma)


def trozos(texto, tope=10**9):
    """Por defecto TODO el texto va en un solo envío a ai33 (como siempre se ha hecho). El parámetro `tope` solo sirve para partir si algún día hace falta."""
    out = [""]
    for linea in texto.split("\n"):
        if out[-1].strip() and len(out[-1]) + len(linea) > tope:
            out.append("")
        out[-1] += linea + "\n"
    return [t.strip() for t in out if t.strip()]


def sintetizar_revisado(texto, voz, destino, ref):
    """Genera UNA vez y revisa el tono. Si salta a otra voz solo AVISA: no se reintenta ni se gasta más (regla del usuario: prohibido reintentar)."""
    import verificar_voz
    sintetizar(texto, voz, destino)
    normal, malos = verificar_voz.revisar_tono(destino, ref)
    if malos or (ref and normal > 1.35 * ref):
        print(f"⚠ {destino.name}: la voz pudo cambiar de tono en algún punto. No se rehízo nada: escúchalo antes de seguir.")
    return ref or normal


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


def unir(partes, i_opinion, salida):
    """Une las partes igualando el volumen de la opinión al del narrador."""
    ref = [v for i, p in enumerate(partes) if i != i_opinion for v in [volumen(p)] if v is not None]
    mio = volumen(partes[i_opinion])
    ganancia = max(-12, min(12, sum(ref) / len(ref) - mio)) if ref and mio is not None else 0
    cmd, filtros = ["ffmpeg", "-y", "-v", "error"], []
    for i, p in enumerate(partes):
        cmd += ["-i", str(p)]
        f = f"[{i}:a]aresample=44100,aformat=channel_layouts=mono"
        if i == i_opinion:
            ms = int(PAUSA * 1000)
            f += f",volume={ganancia:.2f}dB,alimiter=limit=0.95:level=false,adelay={ms},apad=pad_dur={PAUSA}"
        filtros.append(f + f"[a{i}]")
    filtros.append("".join(f"[a{i}]" for i in range(len(partes))) + f"concat=n={len(partes)}:v=0:a=1[out]")
    tmp = salida.with_name("_uniendo.mp3")
    subprocess.run(cmd + ["-filter_complex", ";".join(filtros), "-map", "[out]", "-b:a", "192k", str(tmp)], check=True)
    tmp.replace(salida)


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
    partes, i_opinion, ref = [], -1, None
    video = video_opinion(c)
    bloques = [(f"1_antes_{k:02d}", t, narrador) for k, t in enumerate(trozos(antes), 1)] + ([("2_opinion", mia, propia)] if con_opinion else []) + \
              [(f"3_despues_{k:02d}", t, narrador) for k, t in enumerate(trozos(despues), 1)]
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
            ref = sintetizar_revisado(texto, voz, destino, ref)
        partes.append(destino)
    unir(partes, i_opinion, salida)
    if not con_opinion:
        (c / "opinion_tramo.json").unlink(missing_ok=True)
        print(f"✅ Audio listo, sin opinión: {salida}")
        return
    inicio = sum(duracion(x) for x in partes[:i_opinion]) + PAUSA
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

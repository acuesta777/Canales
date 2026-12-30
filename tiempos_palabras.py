"""Segundo real de cada palabra: Whisper (local) escucha el mp3 del video y sus tiempos se pegan a las palabras del .srt.
El texto sigue siendo el del .srt. Se escucha una vez por audio (05-montaje/whisper_palabras.json).
Si algo falla, quedan los tiempos estimados de siempre."""
import difflib, json, pathlib, subprocess, tempfile, unicodedata


def _n(w):
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if c.isalnum() and not unicodedata.combining(c))


def escuchar(audio, cache):
    huella = [audio.stat().st_size, int(audio.stat().st_mtime)]
    if cache.exists():
        d = json.loads(cache.read_text(encoding="utf-8"))
        if d["audio"] == huella:
            return d["palabras"]
    print("  🎧 Whisper escuchando el audio completo (una sola vez por video, unos 13 min con 21 de audio)…", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["whisper", str(audio), "--model", "small", "--language", "es", "--word_timestamps", "True",
                        "--output_format", "json", "--output_dir", tmp, "--fp16", "False"], check=True, capture_output=True, timeout=7200)
        segs = json.loads((pathlib.Path(tmp) / f"{audio.stem}.json").read_text(encoding="utf-8"))["segments"]
    palabras = [[w["start"], w["end"], w["word"].strip()] for s in segs for w in s.get("words", [])]
    cache.parent.mkdir(exist_ok=True)
    cache.write_text(json.dumps({"audio": huella, "palabras": palabras}, ensure_ascii=False), encoding="utf-8")
    return palabras


def alinear(entradas, oidas):
    """Pone en cada entrada `tiempos`: [(inicio, fin)] por palabra de su texto."""
    mias = []                                   # [entrada, palabra, inicio, fin, exacta]
    for e in entradas:
        ws = e["text"].split()
        total = sum(len(w) + 1 for w in ws) or 1
        t = e["start"]
        for w in ws:
            d = (e["end"] - e["start"]) * (len(w) + 1) / total
            mias.append([e, w, t, t + d, False])
            t += d
    m = difflib.SequenceMatcher(None, [_n(x[1]) for x in mias], [_n(w[2]) for w in oidas], autojunk=False)
    for bloque in m.get_matching_blocks():
        for k in range(bloque.size):
            yo, (a, b, _) = mias[bloque.a + k], oidas[bloque.b + k]
            if abs(yo[2] - a) <= 5:             # más lejos es un emparejamiento equivocado
                yo[2], yo[3], yo[4] = a, b, True
    previo = 0.0
    for i, x in enumerate(mias):                # las no oídas (cifras escritas distinto…) entre sus vecinas, sin retroceder
        if not x[4]:
            sig = next((y[2] for y in mias[i + 1:i + 8] if y[4]), None)
            x[2] = max(previo, x[2] if sig is None else min(x[2], sig))
            x[3] = max(x[2], x[3] if sig is None else min(x[3], sig))
        x[2] = max(x[2], previo)
        x[3] = max(x[3], x[2])
        previo = x[2]
    for e in entradas:
        e["tiempos"] = []
    for e, _, a, b, _ in mias:
        e["tiempos"].append((a, b))
    return sum(x[4] for x in mias), len(mias)


def aplicar(entradas, srt):
    srt = pathlib.Path(srt).resolve()
    audio = srt.with_suffix(".mp3")
    if not audio.exists() or not entradas:
        return entradas
    try:
        alinear(entradas, escuchar(audio, srt.parent / "05-montaje" / "whisper_palabras.json"))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as error:
        print(f"  ⚠ Whisper no pudo ({type(error).__name__}): se usan tiempos estimados")
    return entradas

#!/usr/bin/env python3
"""Comprueba que el audio generado diga el guion: compara el .srt con el .txt (exigir_srt, lo llama srt_single.py; no añade espera).
Suelto, sin .srt, lo transcribe con Whisper (local, sin costo; tarda).
Y revisa que la voz no salte a otro tono (revisar_tono).
Uso suelto: python3 verificar_voz.py audio.mp3 guion.txt"""
import array, difflib, pathlib, re, shutil, statistics as st, subprocess, sys, tempfile, time, unicodedata

MINIMO = 0.70   # las cifras en letras las transcribe como dígitos y bajan un poco; un audio ajeno da casi 0
WHISPER = shutil.which("whisper") or "/opt/homebrew/bin/whisper"


def palabras(t):
    t = re.sub(r"\[[^\]]*\]", " ", t).lower()                       # etiquetas de emoción
    t = unicodedata.normalize("NFD", t).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z]+", t)


def revisar(mp3, texto):
    """(coincidencia de 0 a 1, lo que se oyó). (None, motivo) si no se pudo comprobar."""
    with tempfile.TemporaryDirectory() as d:
        try:
            r = subprocess.run([WHISPER, str(mp3), "--model", "base", "--output_format", "txt", "--output_dir", d,
                                "--fp16", "False", "--verbose", "False"] + (["--language", "es"] if re.search(r"[ñáéíóú¿¡]", texto) else []),
                               capture_output=True, text=True, timeout=3600)
            oido = (pathlib.Path(d) / (pathlib.Path(mp3).stem + ".txt")).read_text(encoding="utf-8")
        except Exception as e:
            return None, str(e)[:200]
    a, b = palabras(texto), palabras(oido)
    bloques = difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    return 2 * sum(x.size for x in bloques) / max(1, len(a) + len(b)), oido


def exigir_srt(carpeta, srt, completo=True):
    """El audio dice el guion: compara el .srt recién hecho con el .txt (sin transcribir otra vez). completo=False si el .srt solo cubre el principio.
    Si es otro audio, aparta voz, partes y .srt en _backup y detiene el proceso (no se regraba solo)."""
    c, srt = pathlib.Path(carpeta).resolve(), pathlib.Path(srt).resolve()
    txt = c / f"{c.name}.txt"
    if not txt.exists():
        print("⚠ No comparé la voz con el guion: falta el .txt")
        return
    oido = " ".join(l for l in srt.read_text(encoding="utf-8").splitlines() if l.strip() and "-->" not in l and not l.strip().isdigit())
    a, b = palabras(txt.read_text(encoding="utf-8")), palabras(oido)
    iguales = sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    nota = 2 * iguales / max(1, len(a) + len(b)) if completo else iguales / max(1, len(b))
    if nota >= MINIMO:
        print(f"✓ La voz dice el guion: coincide {nota:.0%}", flush=True)
        return
    dest = c / "_backup" / f"voz_no_coincide_{time.strftime('%Y%m%d_%H%M%S')}"
    dest.mkdir(parents=True, exist_ok=True)
    for f in (c / f"{c.name}.mp3", c / "_partes_voz", c / f"_{c.name}_sin_intro.mp3", srt):
        if f.exists():
            shutil.move(str(f), str(dest / f.name))
    print(f"⛔ EL AUDIO NO DICE EL GUION (coincide {nota:.0%}). Lo aparté en {dest.relative_to(c)}. No se regrabó nada.\n   Se oye: {oido[:300]}", flush=True)
    sys.exit(4)


# ── cambios de tono (p. ej. la voz clonada suena femenina) ──
SR, N, W = 4000, 200, 3   # muestreo, ventana de 50 ms, tramos de 3 s


def _f0(x, i):
    w = x[i:i + N]
    if len(w) < N:
        return None
    m = sum(w) / N
    w = [a - m for a in w]
    e = sum(a * a for a in w)
    if e / N < 600 ** 2:
        return None
    r = {k: sum(a * b for a, b in zip(w, w[k:])) / e * N / (N - k) for k in range(12, 58)}
    tope = max(r.values())
    if tope < 0.5:
        return None
    k = next(k for k in range(12, 58) if r[k] > 0.85 * tope)
    while k < 57 and r.get(k + 1, 0) > r[k]:
        k += 1
    return SR / k


def tonos(mp3):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = array.array("h")
    x.frombytes(raw[:len(raw) // 2 * 2])
    out = []
    for t in range(0, len(x) // SR, W):
        g = [f for i in range(t * SR, (t + W) * SR, 400) if (f := _f0(x, i))]
        out.append((t, st.median(g) if len(g) > 8 else None))
    return out


def revisar_tono(mp3, referencia=None):
    """-> (tono normal en Hz, [(desde, hasta) en segundos] que suenan a otra voz: 6 s seguidos o más)."""
    v = tonos(mp3)
    vals = [f for _, f in v if f]
    normal = st.median(vals) if vals else 0
    ref = referencia or normal
    malos, racha = [], []
    for t, f in v + [(0, None)]:
        if f and f > max(165, 1.45 * ref):
            racha.append(t)
            continue
        if len(racha) >= 2:
            malos.append((racha[0], racha[-1] + W))
        racha = []
    return normal, malos


if __name__ == "__main__":
    nota, oido = revisar(sys.argv[1], pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
    print(f"coincide {nota:.0%}" if nota is not None else "sin comprobar: " + oido)
    sys.exit(0 if nota is None or nota >= MINIMO else 4)

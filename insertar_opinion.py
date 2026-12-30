#!/usr/bin/env python3
"""Mete un bloque tuyo (ya grabada en _partes_voz/2_opinion.mp3) en el audio, justo antes de la frase final.
Corre el SRT y el timeline; guarda copias en 05-montaje/antes_opinion/.
Uso: python3 insertar_opinion.py <carpeta> "<comienzo de la frase>" [parte (2_opinion)] [etiqueta (opinion)]
Varios bloques: una llamada por bloque, con parte y etiqueta distintas (3_comentario_votos votos, ...)."""
import json, pathlib, re, shutil, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from voz_opinion import volumen, PAUSA


def hora(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(carpeta, frase, parte="2_opinion", etiqueta="opinion"):
    c = pathlib.Path(carpeta).resolve()
    copia = c / "05-montaje" / f"antes_{etiqueta}"
    if copia.exists():
        sys.exit("Ya estaba insertado: existe " + str(copia) + "")
    mp3, srt, tl = c / f"{c.name}.mp3", next(c.glob("*.srt")), c / "05-montaje" / "timeline.json"
    voz = c / "_partes_voz" / f"{parte}.mp3"
    txt = c / "_partes_voz" / f"{parte}.txt"
    texto = (txt if txt.exists() else c / "opinion.md").read_text(encoding="utf-8").strip()
    sys.argv = ["x", str(c)]
    import generar_timeline_atlas as atlas
    E = atlas.parse_srt(str(srt))
    palabras = atlas.palabras(E)
    llaves = frase.split()
    estimado = next((palabras[i][0] for i in range(len(palabras) - len(llaves), -1, -1)
                     if [w for _, _, w in palabras[i:i + len(llaves)]] == llaves), None)
    if estimado is None:
        sys.exit(f"No encuentro en el SRT: {frase}")
    # cortar en la pausa real del audio más cercana al momento estimado
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(estimado - 3), "-t", "6", "-i", str(mp3), "-af",
                        "silencedetect=noise=-35dB:d=0.2", "-f", "null", "-"], capture_output=True, text=True).stderr
    pausas = [(float(a) + float(b)) / 2 for a, b in zip(re.findall(r"silence_start: ([\d.]+)", r), re.findall(r"silence_end: ([\d.]+)", r))]
    corte = min((estimado - 3 + p for p in pausas), key=lambda t: abs(t - estimado), default=estimado)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voz)]))
    largo = dur + 2 * PAUSA
    copia.mkdir()
    for f in (mp3, srt, tl):
        shutil.copy2(f, copia / f.name)
    ganancia = max(-12, min(12, volumen(mp3) - volumen(voz)))
    fmt = "aresample=44100,aformat=channel_layouts=mono"
    tmp = c / "_con_opinion.mp3"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-i", str(voz), "-filter_complex",
                    f"[0:a]{fmt},asplit[x][y];[x]atrim=0:{corte},asetpts=PTS-STARTPTS[a];"
                    f"[1:a]{fmt},volume={ganancia:.2f}dB,alimiter=limit=0.95:level=false,adelay={int(PAUSA * 1000)},apad=pad_dur={PAUSA}[b];"
                    f"[y]atrim=start={corte},asetpts=PTS-STARTPTS[d];[a][b][d]concat=n=3:v=0:a=1[o]",
                    "-map", "[o]", "-b:a", "192k", str(tmp)], check=True)
    tmp.replace(mp3)
    # subtítulos: la línea que cruza el corte se parte en dos
    subs = []
    for e in E:
        antes = [w for a, b, w in atlas.palabras([e]) if a < estimado - 0.05]
        despues = [w for a, b, w in atlas.palabras([e]) if a >= estimado - 0.05]
        if antes:
            subs.append((e["start"], min(e["end"], corte), " ".join(antes)))
        if despues:
            subs.append((max(e["start"], corte) + largo, e["end"] + largo, " ".join(despues)))
    frases = re.split(r"(?<=[.?!:])\s+", " ".join(texto.split()))
    t, total = corte + PAUSA, sum(map(len, frases))
    for f in frases:
        d = dur * len(f) / total
        subs.append((t, t + d, f))
        t += d
    srt.write_text("\n\n".join(f"{i}\n{hora(a)} --> {hora(b)}\n{x}" for i, (a, b, x) in enumerate(sorted(subs), 1)) + "\n", encoding="utf-8")
    data = json.loads(tl.read_text(encoding="utf-8"))
    for s in data["visual_timeline"]:
        if s["start_seconds"] >= corte - 0.5:
            s["start_seconds"] = round(s["start_seconds"] + largo, 3)
            s["end_seconds"] = round(s["end_seconds"] + largo, 3)
    data.pop("numeros", None)
    data.pop("rotulos", None)  # se recalculan con los tiempos nuevos
    tl.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Opinión insertada en el segundo {corte:.1f} ({int(corte // 60)}:{int(corte % 60):02d}), dura {largo:.1f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])

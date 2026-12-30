#!/usr/bin/env python3
"""PASO 1 del timeline nuevo: CORTAR EL AUDIO EN TRAMOS (lo hace el código, nunca la IA).

Entrada : 05-montaje/whisper_palabras.json  (tiempo exacto de cada palabra)  — si no está, el .srt
Salida  : lista de tramos contiguos [{"inicio", "fin", "dur", "texto"}] que cubren TODO el audio, cada uno de MIN a MAX segundos.

Reglas (ver TIMELINE_NUEVO.md):
  1. Se corta solo donde termina una frase (punto, ?, !, …) o hay una pausa; si no hay otro sitio, en una coma o pausa corta.
  2. Una idea más larga que MAX se parte en tramos seguidos; una más corta que MIN se une con su vecino.
  3. RITMO: los tramos alternan largos y cortos (objetivos CICLO); nunca tres seguidos con casi la misma duración.
La IA no toca los segundos: solo etiqueta lo que dice cada tramo (timeline_etiquetar.py).
"""
import json, pathlib, re, subprocess, sys

MIN, MAX = 3.0, 8.0
CICLO = [4.5, 6.5, 3.8, 7.0, 5.0, 6.0]      # duraciones objetivo que se van alternando
FIN_FRASE = re.compile(r"[.?!…][\"”»)]*$")
PAUSA_FRASE = 0.55                            # pausa entre palabras que cuenta como fin de idea
PAUSA_CORTA = 0.22                            # pausa que sirve para partir una idea larga


def palabras(carpeta):
    c = pathlib.Path(carpeta)
    f = c / "05-montaje" / "whisper_palabras.json"
    if f.exists():
        return [(float(a), float(b), t) for a, b, t in json.loads(f.read_text(encoding="utf-8"))["palabras"]]
    return _desde_srt(c)


def _desde_srt(c):
    """Sin Whisper: se reparte el tiempo de cada línea del .srt entre sus palabras."""
    srt = next(c.glob("*.srt"))
    out = []
    for bloque in re.split(r"\n\s*\n", srt.read_text(encoding="utf-8").strip()):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", bloque)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        a, b = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
        ws = " ".join(bloque.splitlines()[2:]).split()
        for i, w in enumerate(ws):
            out.append((a + (b - a) * i / len(ws), a + (b - a) * (i + 1) / len(ws), w))
    return out


def duracion_audio(carpeta, pal):
    mp3 = next((m for m in sorted(pathlib.Path(carpeta).glob("*.mp3")) if not m.name.startswith("_")), None)
    if mp3:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)], capture_output=True, text=True)
        try:
            return float(r.stdout.strip())
        except ValueError:
            pass
    return pal[-1][1] + 0.3


def _cortes(pal):
    """Índices de palabra DESPUÉS de los cuales se puede cortar, con su fuerza: 2 = fin de frase/pausa larga, 1 = pausa corta o coma."""
    out = {}
    for i, (a, b, t) in enumerate(pal[:-1]):
        pausa = pal[i + 1][0] - b
        if FIN_FRASE.search(t) or pausa >= PAUSA_FRASE:
            out[i] = 2
        elif t.endswith((",", ";", ":")) or pausa >= PAUSA_CORTA:
            out[i] = 1
    return out


def segmentar(carpeta):
    pal = palabras(carpeta)
    fin_audio = duracion_audio(carpeta, pal)
    cortes = _cortes(pal)
    n = len(pal)
    tramos, i0, k = [], 0, 0
    while i0 < n:
        ini = pal[i0][0] if tramos else 0.0
        objetivo = CICLO[k % len(CICLO)]
        mejor, mejor_puntos = None, None
        for j in range(i0, n):
            dur = (pal[j + 1][0] if j + 1 < n else pal[j][1]) - ini      # el tramo llega hasta el inicio de la palabra siguiente (incluye la pausa)
            if dur > MAX:
                break
            if j == n - 1:                                   # lo que queda es el último tramo
                mejor, mejor_puntos = j, -1
                break
            fuerza = cortes.get(j, 0)
            if dur < MIN or not fuerza:
                continue
            puntos = abs(dur - objetivo) - (1.5 if fuerza == 2 else 0)     # cerca del objetivo y, mejor, en fin de frase
            if mejor_puntos is None or puntos < mejor_puntos:
                mejor, mejor_puntos = j, puntos
        if mejor is None:                                    # sin dónde cortar dentro de MAX: la palabra que cierra más cerca de MAX
            mejor = max((j for j in range(i0, n) if (pal[j + 1][0] if j + 1 < n else pal[j][1]) - ini <= MAX), default=i0)
        tramos.append([i0, mejor])
        i0, k = mejor + 1, k + 1
    # un último tramo más corto que MIN se une al anterior (si cabe; si no, se queda: el audio manda)
    if len(tramos) > 1 and pal[tramos[-1][1]][1] - pal[tramos[-1][0]][0] < MIN:
        tramos[-2][1] = tramos[-1][1]
        tramos.pop()
    out = []
    for idx, (a, b) in enumerate(tramos):
        inicio = 0.0 if idx == 0 else pal[a][0]
        fin = fin_audio if idx == len(tramos) - 1 else pal[tramos[idx + 1][0]][0]      # contiguos: el fin es el inicio del siguiente
        out.append(dict(inicio=round(inicio, 2), fin=round(fin, 2), dur=round(fin - inicio, 2),
                        texto=" ".join(w for _, _, w in pal[a:b + 1])))
    return out


def resumen(tramos):
    d = [t["dur"] for t in tramos]
    iguales = sum(1 for i in range(2, len(d)) if max(d[i - 2:i + 1]) - min(d[i - 2:i + 1]) < 0.7)
    return (f"{len(tramos)} tramos · min {min(d):.1f} s · máx {max(d):.1f} s · media {sum(d) / len(d):.1f} s · "
            f"fuera de {MIN:.0f}–{MAX:.0f} s: {sum(1 for x in d if x < MIN - 0.01 or x > MAX + 0.01)} · "
            f"trios de duración casi igual: {iguales}")


if __name__ == "__main__":
    ts = segmentar(sys.argv[1])
    print(resumen(ts))
    for t in ts[:int(sys.argv[2]) if len(sys.argv) > 2 else 12]:
        print(f"{t['inicio']:7.2f}-{t['fin']:7.2f} ({t['dur']:.1f}s) {t['texto'][:80]}")

#!/usr/bin/env python3
"""Arco 8: mientras suena la intro (_intro_clip.mp3) pone encima un recuadro de «audio» con la onda moviéndose y la transcripción.
El video no se toca: solo se le agrega el recuadro. Uso suelto: python3 recuadro_audio.py <carpeta> <video> [salida]"""
import array, json, pathlib, re, shutil, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

NARANJA, BLANCO, GRIS, FONDO = (226, 78, 16, 255), (255, 255, 255, 255), (150, 150, 180, 255), (10, 9, 40, 225)
LETRA = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def sonda(f, *q):
    return subprocess.check_output(["ffprobe", "-v", "error", *q, "-of", "csv=p=0", str(f)], text=True).strip()


def palabras(carpeta, fin):
    """(segundo en que se dice, palabra) de la intro: del .srt del video (ortografía real) o, si no hay, del texto de la intro."""
    seg = lambda t: sum(float(x) * m for x, m in zip(t.replace(",", ".").split(":"), (3600, 60, 1)))
    srt = next((f for f in sorted(carpeta.glob("*.srt")) if not f.name.startswith("_")), None)
    salida = []
    if srt:
        for a, b, texto in re.findall(r"(\d\d:\d\d:\d\d,\d+) --> (\d\d:\d\d:\d\d,\d+)\n(.*?)(?=\n\n|\Z)", srt.read_text(encoding="utf-8"), re.S):
            a, b, t = seg(a), seg(b), 0
            total = len(texto.replace("\n", " ")) + 1
            for p in texto.split():
                if a + (b - a) * t / total < fin - 0.2:
                    salida.append((a + (b - a) * t / total, p))
                t += len(p) + 1
    if not salida and (f := carpeta / "intro_clip_registro.json").exists():
        ps = json.loads(f.read_text())["texto"].split()
        largo, t = sum(len(p) + 1 for p in ps), 0
        for p in ps:
            salida.append((fin * t / largo, p))
            t += len(p) + 1
    return salida


def poner(carpeta, video, salida=None):
    carpeta, video = pathlib.Path(carpeta), pathlib.Path(video)
    intro = carpeta / "_intro_clip.mp3"
    if not intro.exists():
        return 0
    dur = float(sonda(intro, "-show_entries", "format=duration"))
    ancho, alto, fps = sonda(video, "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate").split(",")[:3]
    ancho, alto, (a, b) = int(ancho), int(alto), fps.split("/")
    fps_n = int(a) / int(b)
    ondas = array.array("h", subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(intro), "-ac", "1", "-ar", "8000", "-f", "s16le", "-"]))
    tope = max(map(abs, ondas), default=1) or 1
    w, h = int(ancho * .66) // 2 * 2, int(alto * .36) // 2 * 2
    u = h / 260
    chica, grande = ImageFont.truetype(LETRA, int(18 * u)), ImageFont.truetype(LETRA, int(27 * u))
    medir = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    lineas, linea = [], []          # la transcripción partida en líneas; se muestran de a 3
    for t, p in palabras(carpeta, dur):
        if linea and medir.textlength(" ".join([x for _, x in linea] + [p]), font=grande) > w - 70 * u:
            lineas.append(linea)
            linea = []
        linea.append((t, p))
    if linea:
        lineas.append(linea)

    def cuadro(t):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(18 * u), fill=FONDO)
        x0 = 32 * u
        d.rectangle([x0, 18 * u, x0 + d.textlength("ÚLTIMA HORA", font=chica) + 24 * u, 48 * u], fill=NARANJA)
        d.text((x0 + 12 * u, 23 * u), "ÚLTIMA HORA", font=chica, fill=BLANCO)
        n = 60
        paso = (w - 2 * x0) / n
        for i in range(n):          # cada barra es el volumen real de la voz alrededor de este instante
            j = int((t + (i - n // 2) * .025) * 8000)
            trozo = ondas[max(j, 0):max(j + 200, 0)]
            alt = max(3 * u, (max(map(abs, trozo), default=0) / tope) ** .7 * 34 * u)
            d.rectangle([x0 + i * paso, 92 * u - alt, x0 + i * paso + paso * .55, 92 * u + alt], fill=NARANJA)
        actual = max((k for k, l in enumerate(lineas) if l[0][0] <= t), default=0)
        pag = lineas[max(actual - 2, 0):max(actual + 1, 3)]     # tres líneas; al pasar a la cuarta, sube
        for k, l in enumerate(pag):
            x = x0
            for tp, p in l:
                d.text((x, (140 + 36 * k) * u), p, font=grande, fill=BLANCO if tp <= t else GRIS)
                x += d.textlength(p + " ", font=grande)
        return im.tobytes()

    destino = pathlib.Path(salida) if salida else video.with_name("_con_recuadro.mp4")
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(video), "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", fps, "-i", "pipe:0",
           "-filter_complex", f"[0:v][1:v]overlay={(ancho - w) // 2}:{alto - h - int(alto * .06)}:eof_action=pass:format=auto,format=yuv420p[v]",
           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-c:a", "copy"]
    if salida:
        cmd += ["-t", f"{dur + 4:.2f}"]      # muestra: solo el comienzo
    p = subprocess.Popen(cmd + [str(destino)], stdin=subprocess.PIPE)
    try:
        for i in range(int(dur * fps_n)):
            p.stdin.write(cuadro(i / fps_n))
        p.stdin.close()
    except BrokenPipeError:
        pass
    if p.wait():
        destino.unlink(missing_ok=True)
        raise RuntimeError("ffmpeg no pudo poner el recuadro de audio")
    if not salida:
        shutil.move(destino, video)
    return 1


if __name__ == "__main__":
    print("recuadro puesto" if poner(*sys.argv[1:]) else "sin intro: nada que poner")

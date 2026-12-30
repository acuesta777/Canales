"""Videos de ficción (metadata "ficcion": true): aviso en pantalla los primeros 10 s y primera línea de la descripción."""
import json, pathlib, subprocess, tempfile

DESCRIPCION = "Historia de ficción. Personajes y hechos inventados."
PARA_EL_GUION = ("MODO FICCIÓN (manda sobre «no inventes hechos» y sobre la referencia): inventa personajes, lugares, empresas, pruebas y "
                 "diálogos; nadie real puede reconocerse; del referente solo la estructura del gancho. Sin menores en el conflicto ni abusos "
                 "sexuales. No escribas «historia de ficción»: se pone en pantalla.")


def es(carpeta):
    f = pathlib.Path(carpeta) / "metadata.json"
    return f.exists() and json.loads(f.read_text(encoding="utf-8")).get("ficcion") is True


def poner(carpeta, video, ffmpeg="ffmpeg"):
    if not es(carpeta):
        return False
    from PIL import Image, ImageDraw, ImageFont
    video = pathlib.Path(video)
    with tempfile.TemporaryDirectory() as d:
        letra = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 28)
        ancho = int(letra.getlength("Relato de ficción")) + 32
        img = Image.new("RGBA", (ancho, 48), (0, 0, 0, 170))
        ImageDraw.Draw(img).text((16, 7), "Relato de ficción", font=letra, fill="white")
        png, sale = pathlib.Path(d) / "aviso.png", video.with_suffix(".aviso.mp4")
        img.save(png)
        subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(video), "-i", str(png), "-filter_complex",
                        "[0:v][1:v]overlay=W-w-24:24:enable='lt(t,10)'", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", str(sale)], check=True)
        sale.replace(video)
    return True

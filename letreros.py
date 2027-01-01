#!/usr/bin/env python3
"""letreros.py — ¿en qué segundos de un video ajeno hay un LETRERO escrito encima («¡Adiós al Puma!», cintillos, titulares)?
Esos tramos no se cortan: el letrero dice cosas que nuestro guion no dice y a medio tapar se ve peor. Vale para el video de referencia y para
los de YouTube. Lo lee el Mac (leer_letreros, gratis), 1 fotograma por segundo, una vez por video: 05-montaje/letreros.json.

  segundos(video, carpeta) -> [segundos con letrero]        hay(lista, desde, hasta) -> True/False
No cuentan: el logo de la esquina, un nombre suelto del escenario («PUMA») ni, si el video lleva subtítulos de principio a fin, su franja
(esa se tapa entera al cortar).
Uso: python3 letreros.py <carpeta> <video.mp4>"""
import json, pathlib, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
MIN_LETRAS, MIN_ALTO = 8, 0.025
_candado = threading.Lock()
PROMPT = """Los fotogramas numerados son de un video y en todos se lee algo. Di en cuáles el texto lo AÑADIÓ el editor encima de la imagen:
titular, cintillo, rótulo con un nombre o un tema, subtítulo, título de portada o de disco.
No cuentes el texto que está en el lugar mismo: logos o paredes de un evento, pantallas, carteles, ropa, micrófonos, ni la marca de agua de una esquina.
Si dudas, cuéntalo. Responde SOLO un JSON: {"puesto": [números]}"""


def es_letrero(cajas, subtitulos):
    """cajas: [(x, y, ancho, alto, texto)] de un fotograma."""
    letras = 0
    for x, y, w, h, t in cajas:
        if h < MIN_ALTO or (x + w / 2 > 0.9 and y < 0.17) or (subtitulos and y + h / 2 > 0.84):
            continue
        letras += sum(c.isalpha() for c in t)
    return letras >= MIN_LETRAS


def _leer(rutas):
    out = {}
    r = subprocess.run([str(RAIZ / "leer_letreros"), *map(str, rutas)], capture_output=True, text=True, check=True)
    for linea in r.stdout.splitlines():
        ruta, *partes = linea.split("\t")
        out[ruta] = [(*map(float, p.split(",", 4)[:4]), p.split(",", 4)[4]) for p in partes if p.count(",") >= 4]
    return out


def _puestos(rutas):
    """De los fotogramas donde se lee algo, los que llevan un letrero puesto por el editor (no el logo del fondo de un evento)."""
    import juez_vision
    from PIL import Image, ImageDraw, ImageFont
    letra, W, H = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26), 384, 216
    clave = juez_vision.clave()

    def hoja_(k):
        parte = rutas[k:k + 20]
        img = Image.new("RGB", (W * 5, H * -(-len(parte) // 5)), "white")
        d = ImageDraw.Draw(img)
        for n, r in enumerate(parte):
            x, y = n % 5 * W, n // 5 * H
            img.paste(Image.open(r).resize((W, H)), (x, y))
            d.rectangle((x, y, x + 36, y + 30), fill="black")
            d.text((x + 3, y + 2), str(n + 1), fill="yellow", font=letra)
        hoja = pathlib.Path(rutas[0]).parent / f"hoja_{k:05d}.png"
        img.save(hoja)
        r = juez_vision.juzgar_api(hoja, PROMPT, clave) if clave else juez_vision.juzgar_cli(hoja, PROMPT)
        return [parte[int(n) - 1] for n in r["puesto"] if 1 <= int(n) <= len(parte)]
    with ThreadPoolExecutor(6) as ex:
        return [r for q in ex.map(hoja_, range(0, len(rutas), 20)) for r in q]


_largos = {}


def largo(video):
    if video not in _largos:
        _largos[video] = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]))
    return _largos[video]


def segundos(video, carpeta):
    video, carpeta = pathlib.Path(video), pathlib.Path(carpeta)
    f = carpeta / "05-montaje" / "letreros.json"
    huella = [video.stat().st_size, int(video.stat().st_mtime)]
    with _candado:
        memo = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if memo.get(video.name, {}).get("huella") == huella and "juez" in memo[video.name]:
            return memo[video.name]["segundos"]
        try:
            import clip_texto
            antes = memo.get(video.name, {}) if memo.get(video.name, {}).get("huella") == huella else None      # leído antes de que existiera el juez: no se vuelve a leer
            subt = antes is None and clip_texto.analizar_referencia(video, carpeta) == "todo"
            with tempfile.TemporaryDirectory(prefix="letreros_") as tmp:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vf", "fps=1,scale=640:-2", "-q:v", "3", f"{tmp}/%05d.jpg"], check=True)
                rutas = sorted(pathlib.Path(tmp).glob("*.jpg"))
                if antes is not None:
                    con = [str(rutas[int(t)]) for t in antes["segundos"] if int(t) < len(rutas)]
                else:
                    partes = [_leer(rutas[i:i + 200]) for i in range(0, len(rutas), 200)]      # de a uno: varios lectores a la vez se estorban y dejan de ver letreros
                    if sum(map(len, partes)) < len(rutas):
                        raise RuntimeError("el lector no miró todos los fotogramas")
                    con = sorted(r for p in partes for r, cajas in p.items() if es_letrero(cajas, subt))
                try:
                    con, juez = _puestos(con) if con else con, True
                except (Exception, SystemExit) as e:      # sin juez: se descartan todos los que tienen letras, como antes
                    print(f"  ⚠ no se pudo separar el letrero del logo de fondo ({str(e)[:80]})", flush=True)
                    juez = False
            s = [int(pathlib.Path(r).stem) - 0.5 for r in con]
        except Exception as e:      # sin guardar: la próxima vez se vuelve a mirar
            print(f"  ⚠ no se pudieron buscar letreros en {video.name[:40]} ({str(e)[:100]}): no se descarta ningún tramo", flush=True)
            return []
        memo[video.name] = {"huella": huella, "segundos": sorted(s), "juez": juez}
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps(memo, ensure_ascii=False), encoding="utf-8")
    print(f"  Letreros en {video.name[:40]}: {len(s)} s que no se usan", flush=True)
    return sorted(s)


def hay(lista, desde, hasta):
    return any(desde - 1 <= t <= hasta + 1 for t in lista)


if __name__ == "__main__":
    print(segundos(sys.argv[2], sys.argv[1]))

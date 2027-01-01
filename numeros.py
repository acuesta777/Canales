"""Pinta sobre el video las cifras (años, promedios, montos, estadísticas) justo cuando se oyen.
La lista queda en 05-montaje/timeline.json -> "numeros" (se puede editar o borrar entradas)."""
import json, re, subprocess, sys, tempfile
from pathlib import Path

DURA = 2.6
FUENTE = next(f for f in ("/System/Library/Fonts/Supplemental/Arial Black.ttf",
                          "/System/Library/Fonts/Supplemental/Arial Bold.ttf") if Path(f).exists())
MESES = r"(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)"
PREMIOS = r"^(guantes?|series?|all-star|premios?|bates?|anillos?|campeonatos?|t[ií]tulos?|balones|balón|grammys?|oscars?|discos?)"
UNIDAD = r"^(hits?|jonrones|carreras|temporadas|años|meses|días|partidos|juegos|goles|hijos|errores|bases|canciones|películas)$"


def detectar(palabras):
    """palabras: [(inicio, fin, palabra)] -> [{"t", "texto", "unidad"}]"""
    limpio = [w.strip('¿?¡!,;:"“”()…').rstrip(".") for _, _, w in palabras]
    out, previo = [], None
    for i, (t, _, _) in enumerate(palabras):
        n = limpio[i]
        if not re.fullmatch(r"\$?\.?\d[\d.,]*%?", n):
            continue
        sig = limpio[i + 1:i + 5]
        cola = " ".join(sig).lower()
        unidad = ""
        anio = bool(re.fullmatch(r"(18|19|20)\d\d", n))
        rango = bool(previo) and i - previo[0] == 2 and limpio[i - 1].lower() in ("y", "a")
        if anio or n.startswith(".") or n.endswith("%"):
            pass
        elif re.match(rf"de {MESES}", cola):
            continue
        elif n.startswith("$") or re.search(r"\b(millones|millón|dólares|pesos|euros)\b", cola):
            m = re.search(r"\b(millones|millón|mil)\b", cola)
            unidad = (m.group(1) if m else "") + " $"
        else:
            if re.match(PREMIOS, sig[0].lower() if sig else ""):
                fin = 3 if len(sig) > 2 and sig[1].lower() in ("de", "del") else (2 if sig[0].lower().startswith("serie") else 1)
                unidad = " ".join(sig[:fin])
            elif sig and re.match(UNIDAD, sig[0].lower()):
                unidad = sig[0]
            valor = float(re.sub(r"[^\d]", "", n) or 0)
            # los numeritos sueltos ("2 hijos", "8 años") no se pintan; premios y rangos sí
            if valor < 10 and not re.match(PREMIOS, unidad.lower()) and not rango:
                if not (i + 2 < len(limpio) and limpio[i + 1].lower() in ("y", "a") and re.search(r"millones|dólares", " ".join(limpio[i + 2:i + 6]))):
                    continue
        texto = n
        decada = not unidad and re.fullmatch(r"[2-9]0", n) and limpio[i - 1].lower() in ("años", "los", "y")
        if decada and not rango:
            unidad = "años"
        if rango:
            if decada:
                unidad = "años"
            texto = f"{previo[1]} - {n}"
            if out and out[-1]["texto"] == previo[1]:
                out[-1]["hasta"] = round(t, 2)
        out.append({"t": round(t, 2), "texto": texto, "unidad": unidad.strip().upper()})
        previo = (i, n)
    for a, b in zip(out, out[1:] + [None]):
        tope = a.pop("hasta", None) or (min(a["t"] + DURA, b["t"]) if b else a["t"] + DURA)
        a["fin"] = round(tope, 2)
    return out


def _dibujar(texto, unidad, ancho, destino):
    from PIL import Image, ImageDraw, ImageFont
    k = ancho / 1280
    img = Image.new("RGBA", (ancho, int(370 * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if "$" in texto:   # el monto ya trae su signo: no repetirlo abajo
        unidad = unidad.replace("$", "").strip()
    for txt, talla, y, color in ((texto, 200, 140, "white"), (unidad, 74, 295, "#FFD400")):   # GRANDES (pedido 2026-12-24)
        if not txt:
            continue
        f = ImageFont.truetype(FUENTE, int(talla * k))
        borde = max(2, int(talla * k / 12))
        d.text((ancho / 2, y * k), txt, font=f, fill=color, anchor="mm", stroke_width=borde, stroke_fill="black")
    img.save(destino)


def _cifra(texto):
    """Los números de un texto, sin puntos ni comas ni signos: {"1999", "390"}."""
    return {re.sub(r"\D", "", n) for n in re.findall(r"\d[\d.,]*", texto)}


def _visible(carpeta, seg):
    """Números que el plano ya tiene en pantalla: los de la ficha, o los textos de su composición."""
    if seg.get("ficha"):
        return _cifra(json.dumps([seg["ficha"], seg.get("ia_prompt", "")], ensure_ascii=False))
    for base in (carpeta / "_trabajo", carpeta):
        tsx = base / f"seg{int(seg['segment_id']):02d}" / "remotion" / "Composition.tsx"
        if tsx.exists():
            datos = " ".join(re.findall(r"^const (?:PROPS|P)\b[^=]*=\s*(.+)$", tsx.read_text(encoding="utf-8"), re.M))
            if datos:
                return _cifra(" ".join(re.findall(r'"((?:[^"\\]|\\.)*)"', datos)))
    return _cifra(seg.get("covers_text", ""))   # sin composición a mano: el plano se hizo con esa frase


# Planos que ya tienen texto grande arriba o al centro, justo donde iría la cifra: ahí no se pinta otra encima.
LLENOS = ("#35", "#26", "#13", "V02")      # Cine Negro, periódico, pizarrón y Año Gigante
FICHAS_LLENAS = ("capitulo", "personaje", "pregunta", "cita")


def _lleno(seg):
    return seg.get("atlas_id") in LLENOS or (seg.get("ficha") or {}).get("tipo") in FICHAS_LLENAS


def sin_pisar(nums, data):
    """Quita las cifras que caerían encima de un plano que ya está lleno de texto (lo usan el render y el dashboard)."""
    llenos = [(x["start_seconds"], x["end_seconds"]) for x in data.get("visual_timeline", []) if _lleno(x)]
    return [n for n in nums if not any(n["t"] < b and n["fin"] > a for a, b in llenos)]


def poner(carpeta, video):
    carpeta, video = Path(carpeta).resolve(), Path(video).resolve()
    ruta = carpeta / "05-montaje" / "timeline.json"
    data = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    srt = next(iter(sorted(carpeta.glob("*.srt"))), None)
    if "numeros" not in data:
        if not srt:
            return 0
        import generar_timeline_atlas as atlas
        data["numeros"] = detectar(atlas.palabras(atlas.parse_srt(str(srt))))
        if ruta.exists():
            ruta.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    info = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                                    "stream=width:format=duration", "-of", "json", str(video)])
    info = json.loads(info)
    ancho, dur = info["streams"][0]["width"], float(info["format"]["duration"])
    # sobre un plano o ficha sí se pinta, salvo que ya muestre ese mismo dato
    planos = [(x["start_seconds"], x["end_seconds"], _visible(carpeta, x)) for x in data.get("visual_timeline", [])
              if x.get("type") == "plano_animado" or x.get("ficha")]
    encima = lambda n: [v for a, b, v in planos if n["t"] < b and n["fin"] > a]
    nums = [n for n in sin_pisar(data["numeros"], data) if n["t"] < dur - 0.5 and not any(_cifra(n["texto"]) & v for v in encima(n))]
    try:      # si un rótulo (abajo a la izquierda) ya dice esa cifra en ese momento, no se pinta también grande
        import rotulos
        nums = rotulos.numeros_sin_repetir(nums, rotulos.lista_rotulos(carpeta)[1] or [])
    except Exception:
        pass
    if not nums:
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        cmd, grafo, prev = ["ffmpeg", "-y", "-v", "error", "-i", str(video)], [], "0:v"
        for i, n in enumerate(nums):
            png = f"{tmp}/{i}.png"
            _dibujar(n["texto"], n["unidad"], ancho, png)
            __import__("estilos").rotulo(png, carpeta)
            posicion = "0:H-h-H/20"
            if encima(n):   # sobre un plano: más chica y arriba, para no tapar lo escrito
                from PIL import Image
                im = Image.open(png)
                im.resize((int(im.width * 0.8), int(im.height * 0.8))).save(png)
                posicion = "(W-w)/2:H/60"
            cmd += ["-i", png]
            grafo.append(f"[{prev}][{i + 1}:v]overlay={posicion}:enable='between(t,{n['t']},{n['fin']})'[v{i}]")
            prev = f"v{i}"
        salida = video.with_name(video.stem + "_num.mp4")
        subprocess.run(cmd + ["-filter_complex", ";".join(grafo), "-map", f"[{prev}]", "-map", "0:a?", "-c:a", "copy",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                              "-movflags", "+faststart", str(salida)], check=True)
        salida.replace(video)
    return len(nums)

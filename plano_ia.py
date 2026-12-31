"""Plano animado escrito por la IA en cada uso: el formato del estilo no cambia, la construcción sí.
Base = prompt real del Atlas (atlas_prompts/). Los parámetros los reparte el programa, no la IA.
Si algo falla devuelve (False, motivo) y generar_clips_remotion usa la plantilla."""
import json, os, pathlib, re, subprocess, time, unicodedata, zlib

RAIZ = pathlib.Path(__file__).resolve().parent

# nombres del programa que en el Atlas se llaman distinto
ALIAS = {"cienciavectorial": "cienciaenvectorplano", "dioramadepapel": "dioramadepapelrecortado", "cinenegro": "cinenegrodelos40"}

# listas de distinto largo: las combinaciones tardan mucho en repetirse
PARAMETROS = {
    "Entrada": ["el elemento principal entra girando y frena", "todo se desliza desde la derecha y se asienta",
                "cae desde arriba con un golpe seco", "se desliza desde la izquierda", "sube desde abajo",
                "llega desde el fondo, creciendo", "se despliega desde el centro"],
    "Disposición": ["motivo a la izquierda, texto a la derecha", "texto arriba a todo el ancho, motivo debajo",
                    "motivo a la derecha, texto a la izquierda", "motivo arriba, texto debajo",
                    "texto centrado y motivo pequeño en una esquina inferior"],
    "El texto aparece": ["palabra por palabra", "letra por letra", "revelado por una barrida de izquierda a derecha", "de golpe, grande"],
    "Cámara": ["acercamiento lento", "paneo suave de izquierda a derecha sin cortar nada", "alejamiento que descubre la escena"],
    "Remate": ["la palabra clave se resalta", "un subrayado se dibuja bajo el texto"],
}

# formato fijado a mano para los estilos que lo necesitan; los demás usan el "Look" de su prompt
FORMATO = {"diarioantiguo": "papel de diario antiguo amarillento, tinta negra, serif, mesa de madera oscura; "
           "sin otros colores salvo el rojo del subrayado. Cabecera: el nombre del diario solo si la frase lo nombra, si no «EL DIARIO»."}


def _base(seg):
    """(clave, prompt base). Prompt real del Atlas; si el estilo es propio (V01…), su plantilla como referencia de look."""
    k = re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", str(seg.get("atlas_style", "")).lower()).encode("ascii", "ignore").decode())
    k = ALIAS.get(k, k)
    f = RAIZ / "atlas_prompts" / f"{k}.txt"
    if f.exists():
        return k, f.read_text()
    aid = str(seg.get("atlas_id", ""))
    if aid in ("V01", "V02", "V03"):
        ref = RAIZ / "atlas_templates" / "nuevos_v.tsx"
        if ref.exists():
            return k, (f"Plano de 5 s sobre [TU TEMA] en el estilo «{seg.get('atlas_style')}» de este código de Remotion. Toma SOLO el look "
                       "de ese estilo (colores, tipografías, materiales); la composición y la animación hazlas nuevas.\n\n" + ref.read_text())
    return k, None


def disponible(seg):
    return not seg.get("ficha") and _base(seg)[1] is not None


def parametros(video, n):
    base = zlib.crc32(video.encode())
    return {k: v[(base + n) % len(v)] for k, v in PARAMETROS.items()}


TOPE = 240   # segundos por plano: si no salió, se usa la plantilla


def _claude(texto, cwd, leer=False, limite=TOPE):
    cmd = ["claude", "-p", "--model", "sonnet", "--effort", "low", "--strict-mcp-config", "--setting-sources", "", "--tools", "Read" if leer else ""]
    if leer:
        cmd += ["--allowedTools", "Read"]
    return subprocess.run(cmd, input=texto, capture_output=True, text=True, timeout=max(30, limite), cwd=cwd).stdout.strip()


def render(seg, carpeta, out_mp4, foto=None, titular=None):
    """foto: foto real, si hay. titular: texto ya validado; si no, la IA lo saca de la frase."""
    carpeta, out_mp4 = pathlib.Path(carpeta).resolve(), pathlib.Path(out_mp4).resolve()
    clave, texto_base = _base(seg)
    tl = json.loads((carpeta / "05-montaje" / "timeline.json").read_text())["visual_timeline"]
    ids = [str(x["segment_id"]) for x in sorted(tl, key=lambda x: x["start_seconds"]) if x.get("type") == "plano_animado"]
    sid = str(seg["segment_id"])
    par = parametros(carpeta.name, ids.index(sid) if sid in ids else 0)
    dur, frase = float(seg.get("duration", 6.0)), seg.get("covers_text", "")
    f = round(dur * 30)

    d = carpeta / "_trabajo" / f"ia{sid}"
    (d / "public").mkdir(parents=True, exist_ok=True)
    if not (d / "node_modules").exists():
        os.symlink(RAIZ / "atlas_templates" / "_base" / "node_modules", d / "node_modules")
    if foto:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(foto), "-vf", "scale=900:-2", str(d / "public" / "foto.jpg")], check=True)
    (d / "index.tsx").write_text('import React from "react";\nimport {registerRoot, Composition} from "remotion";\n'
        'import {MetroComp, FPS, DURACION_F} from "./Composition";\nregisterRoot(()=>(<Composition id="Composition" '
        'component={MetroComp} durationInFrames={DURACION_F} fps={FPS} width={1920} height={1080}/>));\n')

    formato = FORMATO.get(clave, "colores, tipografías, materiales y textura del Look de arriba; no los cambies ni añadas otros.")
    texto = f"el titular «{titular}»" if titular else "UN texto corto (máx. 6 palabras) sacado solo de la frase, sin inventar nada"
    con_foto = ('la foto real con <Img src={staticFile("foto.jpg")}> (objectFit contain dentro de su marco, ENTERA, sin recortarla, tratada según el estilo, '
                "sin contraste duro ni puntos grandes, sin taparle la cara) como motivo, sin dibujar siluetas de personas" if foto
                else "un motivo dibujado propio del estilo (sin personas reales)")
    pide = (texto_base.replace("[TU TEMA]", f"esta frase: «{frase}»")
            + f"\n\nMANDA SOBRE LO ANTERIOR. El formato NO cambia: {formato} Cambia únicamente la construcción:\n"
            + "".join(f"- {k}: {v}\n" for k, v in par.items())
            + f"Hazlo simple: {texto}, {con_foto} y el remate; ningún otro texto. Todo dentro de un margen de 100 px, "
              "textos en flexbox sin encimarse.\n"
              f"{dur} s = {f} frames a 30 fps, 1920x1080. Un solo TSX que exporte: export const FPS = 30; "
              f"export const DURACION_F = {f}; export const MetroComp: React.FC. Responde SOLO con el código.")
    error, t0 = "", time.time()
    for _ in range(2):
        queda = int(TOPE - (time.time() - t0))
        if queda < 45:
            break
        try:
            r = _claude(pide + error, d, leer="hoja.jpg" in error, limite=queda)
            m = re.search(r"```\w*\n(.*?)```", r, re.S)
            code = (m.group(1) if m else r)
            code = code[max(code.find("import "), 0):]
            (d / "Composition.tsx").write_text(code)
            tmp = d / "salida.mp4"
            p = subprocess.run(["npx", "remotion", "render", "index.tsx", "Composition", str(tmp), "--overwrite", "--muted", "--bundle-cache=false",
                                "--scale=0.6666666666666666"], cwd=d, capture_output=True, text=True, timeout=max(60, int(TOPE - (time.time() - t0))))
            if p.returncode:
                error = f"\n\nTu código falló: {p.stderr[-900:]}\nCódigo:\n{code}\nCorrígelo."
                continue
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-vf", f"fps=3/{dur},scale=640:-1,tile=3x1",
                            "-frames:v", "1", str(d / "hoja.jpg")], check=True)
            juicio = _claude("Lee hoja.jpg: son 3 momentos de una animación. ¿Hay texto cortado o encimado que no se lea, "
                             'una cara tapada o cortada, o la pantalla vacía o rota? Responde "OK" o describe el fallo en una línea.', d, leer=True, limite=60)
            if juicio.upper().startswith("OK"):
                os.replace(tmp, out_mp4)
                return True, " · ".join(par.values())
            error = f"\n\nLee hoja.jpg (capturas de tu render). Fallo visto: {juicio}\nCódigo:\n{code}\nCorrígelo sin cambiar el diseño pedido."
        except subprocess.TimeoutExpired:
            break
    return False, "la IA no lo logró a tiempo"

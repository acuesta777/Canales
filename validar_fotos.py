#!/usr/bin/env python3
"""Validador de fotos web. Corre SIEMPRE antes de animarlas (agregar_imagenes y web_relleno).
1) Si la búsqueda es el personaje → foto de la carpeta del usuario (fotos_protagonista / imagenes_reales).
2) Sin repetidas (huella visual). 3) Sin malas: Claude mira la hoja de contactos.
Si un momento se queda sin foto válida, la tarjeta se quita y el relleno pone clip de YT."""
import hashlib, json, pathlib, re, subprocess, tempfile
from PIL import Image, ImageDraw, ImageOps

EXT = {".jpg", ".jpeg", ".png", ".webp"}


def huella(ruta):
    im = ImageOps.grayscale(Image.open(ruta)).resize((9, 8))
    p = list(im.getdata())
    return sum(1 << i for i, (y, x) in enumerate((y, x) for y in range(8) for x in range(8)) if p[y * 9 + x] > p[y * 9 + x + 1])


def parecida(h, usadas):
    return any(bin(h ^ u).count("1") <= 8 for u in usadas)


def mias(carpeta):
    return sorted(p for d in ("fotos_protagonista", "imagenes_reales") for p in (carpeta / d).glob("*") if p.suffix.lower() in EXT)


def juzgar(carpeta, items):
    """items = [(ruta, búsqueda, narración)] -> [True/False]. Con memoria en 05-montaje/fotos_validadas.json."""
    memo_p = carpeta / "05-montaje" / "fotos_validadas.json"
    memo = json.loads(memo_p.read_text()) if memo_p.exists() else {}
    claves = [f"{hashlib.md5(pathlib.Path(r).read_bytes()).hexdigest()}|{q}" for r, q, _ in items]
    nuevos = [i for i, k in enumerate(claves) if k not in memo]
    for ini in range(0, len(nuevos), 12):
        lote = nuevos[ini:ini + 12]
        with tempfile.TemporaryDirectory() as d:
            hoja = Image.new("RGB", (1600, 330 * ((len(lote) + 3) // 4)), "black")
            lapiz = ImageDraw.Draw(hoja)
            for n, i in enumerate(lote):
                im = Image.open(items[i][0]).convert("RGB"); im.thumbnail((400, 300))
                x, y = n % 4 * 400, n // 4 * 330
                hoja.paste(im, (x, y + 30)); lapiz.text((x + 6, y + 6), f"#{n + 1}", fill="yellow", font_size=20)
            ruta = pathlib.Path(d) / "hoja.jpg"
            hoja.save(ruta, quality=85)
            pide = (f"Lee la imagen {ruta}. Son fotos numeradas para un video documental. Di cuáles SIRVEN. Rechaza: la que no tiene que ver "
                    "con su búsqueda o su narración (p. ej. un equipo deportivo o un letrero cualquiera), texto o logotipo suelto, captura "
                    "de pantalla, marca de agua grande, borrosa o ilegible. No intentes reconocer a nadie por la cara.\n"
                    'Responde SOLO un JSON: {"1": true, "2": false}\n\n'
                    + "\n".join(f"#{n + 1} búsqueda: {items[i][1]} | narración: {items[i][2][:160]}" for n, i in enumerate(lote)))
            r = subprocess.run(["claude", "-p", "--model", "sonnet", "--strict-mcp-config", "--setting-sources", "", "--tools", "Read",
                                "--allowedTools", "Read", "--add-dir", d], input=pide, capture_output=True, text=True, timeout=600, cwd=d)
            m = re.search(r"\{[^{}]*\}", r.stdout, re.S)
            if not m:
                raise RuntimeError(f"el validador de fotos no respondió: {(r.stdout or r.stderr)[:200]}")
            for n, ok in json.loads(m.group(0)).items():
                if 0 < int(n) <= len(lote):
                    memo[claves[lote[int(n) - 1]]] = bool(ok)
        memo_p.write_text(json.dumps(memo, indent=1))
    return [memo.get(k, False) for k in claves]


def _brave_persona(carpeta, s, usadas):
    """Respaldo de pago para una persona nombrada: busca en Brave, Claude juzga y se queda la primera buena no repetida."""
    import agregar_imagenes as ag
    from buscar_imagenes import brave_search, score_result, download, get_key
    cand = carpeta / "web_candidatas"
    pre = ag._prefijo(s)
    rutas = sorted(cand.glob(f"{pre}_b?.jpg"))
    if not rutas:
        try:
            res = [r for r in brave_search(s["busqueda"], get_key(), 12) if score_result(r) >= 0][:6]
        except Exception as e:
            print(f"  ⚠ Brave falló ({s['busqueda']}): {str(e)[:80]}"); return None
        for k, r in enumerate(res):
            try:
                download(r["properties"]["url"], cand / f"{pre}_b{k}.jpg")
            except Exception:
                pass
        rutas = sorted(cand.glob(f"{pre}_b?.jpg"))
    rutas = [r for r in rutas if min(Image.open(r).size) >= 600]
    if not rutas:
        return None
    items = [(r, s["busqueda"], s.get("covers_text", "")) for r in rutas]
    for r, ok in zip(rutas, juzgar(carpeta, items)):
        if ok and not parecida(huella(r), usadas):
            s["fuente_imagen"] = "brave"
            return r
    return None


def validar(carpeta, tl):
    """Deja en cada tarjeta imagen_web una foto válida y no repetida, o quita la tarjeta."""
    from generar_clips_remotion import _nombre_personaje
    import agregar_imagenes as ag
    carpeta = pathlib.Path(carpeta).resolve()
    nombre = _nombre_personaje(carpeta)
    webs = [s for s in tl["visual_timeline"] if s.get("type") == "imagen_web"]
    if not webs:
        return
    for s in webs:                       # candidatas gratis de cada tarjeta
        if s.get("busqueda") != nombre and not list((carpeta / "web_candidatas").glob(f"{ag._prefijo(s)}_?.jpg")):
            ag.buscar_gratis(carpeta, s)
    propias = mias(carpeta)
    opciones = {}
    for s in webs:
        web = sorted((carpeta / "web_candidatas").glob(f"{ag._prefijo(s)}_?.jpg"))
        lista = propias if s.get("busqueda") == nombre and propias else web
        if len(lista) > 1:
            puntos = ag._afinidad(s, lista)
            lista = [r for _, r in sorted(zip(puntos, lista), key=lambda x: -x[0])]
        opciones[id(s)] = lista[:6]
    items = [(r, s.get("busqueda", ""), s.get("covers_text", "")) for s in webs for r in opciones[id(s)]]
    veredicto = dict(zip([(r, q, t) for r, q, t in items], juzgar(carpeta, items)))
    usadas = [huella(carpeta / s["imagen"]) for s in tl["visual_timeline"]
              if s.get("type") == "imagen_real_x" and s.get("imagen")]
    quitar = []
    for s in webs:
        buena = None
        for r in opciones[id(s)]:
            if veredicto[(r, s.get("busqueda", ""), s.get("covers_text", ""))] and not parecida(huella(r), usadas):
                buena = r; break
        if not buena and s.get("busqueda") == nombre:        # reserva: otra foto de la carpeta, aunque encaje menos
            buena = next((r for r in propias if not parecida(huella(r), usadas)), None)
        sal = carpeta / "03-imagenes" / f"imagen_imagen_web_{s['segment_id']}.mp4"
        if not buena and s.get("origen") == "personas_reales":
            # persona nombrada: la gratis no la halló → Brave (gasta créditos); si tampoco, foto del protagonista (nunca un clip cualquiera)
            buena = _brave_persona(carpeta, s, usadas)
            if not buena:
                libre = next((r for r in propias if not parecida(huella(r), usadas)), None)
                if libre:
                    usadas.append(huella(libre)); sal.unlink(missing_ok=True)
                    s.update(type="imagen_real_x", source="manual", imagen=str(libre.relative_to(carpeta)), fuente_imagen="carpeta",
                             ia_prompt=f"foto del protagonista (no se halló: {s.get('busqueda', '')})")
                    s.pop("clip_path", None)
                    print(f"  ↪ «{s.get('busqueda', '')}»: sin foto buena, va el protagonista")
                    continue
        if not buena:
            quitar.append(s); sal.unlink(missing_ok=True); continue
        usadas.append(huella(buena))
        rel = str(buena.relative_to(carpeta))
        if s.get("imagen") != rel:
            sal.unlink(missing_ok=True); s.pop("clip_path", None)
            s["imagen"] = rel
            s["fuente_imagen"] = "carpeta" if buena in propias else s.get("fuente_imagen", "gratis")
    tl["visual_timeline"] = [s for s in tl["visual_timeline"] if s not in quitar]
    print(f"Fotos web validadas: {len(webs) - len(quitar)} buenas, {len(quitar)} sin foto válida (van con clip de YT)")

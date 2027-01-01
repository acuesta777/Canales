"""fotos_reparto.py — qué foto del protagonista toca en cada hueco: siempre la que menos ha salido en TODO el video y, a igualdad, la que salió más lejos.
Cuando una foto tiene que volver, vuelve con otro encuadre (cerca de la cara), para que no parezca la misma. Las marcadas como malas (logo pegado, borrosas) no salen más.
Registro: 05-montaje/fotos_medida.json {clip: {foto, t}} · 05-montaje/fotos_malas.json [nombres]."""
import json, pathlib, subprocess
from collections import defaultdict

RAIZ = pathlib.Path(__file__).resolve().parent


def _leer(f, vacio):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return vacio


def malas(carpeta):
    return set(_leer(pathlib.Path(carpeta) / "05-montaje" / "fotos_malas.json", []))


def marcar_mala(carpeta, foto):
    f = pathlib.Path(carpeta) / "05-montaje" / "fotos_malas.json"
    f.write_text(json.dumps(sorted(malas(carpeta) | {pathlib.Path(foto).name}), ensure_ascii=False), encoding="utf-8")


def registro(carpeta):
    return _leer(pathlib.Path(carpeta) / "05-montaje" / "fotos_medida.json", {})


def familias(carpeta, fotos):
    """{nombre: familia}. Dos archivos de la misma foto (otro tamaño u otro recorte) son una sola familia. Se calcula una vez por lista de fotos."""
    f = pathlib.Path(carpeta) / "05-montaje" / "fotos_familias.json"
    nombres, d = sorted(p.name for p in fotos), _leer(f, {})
    if d.get("fotos") == nombres:
        return d["familia"]
    fam = {n: n for n in nombres}
    try:
        import clip_semantico
        orden = sorted(fotos, key=lambda p: p.name)
        for a, b, _ in clip_semantico.parecidas([str(p) for p in orden], 0.95):
            x, y = sorted((fam[orden[a].name], fam[orden[b].name]))
            fam = {n: x if v == y else v for n, v in fam.items()}
        f.write_text(json.dumps({"fotos": nombres, "familia": fam}, ensure_ascii=False, indent=0), encoding="utf-8")
    except Exception as e:      # sin comparar: cada archivo cuenta como una foto distinta
        print(f"  ⚠ fotos iguales: no se pudieron comparar ({str(e)[:80]})")
    return fam


def elegir(carpeta, fotos, cuando=None, clip=None):
    """-> (foto, veces que ya había salido). `clip`: el archivo que se va a hacer (no se cuenta a sí mismo)."""
    carpeta = pathlib.Path(carpeta)
    fuera = malas(carpeta)
    fotos = [f for f in fotos if f.name not in fuera] or list(fotos)
    fam, usos = familias(carpeta, fotos), defaultdict(list)
    for s in _leer(carpeta / "05-montaje" / "timeline.json", {}).get("visual_timeline", []):
        if s.get("type") == "imagen_real_x" and s.get("imagen"):
            n = pathlib.Path(s["imagen"]).name
            usos[fam.get(n, n)].append(s["start_seconds"])
    for c, x in registro(carpeta).items():
        if c != clip:
            usos[fam.get(x["foto"], x["foto"])].append(x["t"])
    lejos = lambda f: min((abs(t - cuando) for t in usos[fam[f.name]] if t is not None), default=1e9) if cuando is not None else 0
    cerca = lambda f: lejos(f) < 120      # dos veces en menos de 2 minutos, solo si no hay otra
    foto = min(fotos, key=lambda f: (cerca(f), len(usos[fam[f.name]]), -lejos(f), f.name))
    return foto, len(usos[fam[foto.name]])


def anotar(carpeta, clip, foto, cuando):
    r = registro(carpeta)
    r[clip] = {"foto": pathlib.Path(foto).name, "t": cuando}
    (pathlib.Path(carpeta) / "05-montaje" / "fotos_medida.json").write_text(json.dumps(r, ensure_ascii=False, indent=0), encoding="utf-8")


def de_cerca(ruta, im):
    """La misma foto, acercada a la cara con la cabeza entera (16:9). None si no hay una cara clara o quedaría borrosa."""
    try:
        import validador_visual
        if validador_visual._palabras(validador_visual._leer([str(ruta)]).get(str(ruta), "")):
            return None      # portada o cartel: el acercamiento cortaría las letras
        from generar_clips_remotion import recorte_con_cara
        linea = subprocess.run([str(RAIZ / "leer_caras"), str(ruta)], capture_output=True, text=True, timeout=60, check=True).stdout
        caras = sorted((tuple(map(float, c.split(","))) for c in linea.strip().partition("\t")[2].split(";") if c), key=lambda c: -c[2])
        if not caras or len(caras) > 1 and caras[0][2] < 2 * caras[1][2]:
            return None
        x0, y0, x1, y1 = recorte_con_cara(im.size, caras[0], 16 / 9)
    except Exception:
        return None
    return im.crop((x0, y0, x1, y1)) if 480 <= x1 - x0 <= im.width * .85 else None

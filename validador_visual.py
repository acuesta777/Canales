#!/usr/bin/env python3
"""validador_visual.py — mira el video TERMINADO y dice en qué minuto hay algo mal a la vista. No cambia nada ni frena la entrega: avisa.

  python3 validador_visual.py <carpeta> [video.mp4]

Revisa un fotograma por segundo:
  · texto al revés: se lee cada fotograma en espejo; si ahí salen palabras de verdad que no salen al derecho, está volteado (lector de macOS)
  · televisores de más: cuenta los que se ven (CLIP local) contra el cupo: 5 por video, 1 en una prueba
  · fondos verdes o rosados: el borde de la pantalla es de ese color y liso (un jardín o un paisaje no cuenta)
Resultado en <carpeta>/05-montaje/validacion_visual.json. Todo local, sin créditos.
"""
import json, os, pathlib, re, subprocess, sys, tempfile, unicodedata
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent
LETRAS = re.compile(r"[a-záéíóúüñ]{4,}")
MARGEN_TELE = 0.02      # medido: collages sin televisor ≤ 0.015, con televisor ≥ 0.024


def _plano(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower().replace("ñ", "\0")) if not unicodedata.combining(c)).replace("\0", "ñ")


def _palabras(t):
    return set(LETRAS.findall(_plano(t)))


def _vocabulario(carpeta):
    """(palabras del guion de este video, palabras de todos los guiones del canal que salen 3 veces o más)"""
    from collections import Counter
    propias, todas = set(), Counter()
    for f in carpeta.glob("*.txt"):
        propias |= _palabras(f.read_text(encoding="utf-8", errors="ignore"))
    propias |= _palabras(carpeta.name.replace("_", " "))
    for f in list(RAIZ.glob("*/*/*.txt"))[:600]:
        if f.stat().st_size < 200_000 and not f.name.startswith("_"):
            try:
                todas.update(LETRAS.findall(_plano(f.read_text(encoding="utf-8", errors="ignore"))))
            except OSError:
                pass
    return propias, {p for p, n in todas.items() if n >= 3} | propias


def _leer(rutas):
    """{ruta: texto}, con 4 lectores a la vez."""
    trozos = [rutas[i::4] for i in range(4) if rutas[i::4]]
    out = {}

    def uno(tr):
        r = {}
        for i in range(0, len(tr), 150):
            s = subprocess.run([str(RAIZ / "leer_texto"), *tr[i:i + 150]], capture_output=True, text=True, check=True).stdout
            r.update(l.split("\t", 1) for l in s.splitlines() if "\t" in l)
        return r
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(uno, trozos):
            out.update(r)
    return out


def _grupos(segundos, hueco=2):
    """[3,4,5,9] -> [(3,5),(9,9)]"""
    g = []
    for s in sorted(segundos):
        if g and s - g[-1][1] <= hueco:
            g[-1][1] = s
        else:
            g.append([s, s])
    return [tuple(x) for x in g]


def texto_al_reves(carpeta, normales, espejo):
    propias, vocab = _vocabulario(carpeta)
    # el nombre del personaje y sus apodos: lo que el guion escribe con mayúscula en medio de una frase 3 veces o más
    from collections import Counter
    guion = " ".join(f.read_text(encoding="utf-8", errors="ignore") for f in carpeta.glob("*.txt"))
    nombre = {_plano(w) for w, k in Counter(re.findall(r"(?<=[a-záéíóúñ,] )[A-ZÁÉÍÓÚÑ][a-záéíóúñ]{3,}", guion)).items() if k >= 3}
    esp = _leer(espejo)
    dudas = [i for i, e in enumerate(espejo) if _palabras(esp.get(e, "")) & vocab]
    nor = _leer([normales[i] for i in dudas]) if dudas else {}
    vistas = {}
    for i in dudas:
        derecho = _palabras(nor.get(normales[i], ""))
        solo = (_palabras(esp[espejo[i]]) & vocab) - derecho
        # «toma» ↔ «amot»: una palabra que al derecho se lee como su reflejo no cuenta
        solo = {p for p in solo if p[::-1] not in derecho}
        if re.search(r"\d{4}", nor.get(normales[i], "")) and len(solo) == 1 and len(min(solo)) == 4:
            continue      # un año en espejo parece una palabra: «2019» se lee «sola»
        if solo:
            vistas[i] = (solo, bool(derecho & vocab))
    malos = {}
    for i, (solo, hay_derecho) in vistas.items():
        repetida = {p for p in solo if any(p in vistas.get(k, ((),))[0] for k in (i - 2, i - 1, i + 1, i + 2))}
        firmes = repetida if hay_derecho else repetida | (solo & propias) | (solo if len(solo) > 1 else set())
        # palabras cortas sueltas salen por azar (letra a mano, texturas): hace falta una de 6 letras o más, o el nombre del personaje
        if any(len(p) >= 6 or p in nombre for p in firmes):
            malos[i] = firmes
    return [{"desde": a, "hasta": b, "que": "texto al revés: «" + " ".join(sorted(set().union(*(malos[s] for s in malos if a <= s <= b)), key=len)[-4:]) + "»"}
            for a, b in _grupos(malos)]


# cosas que CLIP confunde con un televisor viejo. Elegidas midiendo: otras («a scene from an old movie», «a dark empty room») tapaban televisores de verdad
PARECIDOS = ["a bank vault door", "a wall of monitors in a control room", "an old wooden window",
             "a computer terminal with text", "an old book", "a neon sign on a wall"]


def televisores(carpeta, normales):
    from clip_semantico import matriz
    import tele_referencia as tr
    m = matriz(tr.TELE + tr.OTRO + PARECIDOS, normales)
    n = len(tr.TELE)
    p = [max(f[i] for f in m[:n]) - max(f[i] for f in m[n:]) for i in range(len(normales))]
    g = [x for x in _grupos([i for i, v in enumerate(p) if v >= MARGEN_TELE], 1) if x[1] > x[0]]      # 2 s seguidos: un fotograma suelto suele ser una transición
    try:
        import armar_todo
        cupo = 1 if armar_todo.es_prueba(carpeta) else 5
    except Exception:
        cupo = 5
    if len(g) <= cupo:
        return [], len(g), cupo
    return [{"desde": a, "hasta": b, "que": f"televisor ({k + 1} de {len(g)}; el máximo es {cupo})"} for k, (a, b) in enumerate(g)], len(g), cupo


def _borde(ruta):
    """'verde' / 'rosado' si el borde de la pantalla es de ese color y liso."""
    from PIL import Image
    im = Image.open(ruta).convert("RGB").resize((80, 45))
    px, lm = im.convert("HSV").load(), im.convert("L").load()
    borde = [(x, y) for y in range(45) for x in range(80) if y < 3 or y >= 42 or x < 4 or x >= 76]
    lum = [lm[c] for c in borde]
    media = sum(lum) / len(lum)
    if (sum((v - media) ** 2 for v in lum) / len(lum)) ** .5 > 30:      # paisaje, gente, foto a pantalla completa
        return None
    hsv = [(px[c][0] * 360 / 255, px[c][1], px[c][2]) for c in borde]
    if sum(80 < h < 168 and s > 70 and v > 35 for h, s, v in hsv) >= 0.7 * len(hsv):
        return "verde"
    if sum(300 < h < 345 and s > 60 and v > 120 for h, s, v in hsv) >= 0.7 * len(hsv):
        return "rosado"
    return None


def colores(normales):
    with ThreadPoolExecutor(6) as ex:
        r = list(ex.map(_borde, normales))
    out = []
    for nombre in ("verde", "rosado"):
        out += [{"desde": a, "hasta": b, "que": f"fondo {nombre}"} for a, b in _grupos([i for i, x in enumerate(r) if x == nombre], 1) if b > a]
    return out


def mmss(s):
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def revisar(carpeta, video=None):
    """{'avisos': [{desde, hasta, que}], 'sin_revisar': [...]}. Si una revisión falla se dice; nunca se da por buena."""
    carpeta = pathlib.Path(carpeta).resolve()
    video = pathlib.Path(video) if video else carpeta / f"{carpeta.name}_final.mp4"
    avisos, sin = [], []
    with tempfile.TemporaryDirectory(prefix="validador_") as tmp:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-filter_complex", "[0:v]fps=1:round=down,scale=1280:-2,split[a][b];[b]hflip[c]",
                        "-map", "[a]", "-q:v", "3", f"{tmp}/n%05d.jpg", "-map", "[c]", "-q:v", "3", f"{tmp}/e%05d.jpg"], check=True)
        nor, esp = (sorted(str(p) for p in pathlib.Path(tmp).glob(f"{k}*.jpg")) for k in "ne")
        if not nor:
            raise RuntimeError("no pude sacar fotogramas del video")
        with ThreadPoolExecutor(3) as ex:
            tareas = {"texto al revés": ex.submit(texto_al_reves, carpeta, nor, esp), "televisores": ex.submit(televisores, carpeta, nor),
                      "colores": ex.submit(colores, nor)}
            for nombre, t in tareas.items():
                try:
                    r = t.result()
                    avisos += r[0] if nombre == "televisores" else r
                except Exception as e:
                    sin.append(f"{nombre}: {str(e)[:120]}")
    avisos.sort(key=lambda a: a["desde"])
    res = {"video": video.name, "segundos": len(nor), "avisos": avisos, "sin_revisar": sin}
    d = carpeta / "05-montaje"
    d.mkdir(exist_ok=True)
    (d / "validacion_visual.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def leer_aviso(carpeta):
    """Líneas de la última revisión guardada, o [] si no hay."""
    try:
        return lineas(json.loads((pathlib.Path(carpeta) / "05-montaje" / "validacion_visual.json").read_text(encoding="utf-8")))
    except Exception:
        return []


def lineas(res):
    out = [f"⚠ {mmss(a['desde'])}–{mmss(a['hasta'] + 1)} {a['que']}" for a in res["avisos"]] + [f"⚠ sin revisar — {s}" for s in res["sin_revisar"]]
    return out or ["✅ Se ve bien: sin texto al revés, televisores de más ni fondos verdes o rosados"]


if __name__ == "__main__":
    print("\n".join(lineas(revisar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))))

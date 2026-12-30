#!/usr/bin/env python3
"""enmarcar_flow.py — Prepara el marco de cada imagen de Flow de un video: etiqueta (de lo que se dice) + diseño (marco_flow.plan).
  <carpeta>/05-montaje/etiquetas_marco.json   {"<segment_id>": "ETIQUETA"}  ← lo puedes corregir a mano; lo escrito ahí manda.
El render (render.py) usa preparar() y enmarca cada clip de Flow justo antes de montarlo.

  python3 enmarcar_flow.py <nicho>/<personaje>          (solo escribe/muestra las etiquetas, no renderiza)
"""
import json, pathlib, re, sys

import marco_flow

RAIZ = pathlib.Path(__file__).resolve().parent
MAX_ETIQUETA = 26


def activo(carpeta):
    """El marco va encendido salvo que metadata.json diga marco_flow: false."""
    f = pathlib.Path(carpeta) / "metadata.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("marco_flow") is not False if f.exists() else True
    except Exception:
        return True


def segmentos_flow(carpeta):
    t = json.loads((pathlib.Path(carpeta) / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))
    segs = [s for s in t.get("visual_timeline", []) if s.get("source") == "flow" or s.get("type") == "flow"]
    return sorted(segs, key=lambda s: s.get("start_seconds", 0))


def _nombre(seg):
    i = seg.get("segment_id", 0)
    n = i.split("_")[-1] if isinstance(i, str) and "_" in i else f"{int(i):04d}"
    return f"flow_{n}_zp.mp4"


def _corta(e):
    """Máx. MAX_ETIQUETA caracteres, cortando en una palabra completa."""
    e = " ".join(str(e).upper().split())
    if len(e) <= MAX_ETIQUETA:
        return e
    corte = (e[:MAX_ETIQUETA].rsplit(" ", 1)[0] or e[:MAX_ETIQUETA]).rstrip(" ,.;:-")
    while " " in corte and corte.rsplit(" ", 1)[1] in ("DE", "DEL", "LA", "EL", "LOS", "LAS", "Y", "A", "EN", "CON", "POR", "QUE"):
        corte = corte.rsplit(" ", 1)[0].rstrip(" ,.;:-")        # no dejar «…HIJO DE» colgando
    return corte


def etiqueta_simple(seg):
    """Sin IA: un año, un monto o el primer nombre propio de lo que se dice; si no hay nada, una frase neutra."""
    t = seg.get("covers_text") or seg.get("scene_description_es") or ""
    m = re.search(r"\b(1[89]\d\d|20\d\d)\b", t)
    if m:
        return f"AÑO {m.group(1)}"
    m = re.search(r"\b(\d[\d.,]*\s*(millones|mil|pesos|dólares))", t, re.I)
    if m:
        return m.group(1).upper()
    m = re.search(r"(?<![.¿¡]\s)(?<!^)\b([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+(?:de|del|la|las|los)?\s*[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)?)", t)
    return (m.group(1).upper() if m else "LO QUE PASÓ")[:MAX_ETIQUETA]


def etiquetas(carpeta, segs, log=print):
    """Etiqueta por segmento. Lo ya escrito en etiquetas_marco.json se respeta; lo que falta lo pide a Claude de una sola vez."""
    f = pathlib.Path(carpeta) / "05-montaje" / "etiquetas_marco.json"
    hechas = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    faltan = [s for s in segs if str(s.get("segment_id")) not in hechas]
    if faltan:
        try:
            import escritor_guion
            datos = [{"id": str(s["segment_id"]), "se_dice": (s.get("covers_text") or "")[:260], "imagen": (s.get("scene_description_es") or "")[:140]} for s in faltan]
            pide = ("Para cada segmento escribe una ETIQUETA que irá arriba de la imagen en un video de YouTube.\n"
                    f"Reglas: máximo {MAX_ETIQUETA} caracteres, MAYÚSCULAS, sin comillas ni punto final; sale de lo que se dice o de lo que muestra la imagen, sin inventar nada: "
                    "un lugar (ciudad, país), un año o fecha, un monto de dinero, el nombre de un objeto o documento («ARCHIVO SECRETO», «LA CARTA», «EL TESTAMENTO»), "
                    "o un hecho muy corto («SIN PRUEBAS»). No acuses a nadie ni afirmes delitos. No afirmes como hecho lo que el texto presenta como versión, rumor o duda (paternidad, culpas, causas de muerte): usa «SUPUESTO HIJO», «SU VERSIÓN», «SEGÚN…» o un dato neutro (lugar, año, objeto). No repitas etiquetas entre segmentos.\n"
                    "Responde SOLO un JSON {\"id\": \"ETIQUETA\", ...} con todos los ids.\n\n" + json.dumps(datos, ensure_ascii=False))
            r = escritor_guion.claude(pide, "Eres editor de video de YouTube. Respondes solo JSON.", 300)
            r = json.loads(re.search(r"\{.*\}", r, re.S).group(0))
            for s in faltan:
                e = str(r.get(str(s["segment_id"]), "")).strip().upper()
                hechas[str(s["segment_id"])] = _corta(e) if e else etiqueta_simple(s)
        except Exception as ex:
            log(f"⚠ Etiquetas sin IA ({str(ex)[:120]}): uso un texto simple; puedes corregirlas en {f.name}")
            for s in faltan:
                hechas[str(s["segment_id"])] = etiqueta_simple(s)
        f.write_text(json.dumps(hechas, ensure_ascii=False, indent=1), encoding="utf-8")
    return hechas


def preparar(carpeta, log=print):
    """{nombre_del_clip_flow: (diseño, etiqueta)} para todo el video, sin repetir fondos."""
    segs = segmentos_flow(carpeta)
    if not segs:
        return {}
    et = etiquetas(carpeta, segs, log)
    semilla = int.from_bytes(pathlib.Path(carpeta).name.encode()[:6].ljust(6, b"0"), "big") % 10 ** 6
    return {_nombre(s): (sp, et.get(str(s.get("segment_id")), "ARCHIVO")) for s, sp in zip(segs, marco_flow.plan(len(segs), semilla, oscuras=(pathlib.Path(carpeta) / "05-montaje" / "tramos.json").exists()))}


if __name__ == "__main__":
    c = RAIZ / sys.argv[1] if len(sys.argv) > 1 else None
    if not c or not (c / "05-montaje" / "timeline.json").exists():
        sys.exit("Uso: python3 enmarcar_flow.py <nicho>/<personaje>  (con 05-montaje/timeline.json)")
    for nombre, (sp, e) in preparar(c).items():
        print(f"{nombre:24} {sp['estilo']:10} {sp['paleta']:9} {sp['escala']:.2f}  {e}")


# ── Imágenes web: el marco se pone al crear la card, así el dashboard muestra EXACTAMENTE lo que saldrá en el render ──
def web_va_enmarcada(p):
    """80 % dentro de marco; el 20 % sin marco solo si es una foto grande (≥1000×700 y ≥50 KB). Una foto chica siempre va en marco."""
    import hashlib
    p = pathlib.Path(p)
    orig = next((q for q in (p.with_suffix(".jpg"), p.with_suffix(".jpeg"), p.with_suffix(".png"), p.with_suffix(".webp")) if q.exists()), None)
    grande = False
    if orig:
        try:
            from PIL import Image
            w, h = Image.open(orig).size
            grande = w >= 1000 and h >= 700 and orig.stat().st_size >= 50 * 1024
        except Exception:
            grande = False
    return True if not grande else int(hashlib.md5(p.name.encode()).hexdigest(), 16) % 10 < 8


def enmarcar_web(carpeta, log=print):
    """Pone dentro de su marco (fondo, color y estilo distintos, sin repetir los de Flow) las imágenes web/reales de 03-imagenes.
    El clip sin marco se guarda en 03-imagenes/_sin_marco/ (nada se borra) y <clip>.json anota cuál diseño lleva. Idempotente."""
    import shutil
    carpeta = pathlib.Path(carpeta).resolve()
    if not activo(carpeta):
        return 0
    t = json.loads((carpeta / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))
    segs = sorted([s for s in t.get("visual_timeline", []) if s.get("type") in ("imagen_web", "imagen_real_x")], key=lambda s: s.get("start_seconds", 0))
    oscuras = (carpeta / "05-montaje" / "tramos.json").exists()
    semilla = int.from_bytes(carpeta.name.encode()[:6].ljust(6, b"0"), "big") % 10 ** 6
    flow = segmentos_flow(carpeta)
    usados = {(s["estilo"], s["paleta"]) for s in marco_flow.plan(len(flow), semilla, oscuras=oscuras)} if flow else set()
    specs = iter([s for s in marco_flow.plan(900, semilla + 7, oscuras=oscuras) if (s["estilo"], s["paleta"]) not in usados])
    sin = carpeta / "03-imagenes" / "_sin_marco"
    hechas = 0
    for s in segs:
        clip = pathlib.Path(s.get("clip_path") or carpeta / "03-imagenes" / f"imagen_{s['type']}_{s.get('segment_id', 0)}.mp4")
        if s["type"] != "imagen_web" or not clip.exists() or not web_va_enmarcada(clip):
            continue
        spec = next(specs)
        marca = sin / (clip.name + ".json")
        hecho = json.loads(marca.read_text(encoding="utf-8")) if marca.exists() else {}
        if hecho.get("mtime") == int(clip.stat().st_mtime) and hecho.get("spec") == spec and hecho.get("etq") == "":
            continue
        sin.mkdir(exist_ok=True)
        crudo = sin / clip.name
        if hecho.get("mtime") != int(clip.stat().st_mtime):      # el clip es nuevo (sin marco): ese es el crudo
            shutil.copy2(clip, crudo)
        if not crudo.exists():
            continue
        tmp = clip.with_name("_m_" + clip.name)
        if marco_flow.enmarcar(crudo, tmp, spec, "", tmp=clip.parent) and tmp.exists():
            tmp.replace(clip)
            marca.write_text(json.dumps({"mtime": int(clip.stat().st_mtime), "spec": spec, "etq": ""}), encoding="utf-8")
            hechas += 1
        else:
            tmp.unlink(missing_ok=True)
            log(f"  ⚠ no pude enmarcar {clip.name}: queda sin marco")
    if hechas:
        log(f"  Imágenes web con marco: {hechas}")
    return hechas


def enmarcar_flow_cards(carpeta, log=print):
    """Igual que enmarcar_web, para las imágenes de Flow: el marco (fondo, color, estilo, etiqueta) se pone al crear la card.
    El clip sin marco queda en 03-imagenes/_sin_marco/ y el render ya no lo vuelve a enmarcar."""
    import shutil
    carpeta = pathlib.Path(carpeta).resolve()
    if not activo(carpeta):
        return 0
    marcos = preparar(carpeta, log)
    sin = carpeta / "03-imagenes" / "_sin_marco"
    hechas = 0
    for nombre, (spec, etq) in marcos.items():
        clip = carpeta / "03-imagenes" / nombre
        if not clip.exists():
            continue
        marca = sin / (clip.name + ".json")
        hecho = json.loads(marca.read_text(encoding="utf-8")) if marca.exists() else {}
        if hecho.get("mtime") == int(clip.stat().st_mtime) and hecho.get("spec") == spec and hecho.get("etq") == etq:
            continue
        sin.mkdir(exist_ok=True)
        crudo = sin / clip.name
        if hecho.get("mtime") != int(clip.stat().st_mtime):
            shutil.copy2(clip, crudo)
        if not crudo.exists():
            continue
        tmp = clip.with_name("_m_" + clip.name)
        if marco_flow.enmarcar(crudo, tmp, spec, etq, tmp=clip.parent) and tmp.exists():
            tmp.replace(clip)
            marca.write_text(json.dumps({"mtime": int(clip.stat().st_mtime), "spec": spec, "etq": etq}), encoding="utf-8")
            hechas += 1
        else:
            tmp.unlink(missing_ok=True)
            log(f"  ⚠ no pude enmarcar {clip.name}: queda sin marco")
    if hechas:
        log(f"  Imágenes de Flow con marco: {hechas}")
    return hechas

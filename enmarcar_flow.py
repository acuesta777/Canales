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

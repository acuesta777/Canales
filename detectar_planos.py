#!/usr/bin/env python3
"""Convierte en planos animados los segmentos cuya narración trae un dato.

  python3 detectar_planos.py <nicho>/<personaje>/            (escribe)
  python3 detectar_planos.py <nicho>/<personaje>/ --ver      (solo muestra)

Sirve para el timeline de cualquier arco. El número y el rótulo salen
literalmente de covers_text: no inventa nada.
"""
import json, pathlib, re, shutil, sys

MAXIMO = 0.35  # parte del total de segmentos que puede ser animada
NUM = r"(\d[\d.,]*\d|\d)"
COSAS = (r"Guantes? de Oro|Series? Mundial(?:es)?|Juegos? de Estrellas|All[- ]?Stars?|hits|jonrones|temporadas|"
         r"goles|títulos|campeonatos|premios|discos|canciones|películas|telenovelas|conciertos|partidos|"
         r"hijos|matrimonios|casas|mansiones|propiedades|autos|votos|años|países")


def detectar(texto):
    """Devuelve (cifra, rótulo, prioridad) o None."""
    m = re.search(rf"entre\s+\$?{NUM}\s+y\s+\$?{NUM}\s+millones(?:\s+de\s+(dólares|pesos|euros|bolívares))?", texto, re.I)
    if m:
        return f"{m.group(1)}–{m.group(2)}M", (m.group(3) or "millones").lower(), 0
    m = re.search(rf"\ba los {NUM} años\b", texto, re.I)
    if m:
        return m.group(1), "años de edad", 1
    m = re.search(rf"\$\s?{NUM}(\s+millones)?|{NUM}(\s+millones de|\s+mil)?\s+(dólares|pesos|euros|bolívares)", texto, re.I)
    if m:
        if m.group(1):
            return f"${m.group(1)}" + ("M" if m.group(2) else ""), "dólares", 0
        escala = (m.group(4) or "").strip().lower()
        sufijo = "M" if escala.startswith("millones") else " mil" if escala == "mil" else ""
        return f"{m.group(3)}{sufijo}", m.group(5).lower(), 0
    m = re.search(rf"{NUM}\s?(?:%|por ciento)(\s+de (?:los )?votos)?", texto, re.I)
    if m:
        return f"{m.group(1)}%", "de los votos" if m.group(2) else "por ciento", 1
    m = re.search(rf"(?<![\d.,]){NUM}\s+({COSAS})\b", texto, re.I)
    if m:
        return m.group(1), m.group(2), 1
    m = re.search(r"\b(?:en|de|desde|año)\s+((?:19|20)\d\d)\b|^[A-ZÁÉÍÓÚÑ][\w ]+,[\w ]*?\b((?:19|20)\d\d)\b", texto)
    if m:
        return m.group(1) or m.group(2), "año", 2
    return None


def marcar(segmentos):
    """Modifica los segmentos elegidos y los devuelve."""
    animados = {i for i, s in enumerate(segmentos) if s.get("type") == "plano_animado"}
    cupo = int(len(segmentos) * MAXIMO) - len(animados)
    candidatos = []
    for i, s in enumerate(segmentos):
        if s.get("type", "flow") != "flow" or s.get("clip_path") or s.get("source") not in (None, "flow"):
            continue
        d = detectar(s.get("covers_text", ""))
        if d:
            candidatos.append((d[2], i, d[0], d[1]))
    vistos = {(s.get("stat_display"), s.get("stat_label")) for s in segmentos}
    elegidos = []
    for _, i, cifra, rotulo in sorted(candidatos):
        if cupo <= 0:
            break
        if i - 1 in animados or i + 1 in animados or (cifra, rotulo) in vistos:
            continue  # nunca dos animados seguidos ni el mismo dato dos veces
        segmentos[i].update(type="plano_animado", plano_tipo="stat", animation_style="stat",
                            stat_display=cifra, stat_label=rotulo)
        animados.add(i)
        vistos.add((cifra, rotulo))
        elegidos.append(segmentos[i])
        cupo -= 1
    return sorted(elegidos, key=lambda s: s.get("start_seconds", 0))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    ruta = pathlib.Path(sys.argv[1]) / "05-montaje" / "timeline.json"
    if not ruta.exists():
        sys.exit(f"⛔ No existe {ruta}")
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    segs = datos["visual_timeline"]
    antes = sum(s.get("type") == "plano_animado" for s in segs)
    nuevos = marcar(segs)
    for s in nuevos:
        print(f"  SEG {s['segment_id']:>3}: {s['stat_display']} — {s['stat_label']}")
    print(f"Planos animados: {antes} → {antes + len(nuevos)} de {len(segs)} segmentos")
    if "--ver" in sys.argv or not nuevos:
        return
    copia = ruta.with_name("timeline.antes-planos.json")
    if not copia.exists():
        shutil.copy(ruta, copia)
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")
    print("✅ timeline.json actualizado")


if __name__ == "__main__":
    main()

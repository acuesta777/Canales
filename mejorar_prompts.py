#!/usr/bin/env python3
"""Reescribe los ia_prompt de 05-montaje/timeline.json con las 6 cajas de prompt-cine.

Uso:
  python3 mejorar_prompts.py <nicho>/<personaje>/ --ejemplos 5   # muestra antes/después, no escribe
  python3 mejorar_prompts.py <nicho>/<personaje>/                # aplica (guarda copia del original)
"""
import argparse, json, os, pathlib, re, shutil, sys, time, urllib.request

KB = pathlib.Path.home() / ".claude/skills/prompt-cine/kb"
KEY_FILE = pathlib.Path.home() / ".openrouter_key"
MODEL = "google/gemini-2.5-flash-lite"
ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
CIERRE = "no faces visible, no text, no letters, 16:9"

# Un estilo visual por nicho. Solo vocabulario fotográfico de prompt-cine (sin sujetos ni lugares,
# para que la referencia no se cuele en la escena).
ESTILOS = {
    "riqueza": {
        "encuadre": ["plano-general", "plano-entero", "plano-medio", "plano-detalle-insert",
                     "regla-de-tercios", "cuadro-dentro-del-cuadro", "lineas-guia", "espacio-negativo"],
        "angulo": ["altura-de-los-ojos", "contrapicado", "picado", "tres-cuartos", "de-espaldas", "a-ras-de-suelo"],
        "foco": ["poca-profundidad-de-campo", "foco-profundo", "primer-termino-desenfocado"],
        "luz": ["hora-dorada", "luz-de-ventana", "contraluz-rim", "nublado-suave", "low-key",
                "tungsteno-interior", "hora-azul"],
        "color": ["ambar-dorado-nostalgico", "pelicula-70s-desvaida", "kodachrome", "tierras-apagadas",
                  "naranja-y-verde-azulado", "blanco-y-negro-alto-contraste"],
    },
    "arco8": {   # noticia: sobrio, sin dorados de lujo
        "encuadre": ["plano-general", "plano-medio", "plano-detalle-insert", "cuadro-dentro-del-cuadro", "lineas-guia", "espacio-negativo"],
        "angulo": ["altura-de-los-ojos", "picado", "tres-cuartos", "de-espaldas", "a-ras-de-suelo"],
        "foco": ["poca-profundidad-de-campo", "foco-profundo", "primer-termino-desenfocado"],
        "luz": ["nublado-suave", "low-key", "contraluz-rim", "hora-azul", "luz-de-ventana"],
        "color": ["tierras-apagadas", "blanco-y-negro-alto-contraste", "naranja-y-verde-azulado"],
    },
}


SISTEMA = """You write still-image prompts for a documentary. For each item return an English prompt
built from six parts in this order, joined with ", ": framing, angle, subject + action, focus, light, color.

Rules:
- Illustrate exactly what covers_text (Spanish narration) says at that moment. One concrete subject, one frozen action.
  Use context_before/context_after only to resolve who, where and when. Never invent facts.
- Pick exactly one framing, angle, focus, light and color from STYLE OPTIONS, the one that suits the subject,
  and state each only once. Vary framing and angle between items. No camera movement. No film or director names.
- The subject and place come only from the narration and the video topic, never from STYLE OPTIONS.
  Keep the country, sport and period of the story.
- Color follows the era of the scene: before 1960 black and white film grain; 1960-1989 vintage warm faded film;
  1990-2009 modern slightly warm color; 2010 onward crisp full color. The era wins over STYLE OPTIONS.
- No recognizable faces (show from behind, hands, silhouettes, places, objects). No text or lettering.
- For accusations, abuse, violence, illness or anything involving a minor in a sensitive story, show only neutral
  places or objects (court folders, empty stadium, closed door), never a reenactment.
- Between 35 and 60 words.

Return ONLY a JSON array: [{"segment_id": N, "ia_prompt": "...", "scene_description_es": "Spanish description of the image"}]"""


def opciones(nicho):
    fichas = {x["id"]: x for x in json.loads((KB / "vocabulario-esteticas.json").read_text(encoding="utf-8"))}
    estilo = ESTILOS.get(nicho, ESTILOS["riqueza"])
    return {caja: [fichas[f"{caja}-{slug}"][caja][0]["en"] for slug in slugs] for caja, slugs in estilo.items()}


def es_reescribible(s):
    """Solo imágenes de Flow. Quedan afuera Remotion y los carteles tipográficos."""
    p = s.get("ia_prompt") or ""
    if (s.get("type") or s.get("source")) != "flow" or not p.strip() or s.get("prompt_cine"):
        return False
    return not re.search(r"remotion|text reading|typograph", p, re.I)


def llamar(clave, sistema, items):
    body = json.dumps({"model": MODEL, "temperature": 0.5, "max_tokens": 4000, "messages": [
        {"role": "system", "content": sistema},
        {"role": "user", "content": json.dumps(items, ensure_ascii=False)}]}).encode()
    req = urllib.request.Request(ENDPOINT, data=body, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {clave}"})
    for intento in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = json.loads(r.read())["choices"][0]["message"]["content"]
            raw = re.sub(r"^```(?:json)?\s*|\s*```\s*$", "", raw.strip())
            return {int(x["segment_id"]): x for x in json.loads(raw)}
        except Exception as e:
            print(f"  ⚠ intento {intento + 1} falló: {e}", file=sys.stderr)
            time.sleep(2)
    return {}


def cerrar(prompt):
    p = re.sub(r",?\s*(no faces visible|no faces|no text|no letters|16:9)\b", "", prompt, flags=re.I)
    return p.strip().rstrip(".,") + ", " + CIERRE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--ejemplos", type=int, help="mostrar N ejemplos sin escribir")
    args = ap.parse_args()

    ruta = pathlib.Path(args.carpeta) / "05-montaje" / "timeline.json"
    tl = json.loads(ruta.read_text(encoding="utf-8"))
    segs = tl["visual_timeline"]
    elegidos = [i for i, s in enumerate(segs) if es_reescribible(s)]
    if args.ejemplos:
        elegidos = elegidos[:args.ejemplos]
    if not elegidos:
        print("No hay prompts para mejorar.")
        return

    clave = KEY_FILE.read_text().strip() if KEY_FILE.exists() else os.environ.get("OPENROUTER_API_KEY", "")
    if not clave:
        sys.exit("ERROR: falta la clave de OpenRouter (~/.openrouter_key)")

    nicho = tl.get("nicho") or ruta.resolve().parents[2].name
    import animaciones
    if animaciones.arco_de(ruta.resolve().parents[1]) == "8":
        nicho = "arco8"
    sistema = (SISTEMA + f"\n\nVIDEO: {tl.get('personaje', '')} ({nicho})\nSTYLE OPTIONS: "
               + json.dumps(opciones(nicho), ensure_ascii=False))

    hechos = 0
    for ini in range(0, len(elegidos), 8):
        lote = elegidos[ini:ini + 8]
        items = [{"segment_id": segs[i]["segment_id"],
                  "covers_text": segs[i].get("covers_text", ""),
                  "context_before": segs[i - 1].get("covers_text", "") if i else "",
                  "context_after": segs[i + 1].get("covers_text", "") if i + 1 < len(segs) else ""}
                 for i in lote]
        nuevos = llamar(clave, sistema, items)
        for i in lote:
            s = segs[i]
            n = nuevos.get(int(s["segment_id"]))
            if not n or len(n.get("ia_prompt", "").split()) < 15:
                continue
            nuevo = cerrar(n["ia_prompt"])
            if args.ejemplos:
                print(f"\nSEG {s['segment_id']} — audio: {s.get('covers_text', '')[:110]}\n"
                      f"  ANTES:   {s['ia_prompt']}\n  DESPUÉS: {nuevo}")
            s["ia_prompt"] = nuevo
            s["scene_description_es"] = n.get("scene_description_es") or s.get("scene_description_es", "")
            s["prompt_cine"] = True
            hechos += 1

    print(f"\n{hechos}/{len(elegidos)} prompts mejorados" + (" (solo vista previa)" if args.ejemplos else ""))
    if args.ejemplos or not hechos:
        sys.exit(0 if hechos else 1)
    copia = ruta.with_name("timeline.antes-prompt-cine.json")
    if not copia.exists():
        shutil.copy2(ruta, copia)
    tmp = ruta.with_suffix(".tmp")
    tmp.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ruta)
    print(f"Guardado. Original en {copia.name}")
    if hechos < len(elegidos):
        sys.exit(1)


if __name__ == "__main__":
    main()

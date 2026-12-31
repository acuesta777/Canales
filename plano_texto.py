#!/usr/bin/env python3
"""Planos de SOLO TEXTO: una cosa que nombra la narración («Prueba de ADN») y no tiene foto clara sale escrita en grande y animada.
Los crea validar_fotos (al armar) y «Rechazar» / «Corregir fotos» del dashboard (reemplazos_cards.py)."""
import json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

RAIZ = pathlib.Path(__file__).resolve().parent


def rotulo(s, nombre):
    """Lo que va escrito: la cosa que se nombra; si la búsqueda es larga o lleva al protagonista, la idea de la frase."""
    from validar_fotos import _llano
    import generar_clips_remotion as g
    cosa = (s.get("mencion") or s.get("busqueda") or "").strip()
    dicho, w = _llano(s.get("covers_text", "")), _llano(cosa).split()
    junto = _llano(cosa) in dicho                                                           # «Meganoticias», tal cual
    partes = w[1:2] == ["de"] and all(f" {x} " in dicho for x in w if len(x) > 2)              # «prueba de ADN» dicha en dos trozos
    if w and len(w) <= 4 and _llano(nombre) not in _llano(cosa) and (junto or partes):
        texto = cosa
    else:
        enteras = [re.sub(r"^(pero|y|aunque)[ ,]+", "", f.strip(), flags=re.I) for f in re.findall(r"[^.!?]+[.!?]", s.get("covers_text", ""))]
        enteras = [f.strip(" .") for f in enteras if len(f.split()) >= 3 and len(f) <= 45]      # una oración entera que quepa
        texto = _idea(s.get("covers_text", "")) or (enteras or [""])[0] or g._frases_cortas(s.get("covers_text", ""))[0].rstrip("…").strip()
    return texto[:1].upper() + texto[1:]


def _idea(frase):
    """Rótulo corto con palabras de la frase, para cuando la cosa no se nombra tal cual."""
    import escritor_guion
    from validar_fotos import _llano
    dicho, t = _llano(frase), ""
    for _ in range(2):      # si no cumple, se pide otra vez
      try:
        t = escritor_guion.claude("Escribe un rótulo de 2 a 6 palabras (máximo 40 caracteres) que sea una idea COMPLETA de esta narración y se entienda solo, "
                                  "sin terminar en artículo, preposición ni verbo sin complemento. Usa SOLO palabras que aparecen en ella. Responde solo el rótulo.\n" + frase,
                                  "Respondes solo el rótulo, en español.", 120).strip(" .\"«»\n")
      except Exception:
        continue
      if 3 < len(t) <= 45 and all(f" {w} " in dicho for w in _llano(t).split()):
        return t
    return ""


def convertir(carpeta, tl, s):
    """Cambia en el sitio la tarjeta `s` por un plano de solo texto. No dibuja ni guarda. False si no hay texto o estilo."""
    import timeline_nuevo as n
    from generar_clips_remotion import _nombre_personaje
    texto = s.get("texto_grande") or rotulo(s, _nombre_personaje(carpeta))
    ids, malos = n._ids_estilos()
    planos = sorted((x for x in tl["visual_timeline"] if x.get("type") == "plano_animado" and x is not s), key=lambda x: abs(x["start_seconds"] - s["start_seconds"]))
    cerca, usos = {x.get("atlas_id") for x in planos[:4]} | {s.get("atlas_id")}, [x.get("atlas_id") for x in planos]
    libres = sorted((usos.count(a), e, a) for e, a in ids.items() if a in n.repetibles() and a not in malos and a not in cerca)
    if not texto or not libres:
        return False
    antes = {k: s[k] for k in ("busqueda", "mencion", "imagen", "rechazadas") if s.get(k)}
    nuevo = n.plano_con_estilo({k: s[k] for k in ("start_seconds", "end_seconds", "duration")}, {"estilo": libres[0][1], "texto": s.get("covers_text", "")}, s["segment_id"])
    nuevo.update(texto_grande=texto, ia_prompt=f"Texto en grande: {texto}", scene_description_es=f"[Texto en grande] {texto}",
                 vuelta=s["vuelta"] + 1 if "vuelta" in s else 0, web_antes=s.get("web_antes") or antes,
                 clip_path=str(pathlib.Path(carpeta) / "03-imagenes" / f"plano_animado_{s['segment_id']}.mp4"))
    s.clear(); s.update(nuevo)
    return True


def dibujar(carpeta, solo=None):
    """Dibuja los que falten (2 a la vez). Devuelve los que no salieron."""
    carpeta = pathlib.Path(carpeta).resolve()
    segs = json.loads((carpeta / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
    faltan = [s for s in segs if s.get("texto_grande") and (solo is None or s["segment_id"] in solo) and not pathlib.Path(s["clip_path"]).exists()]

    def uno(s):
        subprocess.run([sys.executable, str(RAIZ / "generar_clips_remotion.py"), str(carpeta), "--seg", str(s["segment_id"]), "--workers", "1"],
                       cwd=RAIZ, capture_output=True, text=True, timeout=900)
        ok = pathlib.Path(s["clip_path"]).exists()
        print(f"  {'✓' if ok else '⚠ no salió'} texto en grande «{s['texto_grande']}» ({s['segment_id']})", flush=True)
        return None if ok else s["segment_id"]
    with ThreadPoolExecutor(2) as ex:
        return [x for x in ex.map(uno, faltan) if x is not None]

#!/usr/bin/env python3
"""repasar_estilos.py — Quita los estilos de plano animado REPETIDOS de un timeline ya armado (regla: un estilo no se repite en el mismo video).
Recorre los planos del Atlas en orden; si el estilo ya salió, vuelve a elegir con agregar_planos.elegir (que ahora no repite). No toca Flow ni fichas.
  python3 repasar_estilos.py <carpeta>      → cambia timeline.json (copia en _backup/) y dice qué segmentos hay que volver a renderizar"""
import json, pathlib, shutil, sys, time
from collections import Counter

import agregar_planos as ap

AQUI = pathlib.Path(__file__).resolve().parent


def repasar(carpeta):
    carpeta = pathlib.Path(carpeta).resolve()
    sys.path.insert(0, str(AQUI))
    argv, sys.argv = sys.argv, [sys.argv[0], str(carpeta)]
    import generar_timeline_atlas as atlas
    sys.argv = argv
    import animaciones, estilos
    ftl = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(ftl.read_text(encoding="utf-8"))
    ap.apagados.clear(); ap.apagados.update(animaciones.apagadas(animaciones.arco_de(carpeta)))
    ap.preferidos.clear(); ap.preferidos.update(estilos.juntar(carpeta, "planos"))
    ap.en_ruta.clear()
    registro = AQUI / "_config" / "elenco_videos.json"
    elencos = json.loads(registro.read_text()) if registro.exists() else {}
    otros = [v for k, v in elencos.items() if k != carpeta.name]
    previos = set(otros[-1]) if otros else set()
    planos = sorted((s for s in tl["visual_timeline"] if s.get("type") == "plano_animado" and "ficha" not in s and s.get("atlas_id")),
                    key=lambda s: s["start_seconds"])
    usados, recientes, cambiados = Counter(), [], []
    for s in planos:
        aid = s["atlas_id"]
        if usados[aid]:
            texto = s.get("covers_text", "")
            estilo, nid, tipo, relleno = ap.elegir(atlas, texto, usados, recientes, None, previos, carpeta.name)
            if nid != aid and not usados[nid]:
                extra = {} if relleno else atlas.extract_extra(tipo, texto)
                s.update(plano_tipo=tipo, atlas_style=estilo, atlas_id=nid, relleno=relleno,
                         ia_prompt=atlas.gen_prompt(tipo, estilo, nid, texto, extra), scene_description_es=f"[{estilo} {nid}] {texto[:100]}")
                s.pop("periodico", None)
                if nid == "#26":
                    s["periodico"] = {"titular": ap.titular_automatico(texto)}
                if nid == "V04":
                    s["lugares"] = list(atlas.extract_lugares(texto))
                cambiados.append((s["segment_id"], aid, nid))
                print(f"  seg {s['segment_id']}: {aid} repetido → {nid} ({estilo})")
                aid = nid
        usados[aid] += 1
        recientes.append(aid)
    if cambiados:
        (carpeta / "_backup").mkdir(exist_ok=True)
        shutil.copy2(ftl, carpeta / "_backup" / f"timeline_antes_de_repasar_estilos_{time.strftime('%H%M')}.json")
        ftl.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    rep = [a for a, n in usados.items() if n > 1]
    print(f"✓ {len(cambiados)} estilos cambiados. Siguen repetidos (no había otro que encajara): {rep or 'ninguno'}")
    return cambiados


if __name__ == "__main__":
    repasar(sys.argv[1])

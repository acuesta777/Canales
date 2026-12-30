"""Qué imagen del ZIP de Flow va con cada prompt: por el nombre del archivo (palabras raras pesan más); el contenido (CLIP) desempata.
Se reparte de la pareja más segura a la menos segura, no por orden de segmento."""
import math, pathlib, re, tempfile

VACIAS = {"cinematic", "hyperrealistic", "photo", "lighting", "with", "and", "the", "focus", "its", "for", "jpg", "jpeg", "png", "webp", "text", "letters", "faces", "visible"}


def palabras(t):
    t = re.sub(r"[0-9a-f]{8}(?=\.\w+$)", " ", t.lower())
    return {w for w in re.findall(r"[a-z]{3,}", t) if w not in VACIAS}


def emparejar(z, nombres, segs):
    from clip_semantico import puntuar_imagenes
    prompts = [s.get("ia_prompt", "").split(", cinematic lighting")[0] for s in segs]
    pp = [palabras(p) for p in prompts]
    idf = lambda w: math.log((len(pp) + 1) / (1 + sum(w in p for p in pp))) + 0.1
    with tempfile.TemporaryDirectory() as tmp:
        rutas = []
        for i, n in enumerate(nombres):
            r = pathlib.Path(tmp) / f"{i}{pathlib.Path(n).suffix}"
            r.write_bytes(z.read(n))
            rutas.append(str(r))
        visto = puntuar_imagenes([dict(texto=p, rutas=rutas) for p in prompts])
    parejas = []
    for j, p in enumerate(pp):
        for i, n in enumerate(nombres):
            pn = palabras(pathlib.Path(n).name)
            nombre = sum(idf(w) for w in pn & p) / (sum(idf(w) for w in pn) or 1)
            cobertura = sum(idf(w) for w in pn & p) / (sum(idf(w) for w in p) or 1)
            # manda el NOMBRE (Flow lo saca del prompt); lo que se ve en la imagen solo desempata
            parejas.append(((round(nombre + 0.5 * cobertura, 2), visto[j][i]), j, i))
    out, usadas = {}, set()
    for _p, j, i in sorted(parejas, reverse=True):
        sid = segs[j].get("segment_id", 0)
        if sid not in out and i not in usadas:
            out[sid] = nombres[i]
            usadas.add(i)
    return out

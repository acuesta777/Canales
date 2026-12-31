#!/usr/bin/env python3
"""caras_protagonista.py — ¿en qué segundos del video de referencia sale el PROTAGONISTA? Compara las caras del video con las fotos que
puso el usuario en fotos_protagonista/. Todo en el Mac: leer_caras (Vision) encuentra las caras y CLIP (.venv_clip) mide el parecido.
El límite sale de las propias fotos (qué tanto se parecen entre sí), así sirve para cualquier protagonista.

  parecidos(carpeta, cuadros) -> {"limite": x, "cuadros": {nombre: mejor parecido}}   ({} si no hay al menos 5 fotos con cara)
"""
import json, pathlib, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
PY = RAIZ / ".venv_clip" / "bin" / "python"


def parecidos(carpeta, cuadros):
    fotos = [str(p) for p in sorted((pathlib.Path(carpeta) / "fotos_protagonista").glob("*")) if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
    if len(fotos) < 5 or not PY.exists() or not (RAIZ / "leer_caras").exists():
        return {}
    r = subprocess.run([str(PY), __file__], input=json.dumps({"fotos": fotos, "cuadros": [str(c) for c in cuadros]}), capture_output=True, text=True, timeout=900)
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or ["sin detalle"])[-1][:160])
    return json.loads(r.stdout.strip().splitlines()[-1])


def _recortes(rutas):
    from PIL import Image
    out = []
    for k in range(0, len(rutas), 200):
        r = subprocess.run([str(RAIZ / "leer_caras"), *rutas[k:k + 200]], capture_output=True, text=True, check=True)
        for linea in r.stdout.splitlines():
            ruta, _, cajas = linea.partition("\t")
            if not cajas:
                continue
            im = Image.open(ruta).convert("RGB")
            for caja in cajas.split(";"):
                x, y, w, h = map(float, caja.split(","))
                if h * im.height < 45:      # cara muy chica: no se puede comparar
                    continue
                cx, cy, m = (x + w / 2) * im.width, (y + h / 2) * im.height, max(w * im.width, h * im.height) * 0.72
                out.append((ruta, im.crop((int(cx - m), int(cy - m), int(cx + m), int(cy + m))).resize((224, 224))))
    return out


if __name__ == "__main__":
    import torch
    import clip_semantico
    d = json.load(sys.stdin)
    propias, ajenas = _recortes(d["fotos"]), _recortes(d["cuadros"])
    if len(propias) < 5:
        print("{}")
        sys.exit()
    m, pre, _, _ = clip_semantico._modelo()

    def medir(lista):
        with torch.no_grad():
            v = torch.cat([m.encode_image(torch.stack([pre(x[1]) for x in lista[i:i + 32]])) for i in range(0, len(lista), 32)])
            return v / v.norm(dim=1, keepdim=True)
    P = medir(propias)
    k = min(5, len(propias) - 1)
    entre = P @ P.T
    entre.fill_diagonal_(-1)
    limite = min(0.78, max(0.70, float(entre.topk(k, dim=1).values.mean(1).quantile(0.15))))
    res = {}
    if ajenas:
        s = (medir(ajenas) @ P.T).topk(k, dim=1).values.mean(1)
        for (ruta, _), x in zip(ajenas, s):
            n = pathlib.Path(ruta).name
            res[n] = max(res.get(n, 0), round(float(x), 3))
    print(json.dumps({"limite": round(limite, 3), "cuadros": res}))

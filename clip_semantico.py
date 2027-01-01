#!/usr/bin/env python3
"""Empareja clips con lo que se narra, usando CLIP multilingüe (corre en .venv_clip).

  clip_semantico.py indexar <carpeta>      -> clips/_clip_emb.json (una vez por video)
  clip_semantico.py buscar <carpeta> "texto narrado" [n]
Como módulo (desde armar_relleno): ranking(carpeta, texto) llama a este mismo script con el venv.
"""
import json, pathlib, subprocess, sys, tempfile

MODELO, PESOS = "xlm-roberta-base-ViT-B-32", "laion5b_s13b_b90k"
RAIZ = pathlib.Path(__file__).parent
PY = RAIZ / ".venv_clip" / "bin" / "python"


def _modelo():
    import open_clip, torch
    m, _, pre = open_clip.create_model_and_transforms(MODELO, pretrained=PESOS)
    return m.eval(), pre, open_clip.get_tokenizer(MODELO), torch


def indexar(carpeta):
    from PIL import Image
    carpeta = pathlib.Path(carpeta)
    m, pre, _, torch = _modelo()
    ruta = carpeta / "clips" / "_clip_emb.json"
    emb = json.loads(ruta.read_text()) if ruta.exists() else {}
    clips = [f for f in sorted((carpeta / "clips").glob("*.mp4")) if f.name not in emb]
    tmp = pathlib.Path(tempfile.mkdtemp())
    for i, c in enumerate(clips):
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(c)]) or 5)
        ims = []
        for k, t in enumerate((dur * .25, dur * .7)):
            f = tmp / f"{k}.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(c), "-frames:v", "1", str(f)])
            if f.exists():
                ims.append(pre(Image.open(f).convert("RGB")))
                f.unlink()
        if not ims:
            continue
        with torch.no_grad():
            v = m.encode_image(torch.stack(ims)).mean(0)
            emb[c.name] = (v / v.norm()).tolist()
        if i % 40 == 0:
            print(f"  {i}/{len(clips)}", flush=True)
    ruta.write_text(json.dumps(emb))
    print(f"Indexados {len(emb)} clips")


def buscar(carpeta, texto, n=10):
    carpeta = pathlib.Path(carpeta)
    emb = json.loads((carpeta / "clips" / "_clip_emb.json").read_text())
    m, _, tok, torch = _modelo()
    with torch.no_grad():
        t = m.encode_text(tok([texto]))[0]
        t = t / t.norm()
    pun = {k: float(torch.tensor(v) @ t) for k, v in emb.items()}
    return sorted(pun.items(), key=lambda x: -x[1])[:n]


def ranking(carpeta, textos):
    """textos: lista de frases -> lista de dicts {clip: puntaje}, una sola carga del modelo."""
    r = subprocess.run([str(PY), __file__, "lote", str(carpeta)], input=json.dumps(textos),
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def matriz(textos, rutas):
    """textos x rutas -> puntajes (una sola carga del modelo; cada imagen se codifica una vez)."""
    r = subprocess.run([str(PY), __file__, "matriz"], input=json.dumps(dict(textos=textos, rutas=rutas)),
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def parecidas(rutas, minimo):
    """Parejas de imágenes casi iguales: [(i, j, parecido)], las más parecidas primero."""
    r = subprocess.run([str(PY), __file__, "parecidas"], input=json.dumps(dict(rutas=rutas, minimo=minimo)), capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


_servidor, _turno = None, __import__("threading").Lock()


def puntuar_imagenes(pedidos):
    """pedidos: [{texto, rutas}] -> [[puntaje por ruta]] (corre en el venv). El modelo se carga UNA vez por programa y queda encendido:
    antes se cargaba en cada llamada (unos 6 s, dos veces por foto)."""
    global _servidor
    with _turno:
        for _ in range(2):
            if _servidor is None or _servidor.poll() is not None:
                _servidor = subprocess.Popen([str(PY), __file__, "servidor"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            try:
                _servidor.stdin.write(json.dumps(pedidos) + "\n"); _servidor.stdin.flush()
                while linea := _servidor.stdout.readline():
                    if linea.startswith("R "):
                        return json.loads(linea[2:])
            except (BrokenPipeError, OSError):
                pass
            _servidor.kill(); _servidor = None
    # el encendido falló dos veces: como antes, una carga por llamada
    r = subprocess.run([str(PY), __file__, "imagenes"], input=json.dumps(pedidos), capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "indexar":
        indexar(a[2])
    elif a[1] == "buscar":
        for k, v in buscar(a[2], a[3], int(a[4]) if len(a) > 4 else 10):
            print(f"{v:.3f} {k}")
    elif a[1] == "parecidas":
        from PIL import Image
        m, pre, _, torch = _modelo()
        p = json.loads(sys.stdin.read())
        with torch.no_grad():
            v = torch.cat([m.encode_image(torch.stack([pre(Image.open(f).convert("RGB")) for f in p["rutas"][i:i + 32]])) for i in range(0, len(p["rutas"]), 32)])
            v = v / v.norm(dim=-1, keepdim=True)
            s = (v @ v.T).tolist()
        n = len(s)
        print(json.dumps(sorted(((i, j, round(s[i][j], 4)) for i in range(n) for j in range(i + 1, n) if s[i][j] >= p["minimo"]), key=lambda x: -x[2])))
    elif a[1] in ("imagenes", "servidor"):      # servidor: una línea de pedidos → una línea «R [...]»; termina cuando se cierra la entrada
        from PIL import Image
        m, pre, tok, torch = _modelo()
        for entrada in ([sys.stdin.read()] if a[1] == "imagenes" else iter(sys.stdin.readline, "")):
            res = []
            for p in json.loads(entrada):
                with torch.no_grad():
                    t = m.encode_text(tok([p["texto"]]))[0]; t = t / t.norm()
                    fila = []
                    for r in p["rutas"]:
                        try:
                            v = m.encode_image(pre(Image.open(r).convert("RGB")).unsqueeze(0))[0]
                            fila.append(float((v / v.norm()) @ t))
                        except Exception:
                            fila.append(-1.0)
                res.append(fila)
            print(("R " if a[1] == "servidor" else "") + json.dumps(res), flush=True)
    elif a[1] == "matriz":      # {"textos": [...], "rutas": [...]} -> [[puntaje por ruta] por texto]; codifica cada imagen una vez
        from PIL import Image
        m, pre, tok, torch = _modelo()
        d = json.loads(sys.stdin.read())
        with torch.no_grad():
            T = m.encode_text(tok(d["textos"])); T = T / T.norm(dim=1, keepdim=True)
            V = []
            for i in range(0, len(d["rutas"]), 64):
                lote = []
                for r in d["rutas"][i:i + 64]:
                    try:
                        lote.append(pre(Image.open(r).convert("RGB")))
                    except Exception:
                        lote.append(torch.zeros(3, 224, 224))
                v = m.encode_image(torch.stack(lote)); V.append(v / v.norm(dim=1, keepdim=True))
            S = (T @ torch.cat(V).T).tolist() if V else [[] for _ in d["textos"]]
        print(json.dumps(S))
    elif a[1] == "lote":
        carpeta = pathlib.Path(a[2])
        emb = json.loads((carpeta / "clips" / "_clip_emb.json").read_text())
        m, _, tok, torch = _modelo()
        textos = json.loads(sys.stdin.read())
        with torch.no_grad():
            T = m.encode_text(tok(textos)); T = T / T.norm(dim=1, keepdim=True)
        names = list(emb); V = torch.tensor([emb[k] for k in names])
        S = (T @ V.T).tolist()
        print(json.dumps([dict(zip(names, row)) for row in S]))

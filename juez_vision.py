#!/usr/bin/env python3
"""
juez_vision.py — Juez de visión (Claude) para clips/fotos del relleno. GENÉRICO.

Mira 3 fotogramas de cada clip (o la foto) y responde con JSON:
  ok · motivo · marca_agua · es_real · es_el_personaje
Solo juzga los DUDOSOS (afinidad CLIP < --umbral) salvo --todos.
Los clips buscados (buscado_*.mp4) rechazados se quitan de clips/google/_buscados.json
para que el relleno use otro clip. Resultado: 05-montaje/juez_vision.json

Uso:
  python3 juez_vision.py <carpeta> [--umbral 0.25] [--todos] [--max 60] [--personaje "Omar Vizquel"]
                                   [--aplicar] [--backend auto|api|cli]

Backend: 'api' si hay ~/.anthropic_key o ANTHROPIC_API_KEY (céntimos por juicio);
si no, 'cli' = `claude -p` con la suscripción de Claude Code (sin clave).
"""
import argparse, base64, json, os, pathlib, re, subprocess, sys, tempfile, urllib.request

MODELO_API = "claude-haiku-5-5"
PROMPT = """Eres juez de un video documental. La frase narrada es:
"{texto}"
{personaje}
Mira la imagen ({que}). Responde SOLO un JSON, sin texto extra:
{{"ok": true|false, "motivo": "máx 12 palabras",
 "marca_agua": true|false,   // logo/rótulo de otro canal o cadena de TV visible
 "es_real": true|false,      // foto/video real, no ilustración ni IA
 "es_el_personaje": "si"|"no"|"no_se",
 {filtro}
 "ilustra": "si"|"no"}}         // "si" SOLO si se ve algo concreto que la frase nombra (esa persona, lugar, objeto o acción). Si solo aparece el protagonista hablando, cantando o posando y la frase habla de otra cosa: "no". No cambia "ok"
{regla}"""


REGLA_GENERAL = ("ok=true si la imagen ilustra razonablemente la frase, no tiene marca de otro canal y es real. "
                 "Si la frase es abstracta (dinero, contratos, polémicas, emociones), basta con que sea material limpio del mismo "
                 "deporte/mundo del protagonista, sin marca de agua: NO lo rechaces por ser genérico.")
REGLA_PROTAGONISTA = ("Esta imagen es una foto del protagonista: aunque la frase sea abstracta (dinero, familia, emociones) "
                      "ok=true si es el protagonista o su mundo; ok=false SOLO si hay marca de otro canal, es otra persona claramente distinta, "
                      "o no tiene relación alguna.")


def montaje(ruta: pathlib.Path, destino: pathlib.Path) -> str:
    """3 fotogramas lado a lado (clip) o la foto misma. Devuelve descripción."""
    if ruta.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ruta), "-vf", "scale=960:-2", str(destino)], check=True)
        return "una foto"
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ruta)]).decode().strip() or 3)
    partes = []
    for i, f in enumerate((0.2, 0.5, 0.8)):
        p = destino.with_name(f"{destino.stem}_{i}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{dur*f:.2f}", "-i", str(ruta), "-frames:v", "1", "-vf", "scale=480:-2", str(p)], check=True)
        partes.append(p)
    ins = sum([["-i", str(p)] for p in partes], [])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", "hstack=inputs=3", str(destino)], check=True)
    for p in partes:
        p.unlink(missing_ok=True)
    return "3 fotogramas de un clip, de izquierda a derecha"


def _json(txt: str):
    m = re.search(r"\{.*\}", txt, re.S)
    return json.loads(m.group(0)) if m else None


def juzgar_api(img: pathlib.Path, prompt: str, key: str):
    body = {"model": MODELO_API, "max_tokens": 300, "messages": [{"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(img.read_bytes()).decode()}},
        {"type": "text", "text": prompt}]}]}
    base = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
    req = urllib.request.Request(base + "/v1/messages", json.dumps(body).encode(),
                                 {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=90))
    return _json(r["content"][0]["text"])


def juzgar_cli(img: pathlib.Path, prompt: str):
    # el prompt va por stdin: --add-dir/--allowedTools son variádicas y se lo tragan
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--tools", "Read", "--allowedTools", "Read",
                        "--strict-mcp-config", "--setting-sources", "",      # sin contexto de Claude Code: ~23x más barato
                        "--system-prompt", "Eres un juez de imágenes. Responde solo JSON."],
                       cwd=str(img.parent),
                       input=f"Lee la imagen {img} con la herramienta Read y luego:\n{prompt}",
                       capture_output=True, text=True, timeout=180)
    v = _json(r.stdout)
    if v is None:
        sys.exit(f"❌ claude -p no respondió: {(r.stdout or r.stderr).strip()[:300]}\n"
                 "   Inicia sesión (claude auth login) o guarda una clave en ~/.anthropic_key y usa --backend api")
    return v


def clave():
    p = pathlib.Path.home() / ".anthropic_key"
    if p.exists():
        return p.read_text().strip()
    return os.environ.get("ANTHROPIC_API_KEY")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta")
    ap.add_argument("--umbral", type=float, default=0.25)
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--max", type=int, default=60)
    ap.add_argument("--personaje", default="")
    ap.add_argument("--solo-buscados", action="store_true", help="solo los clips buscados_*")
    ap.add_argument("--hasta", type=float, default=900, help="solo juzga huecos que empiezan antes (def. minuto 15)")
    ap.add_argument("--aplicar", action="store_true", help="quitar de _buscados.json los clips rechazados")
    ap.add_argument("--backend", default="auto", choices=["auto", "api", "cli"])
    a = ap.parse_args()

    car = pathlib.Path(a.carpeta)
    prop = json.load(open(car / "05-montaje" / "relleno_propuesta.json"))
    k = clave()
    backend = a.backend if a.backend != "auto" else ("api" if k else "cli")
    if backend == "api" and not k:
        sys.exit("❌ backend api sin clave (~/.anthropic_key o ANTHROPIC_API_KEY)")
    pers = f'El protagonista es {a.personaje}.' if a.personaje else ""

    cand = [r for r in prop if r.get("tipo") in ("yt", "grande", "chica") and r.get("clip") or r.get("buscado")]
    if not a.todos:
        cand = [r for r in cand if r.get("buscado") or (r.get("afinidad") is not None and r["afinidad"] < a.umbral)]
    if a.solo_buscados:
        # lo que se acaba de buscar está en _buscados.json: la propuesta se calculó ANTES y en un video nuevo aún no lo trae
        bp = car / "clips" / "google" / "_buscados.json"
        reg = json.load(open(bp)) if bp.exists() else {}
        cand = [{**r, "clip": reg[str(round(r["inicio"]))]} for r in prop if str(round(r["inicio"])) in reg]
    cand = [r for r in cand if r["inicio"] < a.hasta][:a.max]
    print(f"Juez ({backend}): {len(cand)} candidatos")

    res_path = car / "05-montaje" / "juez_vision.json"
    res = json.load(open(res_path)) if res_path.exists() else {}
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="juez_"))
    import tramos_protagonista
    filtro = tramos_protagonista.filtro(car)      # casilla «Filtrar clips que contengan» del paso 10; vacía = no se filtra nada
    linea = f'"filtrado": true|false,     // se ve claramente, como parte importante de la imagen, algo de esto: {filtro}' if filtro else ""
    rechazados = []
    def uno(n, r):
        clave_r = f"{round(r['inicio'])}"
        base = r["clip"]
        if clave_r in res and res[clave_r].get("clip") == base and res[clave_r].get("filtro", "") == filtro:
            if not res[clave_r].get("ok"):      # ya se había rechazado: que tampoco entre esta vez
                rechazados.append((clave_r, base))
            return
        ruta = next((p for p in (car / "clips" / "google" / base, car / "clips" / base, car / "clips" / "fotos" / base) if p.exists()), None)
        if ruta is None:
            ruta = next(iter(car.rglob(base)), None)
        if ruta is None:
            return
        img = tmp / f"{clave_r}.jpg"
        try:
            que = montaje(ruta, img)
            es_foto = base.startswith(("foto_", "foto_g_"))
            prompt = PROMPT.format(texto=r["texto"][:300], filtro=linea, personaje=pers, que=que,
                                   regla=REGLA_PROTAGONISTA if es_foto else REGLA_GENERAL)
            v = juzgar_api(img, prompt, k) if backend == "api" else juzgar_cli(img, prompt)
        except Exception as e:
            print(f"  [{n}] {base}: error {e}")
            return
        if not v:
            print(f"  [{n}] {base}: sin respuesta")
            return
        v["clip"], v["filtro"] = base, filtro
        if filtro and v.get("filtrado") and not es_foto:
            v["ok"], v["motivo"] = False, f"Contiene algo que pediste filtrar. {v.get('motivo', '')}"
        with candado:
            res[clave_r] = v
            if not v.get("ok"):
                rechazados.append((clave_r, base))
            json.dump(res, open(res_path, "w"), ensure_ascii=False, indent=1)
        marca = "✅" if v.get("ok") else "❌"
        print(f"  [{n}/{len(cand)}] {marca} {base} {v.get('motivo','')}")

    import threading
    from concurrent.futures import ThreadPoolExecutor
    candado = threading.Lock()
    with ThreadPoolExecutor(4) as ex:      # cada juicio es una espera de red: 4 a la vez
        list(ex.map(uno, range(1, len(cand) + 1), cand))

    if a.aplicar and rechazados:
        bp = car / "clips" / "google" / "_buscados.json"
        if bp.exists():
            b = json.load(open(bp))
            quitar = [c for c, f in rechazados if f.startswith("buscado_") and b.get(c) == f]
            for c in quitar:
                b.pop(c)
            json.dump(b, open(bp, "w"), ensure_ascii=False, indent=1)
            print(f"Quitados {len(quitar)} clips buscados rechazados de _buscados.json")
    if a.solo_buscados:
        import conteo_clips
        c = conteo_clips.de_juez({k: v for k, v in res.items() if str(v.get("clip", "")).startswith("buscado_")})
        conteo_clips.anotar(car, **c)
        print(f"Conteo: {c['de_verdad']} de {c['medidos']} clips medidos van de verdad con la frase")
    ok = sum(1 for v in res.values() if v.get("ok"))
    print(f"Resumen: {ok} ok / {len(res)} juzgados → {res_path}")


if __name__ == "__main__":
    main()

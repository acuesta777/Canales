#!/usr/bin/env python3
"""
musica_banco.py — Banco centralizado de música por nicho con rotación automática.

Uso:
    python3 musica_banco.py generar --nicho riqueza          # genera 2 pistas nuevas para el nicho
    python3 musica_banco.py siguiente --nicho riqueza        # devuelve la siguiente pista a usar (rota)
    python3 musica_banco.py listar --nicho riqueza           # lista pistas disponibles
    python3 musica_banco.py estado                           # resumen de todos los nichos

La lógica de rotación garantiza que no se use la misma pista dos videos seguidos en el mismo nicho.
El render.py busca automáticamente en el banco si no hay música local.
"""

import sys, json, time, pathlib, random, urllib.request, urllib.error, subprocess

HOME      = pathlib.Path.home()
KEY_FILE  = HOME / ".ai33_key"
BASE_API  = "https://api.ai33.pro"
BANCO_DIR = pathlib.Path(__file__).parent / "_musica_banco"
PROMPTS_F = BANCO_DIR / "prompts.json"
ESTADO_F  = BANCO_DIR / "_estado.json"

POLL_SECS   = 10
MAX_WAIT    = 300
NICHOS      = ["riqueza", "futbol", "series", "noticias", "seduccion"]


# ── Helpers ────────────────────────────────────────────────────────────────

def read_key():
    try:
        return KEY_FILE.read_text(encoding="utf-8").strip()
    except Exception:
        print(f"ERROR: Sin API key en {KEY_FILE}")
        sys.exit(1)

def load_estado():
    if ESTADO_F.exists():
        return json.loads(ESTADO_F.read_text(encoding="utf-8"))
    return {}

def save_estado(e):
    ESTADO_F.write_text(json.dumps(e, ensure_ascii=False, indent=2), encoding="utf-8")

def load_prompts():
    if PROMPTS_F.exists():
        return json.loads(PROMPTS_F.read_text(encoding="utf-8"))
    return {}

def post_json(url, api_key, payload):
    body = json.dumps(payload).encode("utf-8")
    req  = urllib.request.Request(url, data=body, headers={
        "xi-api-key":   api_key,
        "Content-Type": "application/json",
    }, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.read().decode('utf-8', errors='ignore')[:300]}")
        return None
    except Exception as e:
        print(f"Error POST: {e}")
        return None

def get_json(url, api_key):
    try:
        req = urllib.request.Request(url, headers={"xi-api-key": api_key})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"Error GET: {e}")
        return None

def download(url, dest):
    r = subprocess.run(["curl", "-sL", "-o", str(dest), url], timeout=120, capture_output=True)
    return r.returncode == 0 and pathlib.Path(dest).stat().st_size > 0


# ── Comando: generar ───────────────────────────────────────────────────────

def cmd_generar(nicho, canal=None):
    if nicho not in NICHOS:
        print(f"ERROR: nicho '{nicho}' no válido. Usar: {', '.join(NICHOS)}")
        sys.exit(1)

    prompts = load_prompts().get(nicho, [])
    if not prompts:
        print(f"ERROR: Sin prompts para nicho '{nicho}' en {PROMPTS_F}")
        sys.exit(1)

    carpeta = BANCO_DIR / nicho
    carpeta.mkdir(parents=True, exist_ok=True)

    # Contar pistas existentes para numerar la nueva
    existentes = sorted(carpeta.glob("musica_*.mp3"))
    siguiente_num = len(existentes) + 1

    # Evitar los últimos 5 prompts usados POR CANAL (anti-fingerprint YT)
    # canal puede ser None si se llama sin canal → usa clave de nicho (fallback)
    estado = load_estado()
    clave = f"{canal}_{nicho}" if canal else nicho
    ultimos = estado.get(f"{clave}_ultimos_prompts", [])
    candidatos = [p for p in prompts if p not in ultimos[-5:]] or prompts
    prompt = random.choice(candidatos)

    api_key = read_key()
    print(f"\n{'='*60}")
    print(f"  GENERANDO MÚSICA — nicho: {nicho}")
    print(f"  Prompt: {prompt[:70]}...")
    print(f"{'='*60}\n")

    resp = post_json(f"{BASE_API}/v1s/task/music-generation", api_key, {
        "create_mode":            "simple",
        "gpt_description_prompt": prompt,
        "make_instrumental":      True,
    })

    if not resp or not resp.get("success"):
        print(f"ERROR al crear tarea: {resp}")
        sys.exit(1)

    task_id = resp.get("task_id", "").strip()
    print(f"task_id={task_id} — generando...")

    audio_urls = []
    start = time.time()
    while time.time() - start < MAX_WAIT:
        time.sleep(POLL_SECS)
        data  = get_json(f"{BASE_API}/v1/task/{task_id}", api_key)
        if not data:
            continue
        inner  = data.get("data") or data
        status = (inner.get("status") or "").strip()
        print(f"  status={status} ({int(time.time()-start)}s)")
        if status == "done":
            meta       = inner.get("metadata") or {}
            audio_urls = meta.get("all_audio_urls") or []
            if not audio_urls and meta.get("audio_url"):
                audio_urls = [meta["audio_url"]]
            break
        elif status in ("error", "failed"):
            print(f"ERROR: {inner.get('error_message', 'desconocido')}")
            sys.exit(1)

    if not audio_urls:
        print("ERROR: No se obtuvieron URLs de audio.")
        sys.exit(1)

    descargadas = []
    for i, url in enumerate(audio_urls, siguiente_num):
        dest = carpeta / f"musica_{i:02d}.mp3"
        print(f"  [{i}] descargando → {dest.name}")
        if download(url, dest):
            size = dest.stat().st_size // 1024
            print(f"       ✓ {dest} ({size} KB)")
            descargadas.append(str(dest))

    # Actualizar historial de últimos 10 prompts usados por canal
    ultimos = estado.get(f"{clave}_ultimos_prompts", [])
    ultimos.append(prompt)
    estado[f"{clave}_ultimos_prompts"] = ultimos[-10:]
    save_estado(estado)

    print(f"\n✅ {len(descargadas)} pista(s) generadas en: {carpeta}")
    print("   Escúchalas y luego corre: python3 musica_banco.py siguiente --nicho", nicho)
    return descargadas


# ── Comando: siguiente ─────────────────────────────────────────────────────

def cmd_siguiente(nicho):
    """Devuelve la ruta de la siguiente pista a usar (rotación anti-repetición)."""
    carpeta = BANCO_DIR / nicho
    pistas  = sorted(carpeta.glob("musica_*.mp3"))

    if not pistas:
        print(f"⚠️  Sin pistas para nicho '{nicho}'. Genera primero:")
        print(f"   python3 musica_banco.py generar --nicho {nicho}")
        return None

    estado      = load_estado()
    ultima_key  = f"{nicho}_ultima_pista"
    ultima      = estado.get(ultima_key, "")

    # Elegir diferente a la última
    candidatas  = [p for p in pistas if p.name != ultima] or pistas
    elegida     = random.choice(candidatas)

    estado[ultima_key] = elegida.name
    save_estado(estado)

    print(f"🎵 Pista elegida para {nicho}: {elegida}")
    return str(elegida)


# ── Comando: listar ────────────────────────────────────────────────────────

def cmd_listar(nicho):
    carpeta = BANCO_DIR / nicho
    pistas  = sorted(carpeta.glob("musica_*.mp3"))
    estado  = load_estado()
    ultima  = estado.get(f"{nicho}_ultima_pista", "")

    print(f"\n🎵 Banco de música — {nicho} ({len(pistas)} pistas):")
    for p in pistas:
        marker = " ← última usada" if p.name == ultima else ""
        size   = p.stat().st_size // 1024
        print(f"   {p.name}  ({size} KB){marker}")
    if not pistas:
        print("   (vacío — genera con: python3 musica_banco.py generar --nicho", nicho, ")")


# ── Comando: estado ────────────────────────────────────────────────────────

def cmd_estado():
    print(f"\n{'='*55}")
    print(f"  BANCO DE MÚSICA — ESTADO GLOBAL")
    print(f"{'='*55}")
    estado = load_estado()
    for nicho in NICHOS:
        carpeta = BANCO_DIR / nicho
        pistas  = list(carpeta.glob("musica_*.mp3")) if carpeta.exists() else []
        ultima  = estado.get(f"{nicho}_ultima_pista", "—")
        print(f"  {nicho:<12} {len(pistas):>2} pistas  | última usada: {ultima}")
    print()


# ── Función pública para render.py ─────────────────────────────────────────

def _reclamos(nicho):
    """{pista: canal}: qué canal ya usó cada pista (se lee de los videos: 05-montaje/musica.txt + canal_yt del metadata)."""
    out = {}
    for mt in sorted(f for f in pathlib.Path(__file__).parent.glob("*/*/05-montaje/musica.txt") if __import__('nombres').nicho(f.parent.parent) == nicho):
        try:
            meta = json.loads((mt.parent.parent / "metadata.json").read_text(encoding="utf-8"))
            canal = meta.get("canal_yt")
            pista = pathlib.Path(mt.read_text().strip()).name
            if canal:
                out.setdefault(pista, canal)
        except Exception:
            pass
    return out


def get_musica_para_render(nicho: str, canal: str = None) -> pathlib.Path | None:
    """
    Llamada desde render.py para obtener la pista a usar.
    REGLA (usuario, 2026-12-24): una pista nunca suena en DOS canales distintos; dentro del mismo canal puede repetirse
    (se evitan las últimas 5). Si no queda ninguna pista libre para el canal, devuelve None y avisa: generar pistas nuevas.
    """
    carpeta = BANCO_DIR / nicho
    pistas  = sorted(carpeta.glob("musica_*.mp3"))
    if not pistas:
        return None

    estado = load_estado()
    clave  = f"{canal}_{nicho}" if canal else nicho
    ultimas_key = f"{clave}_ultimas_pistas"
    ultimas = estado.get(ultimas_key, [])

    reclamos = _reclamos(nicho)
    if canal:
        propias = [p for p in pistas if reclamos.get(p.name, canal) == canal]   # libres o ya de este canal
        if not propias:
            print(f"⛔ MÚSICA: todas las pistas de {nicho} ya suenan en otros canales. Genera nuevas: python3 musica_banco.py generar --nicho {nicho}")
            return None
        pistas = propias
    candidatas = [p for p in pistas if p.name not in ultimas[-5:]] or pistas
    elegida = random.choice(candidatas)

    ultimas.append(elegida.name)
    estado[ultimas_key] = ultimas[-10:]
    save_estado(estado)
    return elegida


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)

    cmd = args[0]

    if cmd == "estado":
        cmd_estado()

    elif cmd == "generar":
        nicho = None
        for i, a in enumerate(args):
            if a == "--nicho" and i + 1 < len(args):
                nicho = args[i + 1]
        if not nicho:
            print("ERROR: Especifica --nicho <nombre>")
            sys.exit(1)
        cmd_generar(nicho)

    elif cmd == "siguiente":
        nicho = None
        for i, a in enumerate(args):
            if a == "--nicho" and i + 1 < len(args):
                nicho = args[i + 1]
        if not nicho:
            print("ERROR: Especifica --nicho <nombre>")
            sys.exit(1)
        cmd_siguiente(nicho)

    elif cmd == "listar":
        nicho = None
        for i, a in enumerate(args):
            if a == "--nicho" and i + 1 < len(args):
                nicho = args[i + 1]
        if not nicho:
            for n in NICHOS:
                cmd_listar(n)
        else:
            cmd_listar(nicho)

    else:
        print(f"ERROR: Comando '{cmd}' no reconocido.")
        print("Usar: generar | siguiente | listar | estado")
        sys.exit(1)


if __name__ == "__main__":
    main()

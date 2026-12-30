#!/usr/bin/env python3
"""
Genera efectos de sonido con ai33.pro (ElevenLabs SFX).

Uso:
  python3 generar_sfx.py "Thunder rolling with heavy rain" --out sfx/trueno.mp3
  python3 generar_sfx.py "Dramatic sting" --dur 3 --out sfx/sting.mp3
  python3 generar_sfx.py "Crowd cheering" --loop --out sfx/crowd.mp3
"""
import argparse, json, os, pathlib, sys, time
import urllib.request, urllib.error

API_BASE = "https://api.ai33.pro"
POLL_INTERVAL = 3

def get_api_key():
    key = os.environ.get("AI33_API_KEY") or os.environ.get("XI_API_KEY")
    if not key:
        cfg = pathlib.Path.home() / ".ai33_key"
        if cfg.exists():
            key = cfg.read_text().strip()
    if not key:
        sys.exit("❌ Falta API key. Setea AI33_API_KEY o crea ~/.ai33_key")
    return key

def api_post(path: str, payload: dict, key: str) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        data=data,
        headers={"Content-Type": "application/json", "xi-api-key": key},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def api_get(path: str, key: str) -> dict:
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        headers={"xi-api-key": key},
        method="GET"
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

def descargar(url: str, dest: pathlib.Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "generar_sfx/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        dest.write_bytes(r.read())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("text", help="Prompt del efecto de sonido")
    parser.add_argument("--out", required=True, help="Ruta de salida .mp3")
    parser.add_argument("--dur", type=float, default=None, help="Duración en segundos (null=auto)")
    parser.add_argument("--loop", action="store_true", help="Loop seamless")
    parser.add_argument("--influence", type=float, default=0.3, help="prompt_influence 0-1")
    parser.add_argument("--model", default="eleven_text_to_sound_v3",
                        choices=["eleven_text_to_sound_v2", "eleven_text_to_sound_v3"])
    args = parser.parse_args()

    key = get_api_key()
    out = pathlib.Path(args.out)

    payload = {
        "text": args.text,
        "duration_seconds": args.dur,
        "prompt_influence": args.influence,
        "loop": args.loop,
        "model_id": args.model,
    }

    print(f"🎵 Generando SFX: \"{args.text}\"")
    if args.dur:
        print(f"   Duración: {args.dur}s | Créditos estimados: {int(args.dur * 60)}")
    else:
        print(f"   Duración: auto | Créditos estimados: 300")

    resp = api_post("/v1/task/sound-effect", payload, key)
    if not resp.get("success"):
        sys.exit(f"❌ Error al crear tarea: {resp}")

    task_id = resp["task_id"]
    credits_left = resp.get("ec_remain_credits", "?")
    print(f"   Task ID: {task_id} | Créditos restantes: {credits_left}")

    # Polling
    print("   Esperando resultado", end="", flush=True)
    while True:
        time.sleep(POLL_INTERVAL)
        status = api_get(f"/v1/task/{task_id}", key)
        st = status.get("status")
        print(".", end="", flush=True)
        if st == "done":
            print(" ✅")
            break
        elif st == "error":
            print()
            sys.exit(f"❌ Error en tarea: {status.get('error_message')}")

    meta = status.get("metadata") or {}
    output_url = status.get("output_uri") or meta.get("output_uri") or meta.get("audio_url")
    if not output_url:
        sys.exit(f"❌ Respuesta sin audio: {status}")
    real_dur = status["metadata"].get("duration_seconds", "?")
    cost = status.get("credit_cost", "?")
    print(f"   Duración real: {real_dur}s | Créditos usados: {cost}")

    descargar(output_url, out)
    print(f"✅ Guardado: {out}")

if __name__ == "__main__":
    main()

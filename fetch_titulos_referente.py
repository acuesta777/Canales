#!/usr/bin/env python3
"""
fetch_titulos_referente.py — Obtiene títulos y vistas de un canal referente de YouTube.
Uso: python3 fetch_titulos_referente.py "<url_canal>"

Devuelve los últimos 30 videos ordenados por vistas (descendente),
listos para analizar patrones de títulos virales.
"""

import sys, json, subprocess, pathlib, re

YTDLP = "/opt/homebrew/bin/yt-dlp"

def get_channel_videos(url: str) -> list[dict]:
    # Asegurar que apunta a /videos para obtener la lista completa
    if not url.rstrip("/").endswith("/videos"):
        url = url.rstrip("/") + "/videos"
    cmd = [
        YTDLP,
        "--flat-playlist",
        "--playlist-end", "50",
        "--print", "%(title)j\t%(view_count)s\t%(id)s\t%(upload_date)s",
        "--cookies-from-browser", "brave",
        url,
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    videos = []
    for line in r.stdout.strip().splitlines():
        line = line.strip()
        if not line or "\t" not in line:
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        try:
            title = json.loads(parts[0])
            views_raw = parts[1].strip()
            views = int(views_raw) if views_raw.isdigit() else 0
            vid_id = parts[2].strip() if len(parts) > 2 else ""
            upload_date = parts[3].strip() if len(parts) > 3 else ""
            if title:
                videos.append({"title": title, "views": views,
                                "id": vid_id, "upload_date": upload_date})
        except Exception:
            continue
    return videos


def format_views(n) -> str:
    if n is None:
        return "?"
    n = int(n)
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}K"
    return str(n)


def analyze_patterns(videos: list[dict]) -> dict:
    """Detecta patrones en los títulos de los videos más virales."""
    top = sorted(videos, key=lambda v: v.get("views") or 0, reverse=True)[:15]
    titles = [v["title"].upper() for v in top]

    # Palabras de acción más frecuentes
    action_words = ["CONFIRMA", "REVELA", "ENCUENTRAN", "ADMITE", "FINALMENTE",
                    "ACABA DE", "HACE MINUTOS", "CONFIESA", "ROMPE", "SILENCIO",
                    "TERRIBLE", "VERDAD", "NADIE", "TODOS", "SHOCK", "SORPRESA",
                    "IMPACTANTE", "INESPERADO", "SECRETO", "ESCÁNDALO", "CRISIS"]

    found = {}
    for w in action_words:
        count = sum(1 for t in titles if w in t)
        if count > 0:
            found[w] = count

    # Detectar estructura más común
    structures = []
    for v in top[:10]:
        t = v["title"]
        if re.search(r'^[A-ZÁÉÍÓÚ][a-záéíóú]', t):
            structures.append("Nombre propio al inicio")
        if re.search(r'\b(CONFIRMA|REVELA|ADMITE|CONFIESA)\b', t.upper()):
            structures.append("Verbo de revelación")
        if re.search(r'lo que (todos|nadie)', t.lower()):
            structures.append("Frase 'lo que todos/nadie'")
        if re.search(r'\d+', t):
            structures.append("Número en el título")

    return {"keywords": found, "structures": list(set(structures))}


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 fetch_titulos_referente.py <url_canal> [--full]")
        sys.exit(1)

    url = sys.argv[1]
    full_mode = "--full" in sys.argv
    print(f"\n🔍 Obteniendo videos de: {url}\n")

    videos = get_channel_videos(url)
    if not videos:
        print("❌ No se pudieron obtener videos. Verifica la URL o las cookies de Brave.")
        sys.exit(1)

    # Ordenar por vistas
    videos_sorted = sorted(videos, key=lambda v: v.get("views") or 0, reverse=True)

    print(f"📊 TOP {min(20, len(videos_sorted))} VIDEOS POR VISTAS:\n")
    print(f"{'#':<4} {'VISTAS':<8} {'TÍTULO'}")
    print("─" * 80)
    for i, v in enumerate(videos_sorted[:20], 1):
        views = format_views(v.get("views"))
        title = v["title"][:68]
        print(f"{i:<4} {views:<8} {title}")

    print(f"\n📅 ÚLTIMOS 10 SUBIDOS:\n")
    recent = sorted([v for v in videos if v.get("upload_date")],
                    key=lambda v: v["upload_date"], reverse=True)[:10]
    for i, v in enumerate(recent, 1):
        views = format_views(v.get("views"))
        date = v.get("upload_date", "")
        date_fmt = f"{date[6:8]}/{date[4:6]}/{date[:4]}" if len(date) == 8 else date
        title = v["title"][:60]
        print(f"{i:<4} {date_fmt}  {views:<8} {title}")

    patterns = analyze_patterns(videos_sorted)
    print(f"\n🔑 PALABRAS CLAVE QUE APARECEN EN LOS MÁS VIRALES:")
    for word, count in sorted(patterns["keywords"].items(), key=lambda x: -x[1]):
        bar = "█" * count
        print(f"  {word:<20} {bar} ({count})")

    print(f"\n📐 ESTRUCTURAS DETECTADAS:")
    for s in patterns["structures"]:
        print(f"  · {s}")

    print(f"\n✅ Total videos analizados: {len(videos)}")

    if full_mode:
        # Modo --full: lista completa para pegar al prompt de análisis profundo
        print(f"\n{'='*80}")
        print("DATOS COMPLETOS PARA ANÁLISIS (copiar y pegar al prompt):")
        print(f"{'='*80}\n")
        print(f"Canal: {url}")
        print(f"Total videos: {len(videos)}\n")
        print(f"{'TÍTULO':<65} {'VISTAS':<10} {'FECHA'}")
        print("─" * 85)
        for v in sorted(videos, key=lambda x: x.get("upload_date",""), reverse=True):
            d = v.get("upload_date","")
            date_fmt = f"{d[6:8]}/{d[4:6]}/{d[:4]}" if len(d)==8 else "?"
            print(f"{v['title'][:64]:<65} {format_views(v['views']):<10} {date_fmt}")
        print(f"\n→ Pegar estos datos al PROMPT ANÁLISIS DE CANAL REFERENTE del PASO 0.\n")
    else:
        print(f"\n→ Con estos datos, Claude generará 10+ títulos originales para tu personaje.\n")


if __name__ == "__main__":
    main()

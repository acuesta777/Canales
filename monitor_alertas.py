#!/usr/bin/env python3
"""
monitor_alertas.py — Sistema de alertas para Detrás del Ídolo
Monitorea: Alerta Mundial (nuevos videos) + Google News (famosos)
Notificaciones de Mac al instante. Log en RAW/alertas/
Correr: python3 monitor_alertas.py
"""

import feedparser
import time
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

# ── CONFIG ──────────────────────────────────────────────────────────────────
INTERVALO_MINUTOS = 15
CEREBRO_RAW = Path.home() / "Downloads/MY SEGUNDO CEREBRO/RAW/alertas"
ESTADO_FILE = Path.home() / "Downloads/Canales/.monitor_estado.json"

# Canales de YouTube a monitorear (channel_id: nombre)
CANALES_YT = {
    "UC4sFPQAB95vOZyxfMBPno5Q": "Alerta Mundial",
}

# Búsquedas de Google News — famosos en español
# Detecta: muertes, arrestos, enfermedades, escándalos de cualquier famoso
BUSQUEDAS_NEWS = [
    "fallece cantante",
    "fallece actor",
    "muere cantante",
    "muere actor",
    "muere famoso",
    "detienen cantante",
    "arrestan actor",
    "capturan famoso",
    "hospitalizado cantante",
    "hospitalizado actor",
    "escándalo famoso",
    "famoso detenido Venezuela",
    "famoso detenido México",
    "famoso detenido Colombia",
    "cantante enfermedad grave",
    "actor escándalo",
    "famoso muerto",
    "cantante arrestado",
]

# ── UTILIDADES ───────────────────────────────────────────────────────────────

def cargar_estado():
    if ESTADO_FILE.exists():
        return json.loads(ESTADO_FILE.read_text())
    return {"yt_vistos": [], "news_vistos": []}

def guardar_estado(estado):
    ESTADO_FILE.write_text(json.dumps(estado, indent=2, ensure_ascii=False))

def notificar(titulo, cuerpo, urgente=False):
    """Notificación nativa de macOS."""
    sonido = "Funk" if urgente else "default"
    script = f'display notification "{cuerpo}" with title "{titulo}" sound name "{sonido}"'
    subprocess.run(["osascript", "-e", script], capture_output=True)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 🔔 {titulo} — {cuerpo}")

def loguear(tipo, titulo, link, fuente):
    """Guarda la alerta en RAW/alertas/ para que Claude la procese."""
    CEREBRO_RAW.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now().strftime("%Y-%m-%d")
    archivo = CEREBRO_RAW / f"{fecha}-alertas.md"
    hora = datetime.now().strftime("%H:%M")
    linea = f"- [{hora}] **{tipo}** | {fuente} | [{titulo}]({link})\n"
    with open(archivo, "a", encoding="utf-8") as f:
        f.write(linea)

# ── MONITORES ────────────────────────────────────────────────────────────────

def chequear_youtube(estado):
    nuevos = []
    for channel_id, nombre in CANALES_YT.items():
        url = f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:5]:  # solo los 5 más recientes
                vid_id = entry.get("yt_videoid", entry.id)
                if vid_id not in estado["yt_vistos"]:
                    estado["yt_vistos"].append(vid_id)
                    titulo = entry.title
                    link = entry.link
                    nuevos.append((nombre, titulo, link))
                    loguear("YT-COMPETENCIA", titulo, link, nombre)
        except Exception as e:
            print(f"[ERROR] YouTube {nombre}: {e}")
    # Mantener solo los últimos 500 para no crecer infinito
    estado["yt_vistos"] = estado["yt_vistos"][-500:]
    return nuevos

def chequear_google_news(estado):
    nuevos = []
    for busqueda in BUSQUEDAS_NEWS:
        query = busqueda.replace(" ", "+")
        url = f"https://news.google.com/rss/search?q={query}&hl=es-419&gl=MX&ceid=MX:es-419"
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:3]:  # solo los 3 más recientes por búsqueda
                noticia_id = entry.get("id", entry.title)
                if noticia_id not in estado["news_vistos"]:
                    estado["news_vistos"].append(noticia_id)
                    titulo = entry.title
                    link = entry.link
                    nuevos.append((busqueda, titulo, link))
                    loguear("NOTICIA", titulo, link, busqueda)
        except Exception as e:
            print(f"[ERROR] News '{busqueda}': {e}")
        time.sleep(0.5)  # respetar rate limit de Google
    estado["news_vistos"] = estado["news_vistos"][-2000:]
    return nuevos

# ── LOOP PRINCIPAL ───────────────────────────────────────────────────────────

def main():
    print(f"""
╔══════════════════════════════════════════════╗
║  Monitor Alertas — Detrás del Ídolo         ║
║  Intervalo: cada {INTERVALO_MINUTOS} minutos               ║
║  Log: ~/Downloads/MY SEGUNDO CEREBRO/RAW/alertas/
╚══════════════════════════════════════════════╝
    """)

    # Verificar dependencias
    try:
        import feedparser
    except ImportError:
        print("Instalando feedparser...")
        subprocess.run(["pip3", "install", "feedparser"], check=True)
        import feedparser

    estado = cargar_estado()

    # Primera corrida: marcar existentes como vistos (no notificar lo viejo)
    print("Indexando videos y noticias existentes (primera corrida)...")
    chequear_youtube(estado)
    chequear_google_news(estado)
    guardar_estado(estado)
    print(f"Listo. Monitoreando cada {INTERVALO_MINUTOS} min. Ctrl+C para parar.\n")

    while True:
        time.sleep(INTERVALO_MINUTOS * 60)
        estado = cargar_estado()

        # YouTube
        nuevos_yt = chequear_youtube(estado)
        for nombre_canal, titulo, link in nuevos_yt:
            notificar(
                f"🚨 {nombre_canal} subió video",
                titulo[:80],
                urgente=True
            )

        # Google News
        nuevos_news = chequear_google_news(estado)
        # Agrupar noticias para no spamear — máx 3 notificaciones por ronda
        if nuevos_news:
            for _, titulo, link in nuevos_news[:3]:
                notificar("📰 Famoso en noticias", titulo[:80])
            if len(nuevos_news) > 3:
                notificar("📰 Noticias", f"+{len(nuevos_news)-3} noticias más en RAW/alertas/")

        guardar_estado(estado)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
evaluar_rendimiento.py — Loop de retroalimentación del pipeline

Cruza historial.py + YouTube Analytics API para detectar qué combinaciones
(arco + hook + variante + título_formula) generan mejor retención y vistas.

Uso:
  python3 evaluar_rendimiento.py                        # todos los canales configurados
  python3 evaluar_rendimiento.py --canal CaxandoFamosos # solo ese canal_yt
  python3 evaluar_rendimiento.py --dias 14              # ventana de madurez personalizada
  python3 evaluar_rendimiento.py --reporte              # solo muestra ranking sin consultar API
"""

import json, pathlib, sys, argparse, pickle, math
from datetime import datetime, timedelta, timezone
from collections import defaultdict

# ── Rutas ──────────────────────────────────────────────────────────────────
HISTORIAL_PATH = pathlib.Path.home() / ".claude" / "historial_pipeline" / "_historial.json"
ICLOUD_PATH    = pathlib.Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/historial_pipeline/_historial.json"
TOKENS_DIR     = pathlib.Path("/Users/anyelocuesta/Downloads/Canales/_jsonytapi/tokens")
REPORTE_PATH   = pathlib.Path.home() / ".claude" / "historial_pipeline" / "_rendimiento.json"

# ── YouTube Analytics ──────────────────────────────────────────────────────
def get_yt_clients(canal_yt):
    """Carga credenciales OAuth del canal y devuelve (yt_data, yt_analytics)."""
    try:
        from googleapiclient.discovery import build
    except ImportError:
        print("❌ Instala: pip install google-api-python-client")
        return None, None

    pickle_path = TOKENS_DIR / f"{canal_yt}.pickle"
    if not pickle_path.exists():
        # Buscar variantes de nombre
        matches = list(TOKENS_DIR.glob(f"*{canal_yt}*.pickle"))
        if matches:
            pickle_path = matches[0]
        else:
            print(f"⚠️  No hay token para '{canal_yt}' en {TOKENS_DIR}")
            print(f"   Tokens disponibles: {[p.stem for p in TOKENS_DIR.glob('*.pickle')]}")
            return None, None

    with open(pickle_path, "rb") as f:
        creds = pickle.load(f)

    yt     = build("youtube", "v3", credentials=creds)
    yt_ana = build("youtubeAnalytics", "v2", credentials=creds)
    return yt, yt_ana

def get_channel_id(yt):
    """Obtiene el channel_id del canal autenticado."""
    resp = yt.channels().list(part="id,snippet", mine=True).execute()
    items = resp.get("items", [])
    if items:
        return items[0]["id"], items[0]["snippet"]["title"]
    return None, None

def get_video_metrics(yt_ana, channel_id, youtube_id, fecha_subida):
    """Consulta retención, vistas y duración promedio para un video."""
    end   = datetime.now().strftime("%Y-%m-%d")
    start = fecha_subida[:10] if fecha_subida else (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
    try:
        ana = yt_ana.reports().query(
            ids=f"channel=={channel_id}",
            startDate=start, endDate=end,
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage",
            filters=f"video=={youtube_id}",
        ).execute()
        rows = ana.get("rows", [])
        if rows:
            r = rows[0]
            return {
                "views":        int(r[0]),
                "mins_watched": int(r[1]),
                "avg_dur_secs": int(r[2]),
                "avg_view_pct": round(r[3], 1),
            }
    except Exception as e:
        print(f"    ⚠️  API error para {youtube_id}: {e}")
    return None

# ── Historial ──────────────────────────────────────────────────────────────
def cargar_historial():
    if HISTORIAL_PATH.exists():
        return json.loads(HISTORIAL_PATH.read_text())
    if ICLOUD_PATH.exists():
        return json.loads(ICLOUD_PATH.read_text())
    return []

def guardar_historial(data):
    HISTORIAL_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORIAL_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    if ICLOUD_PATH.parent.exists():
        ICLOUD_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2))

def dias_desde(fecha_str):
    try:
        fecha = datetime.fromisoformat(fecha_str)
        if fecha.tzinfo is None:
            fecha = fecha.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - fecha).days
    except Exception:
        return 999

def buscar_youtube_id(personaje, canal_nicho):
    """Busca el youtube_id en upload_info.json si no está en el historial."""
    base = pathlib.Path(f"/Users/anyelocuesta/Downloads/Canales/{canal_nicho}/{personaje}")
    for carpeta in [base] + sorted(base.parent.glob(f"{personaje}_v*")):
        info = carpeta / "upload_info.json"
        if info.exists():
            try:
                data = json.loads(info.read_text())
                return data.get("youtube_id") or data.get("id")
            except Exception:
                pass
    return None

# ── Score ──────────────────────────────────────────────────────────────────
def calcular_score(metricas):
    """Score compuesto: 50% retención + 30% vistas (log) + 20% duración relativa."""
    if not metricas:
        return None
    ret    = metricas.get("avg_view_pct", 0)       # 0-100%
    views  = metricas.get("views", 0)
    dur    = metricas.get("avg_dur_secs", 0)
    # Vistas: log10 escala, normalizado a 100 en 100k vistas
    views_score = min(100, math.log10(max(views, 1)) * 20)
    # Duración: 8 min (480s) = 100 puntos
    dur_score = min(100, dur / 4.8)
    return round(ret * 0.50 + views_score * 0.30 + dur_score * 0.20, 2)

# ── Reporte ────────────────────────────────────────────────────────────────
def generar_ranking(videos):
    grupos = defaultdict(list)
    for v in videos:
        if v.get("score") is None:
            continue
        clave = (
            str(v.get("arco_narrativo", "?")),
            str(v.get("hook_tipo", "?")),
            str(v.get("variante", "?")),
            str(v.get("titulo_formula", "?")),
        )
        grupos[clave].append((v["score"], v.get("personaje","?"), v.get("metricas",{})))

    ranking = []
    for clave, datos in grupos.items():
        scores = [d[0] for d in datos]
        ranking.append({
            "arco":           clave[0],
            "hook":           clave[1],
            "variante":       clave[2],
            "titulo_formula": clave[3],
            "videos":         len(scores),
            "score_promedio": round(sum(scores) / len(scores), 2),
            "mejor_score":    max(scores),
            "ejemplos":       [d[1] for d in datos[:2]],
        })
    ranking.sort(key=lambda x: x["score_promedio"], reverse=True)
    return ranking

def imprimir_reporte(ranking, resumen_canal=None):
    print(f"\n{'═'*65}")
    print(f"  REPORTE DE RENDIMIENTO — PIPELINE")
    print(f"{'═'*65}")

    if resumen_canal:
        print(f"\n  📺 {resumen_canal['nombre']}")
        print(f"     Vistas 30d: {resumen_canal['vistas']:,} | "
              f"Retención prom: {resumen_canal['retencion']}% | "
              f"Subs neto: {resumen_canal['subs_neto']:+,}")

    if not ranking:
        print("\n  Sin datos suficientes (mínimo 1 video evaluado con youtube_id).")
        print("  Registra youtube_id con: historial.py actualizar --youtube-id <ID>")
        print(f"{'═'*65}\n")
        return

    print(f"\n  {'#':<4} {'Arco':<6} {'Hook':<8} {'Var':<6} {'Tít':<5} {'N':<4} {'Score':<8} Ejemplos")
    print(f"  {'─'*63}")
    for i, r in enumerate(ranking[:8], 1):
        emoji = "🥇" if i==1 else "🥈" if i==2 else "🥉" if i==3 else f"  {i}."
        ej = ", ".join(r["ejemplos"][:2])
        print(f"  {emoji:<4} {r['arco']:<6} {r['hook']:<8} {r['variante']:<6} "
              f"{r['titulo_formula']:<5} {r['videos']:<4} {r['score_promedio']:<8} {ej}")

    mejor = ranking[0]
    print(f"\n  💡 PRÓXIMO VIDEO — combinación recomendada:")
    print(f"     Arco {mejor['arco']} + Hook {mejor['hook']} + Variante {mejor['variante']} + Título {mejor['titulo_formula']}")
    print(f"     Score: {mejor['score_promedio']} | {mejor['videos']} video(s) evaluados")
    print(f"{'═'*65}\n")

# ── Main ───────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--canal",   help="Filtrar por canal_yt (ej: CaxandoFamosos)")
    parser.add_argument("--dias",    type=int, default=7)
    parser.add_argument("--reporte", action="store_true", help="Solo mostrar ranking")
    args = parser.parse_args()

    historial = cargar_historial()
    if not historial:
        print("❌ Historial vacío.")
        sys.exit(1)

    # Filtrar videos maduros
    videos_maduros = [
        v for v in historial
        if dias_desde(v.get("fecha", "")) >= args.dias
        and (not args.canal or v.get("canal_yt") == args.canal or v.get("canal") == args.canal)
    ]

    if not videos_maduros:
        print(f"⚠️  No hay videos con {args.dias}+ días publicados.")
        sys.exit(0)

    print(f"\n📊 Evaluando {len(videos_maduros)} video(s) con {args.dias}+ días...")

    resumen_canal = None

    if not args.reporte:
        # Agrupar por canal_yt para abrir una sola conexión por canal
        por_canal = defaultdict(list)
        for v in videos_maduros:
            cyt = v.get("canal_yt") or v.get("canal", "")
            por_canal[cyt].append(v)

        for canal_yt, videos in por_canal.items():
            if not canal_yt:
                continue
            print(f"\n  🔌 Conectando a: {canal_yt}")
            yt, yt_ana = get_yt_clients(canal_yt)
            if not yt:
                continue

            channel_id, ch_name = get_channel_id(yt)
            if not channel_id:
                continue
            print(f"     Canal: {ch_name} ({channel_id})")

            # Resumen 30 días (solo para el primer canal o el filtrado)
            if not resumen_canal:
                try:
                    end30   = datetime.now().strftime("%Y-%m-%d")
                    start30 = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
                    ana30   = yt_ana.reports().query(
                        ids=f"channel=={channel_id}",
                        startDate=start30, endDate=end30,
                        metrics="views,estimatedMinutesWatched,averageViewPercentage,subscribersGained,subscribersLost",
                    ).execute()
                    if ana30.get("rows"):
                        r = ana30["rows"][0]
                        resumen_canal = {
                            "nombre":    ch_name,
                            "vistas":    int(r[0]),
                            "retencion": round(r[2], 1),
                            "subs_neto": int(r[3]) - int(r[4]),
                        }
                except Exception:
                    pass

            actualizados = 0
            for v in videos:
                if v.get("score") and not args.reporte:
                    continue  # ya evaluado

                yt_id = v.get("youtube_id") or buscar_youtube_id(
                    v.get("personaje",""), v.get("canal","")
                )
                if not yt_id:
                    print(f"    ⚠️  Sin youtube_id: {v.get('personaje')} — registra con historial.py actualizar")
                    continue

                metricas = get_video_metrics(yt_ana, channel_id, yt_id, v.get("fecha",""))
                if metricas:
                    v["score"]      = calcular_score(metricas)
                    v["metricas"]   = metricas
                    v["evaluado_en"] = datetime.now(timezone.utc).isoformat()
                    actualizados   += 1
                    ret = metricas["avg_view_pct"]
                    views = metricas["views"]
                    dur = metricas["avg_dur_secs"]
                    print(f"    ✅ {v.get('personaje'):30} "
                          f"views={views:>7,} ret={ret:>5.1f}% "
                          f"dur={dur//60}:{dur%60:02d} score={v['score']}")

            if actualizados:
                guardar_historial(historial)
                print(f"\n  💾 {actualizados} video(s) actualizados en historial.")

    # Ranking y reporte
    ranking = generar_ranking(videos_maduros)
    imprimir_reporte(ranking, resumen_canal)

    # Guardar JSON
    REPORTE_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORTE_PATH.write_text(json.dumps({
        "generado": datetime.now(timezone.utc).isoformat(),
        "canal":    args.canal,
        "ranking":  ranking,
        "resumen":  resumen_canal,
    }, ensure_ascii=False, indent=2))
    print(f"  📁 Reporte guardado: {REPORTE_PATH}\n")

if __name__ == "__main__":
    main()

"""medir_referentes.py — Baja los subtítulos originales de canales de referencia y mide su estructura.
Es el análisis que se hizo a mano con Hijos del Poder y José Hernández (16 videos), hecho función:
largo, dónde cae la promesa y el puente, cierre, preguntas, pedidos de suscripción, ritmo de frases y cuánto texto se repite entre videos.
Usado por la pestaña «Validar arco» (validar_arco_web.py)."""
import json, pathlib, re, statistics, subprocess, time

import reglas_gancho as rg

YTDLP = "/opt/homebrew/bin/yt-dlp"
PAUSA = 6          # segundos entre descargas: YouTube corta con 429 si se pide más rápido
PALABRAS_MIN = 140  # palabras por minuto de voz, medido en los 16 referentes


def lista_videos(url, cuantos, log=print):
    """IDs y títulos de los últimos `cuantos` videos de un canal (o del video si la URL es de un video)."""
    u = url.strip()
    if "watch?v=" in u or "youtu.be/" in u:
        m = re.search(r"(?:v=|youtu\.be/)([\w-]{11})", u)
        return [(m.group(1), "")] if m else []
    if "/videos" not in u and "/playlist" not in u:
        u = u.rstrip("/") + "/videos"
    r = subprocess.run([YTDLP, "--flat-playlist", "--playlist-end", str(cuantos), "--print", "%(id)s|%(title)s", u],
                       capture_output=True, text=True, timeout=240)
    out = [tuple(x.split("|", 1)) for x in r.stdout.splitlines() if re.match(r"[\w-]{11}\|", x)]
    if not out:
        log(f"⚠ No pude listar {url}: {(r.stderr or '')[-160:]}")
    return out


def limpiar_srt(srt):
    """Subtítulos automáticos (rodantes) → texto corrido sin repeticiones ni marcas [música]."""
    lineas, previa = [], None
    for ln in srt.splitlines():
        s = ln.strip()
        if not s or s.isdigit() or "-->" in s:
            continue
        s = re.sub(r"\[[^\]]*\]|<[^>]+>", "", s).strip()
        if s and s != previa:
            lineas.append(s)
            previa = s
    return re.sub(r"\s+", " ", " ".join(lineas)).strip()


def bajar_texto(vid, carpeta, log=print):
    """Texto de un video; usa lo ya bajado si existe. None si no tiene subtítulo original en español."""
    carpeta.mkdir(parents=True, exist_ok=True)
    txt = carpeta / f"{vid}.txt"
    if txt.exists() and txt.stat().st_size > 2000:
        return txt.read_text(encoding="utf-8")
    srt = carpeta / f"{vid}.es-orig.srt"
    if not srt.exists():
        time.sleep(PAUSA)
        subprocess.run([YTDLP, "--skip-download", "--write-auto-subs", "--sub-langs", "es-orig", "--sub-format", "srt/vtt",
                        "--convert-subs", "srt", "-o", str(carpeta / f"{vid}.%(ext)s"), f"https://www.youtube.com/watch?v={vid}"],
                       capture_output=True, text=True, timeout=240)
    if not srt.exists():
        log(f"⚠ {vid}: sin subtítulo original en español (o YouTube lo bloqueó): se omite")
        return None
    t = limpiar_srt(srt.read_text(encoding="utf-8", errors="ignore"))
    txt.write_text(t, encoding="utf-8")
    return t


def _shingles(texto, n=6):
    p = re.findall(r"[a-záéíóúñü0-9]+", texto.lower())
    return {" ".join(p[i:i + n]) for i in range(len(p) - n + 1)}


def medir(texto):
    t = texto.strip()
    n = len(t)
    frases = [f for f in re.split(r"(?<=[.!?…])\s+", t) if f.strip()]
    largos = [len(f.split()) for f in frases] or [0]
    p = re.search(rg.PROMETE, t, re.I)
    b = re.search(rg.PUENTE, t, re.I)
    return {
        "caracteres": n, "palabras": len(t.split()), "minutos": round(len(t.split()) / PALABRAS_MIN),
        "promesa_pct": round(100 * p.start() / n, 1) if p else None,
        "puente_pct": round(100 * b.start() / n, 1) if b else None,
        "cierre": bool(re.search(rg.CIERRE, t[-900:], re.I)),
        "preguntas": t.count("¿"), "preguntas_2500": t[:2500].count("¿"),
        "suscripcion": len(re.findall(r"suscr", t, re.I)),
        "frase_media": round(statistics.mean(largos), 1),
        "frases_cortas_pct": round(100 * sum(1 for x in largos if x <= 8) / len(largos)),
    }


def repeticion_entre_videos(textos):
    """% medio de frases de 6 palabras de cada video que aparecen también en otro video."""
    if len(textos) < 2:
        return None
    sh = [_shingles(t) for t in textos]
    pct = []
    for i, s in enumerate(sh):
        otros = set().union(*(x for j, x in enumerate(sh) if j != i))
        pct.append(100 * len(s & otros) / max(len(s), 1))
    return round(statistics.mean(pct), 2)


def _med(lista):
    v = [x for x in lista if x is not None]
    return round(statistics.median(v), 1) if v else None


def resumen(medidas, textos):
    n = len(medidas)
    col = lambda k: [m[k] for m in medidas]
    rng = lambda k: [min(x for x in col(k) if x is not None), max(x for x in col(k) if x is not None)] if any(x is not None for x in col(k)) else None
    return {
        "videos": n,
        "caracteres": _med(col("caracteres")), "caracteres_rango": rng("caracteres"), "minutos": _med(col("minutos")),
        "promesa_pct": _med(col("promesa_pct")), "promesa_rango": rng("promesa_pct"),
        "puente_pct": _med(col("puente_pct")), "con_puente": sum(1 for m in medidas if m["puente_pct"] is not None),
        "con_cierre": sum(1 for m in medidas if m["cierre"]),
        "preguntas": _med(col("preguntas")), "preguntas_rango": rng("preguntas"), "preguntas_2500": _med(col("preguntas_2500")),
        "suscripcion": _med(col("suscripcion")), "con_suscripcion": sum(1 for m in medidas if m["suscripcion"] > 0),
        "frase_media": _med(col("frase_media")), "frases_cortas_pct": _med(col("frases_cortas_pct")),
        "repeticion_pct": repeticion_entre_videos(textos),
    }


def propuesta(r):
    """Qué cambiar según lo medido. Solo propone lo que los datos sostienen; el resto queda como nota."""
    n = r["videos"]
    cambios, notas = {}, []
    if n < 3:
        return {"cambios": {}, "notas": [f"Solo hay {n} video(s) medido(s): con menos de 3 no propongo cambios."]}
    cambios["minutos"] = min(60, max(10, round(r["caracteres"] / 1000)))
    afirm = (r["preguntas_2500"] or 0) <= 1 and (r["promesa_pct"] is not None and r["promesa_pct"] <= 8) and r["con_puente"] >= 0.6 * n
    if afirm:
        cambios["tipo_gancho"] = "promesas_afirmativas"
    else:
        notas.append("El gancho no calza con «promesas afirmativas + puente» (hay preguntas al inicio, la promesa cae tarde o falta el puente). "
                     "No cambio la forma de gancho: se define a mano mirando estos videos.")
    if r["con_cierre"] >= 0.6 * n:
        notas.append(f"El cierre le habla a quien escucha y lo invita a hacer algo hoy en {r['con_cierre']} de {n} videos.")
    if r["con_suscripcion"] <= 0.25 * n:
        notas.append(f"Casi nadie pide suscripción ({r['con_suscripcion']} de {n} la mencionan).")
    if r["repeticion_pct"] is not None:
        notas.append(f"Texto repetido entre sus videos: {r['repeticion_pct']} % (tope nuestro: 2 %).")
    return {"cambios": cambios, "notas": notas}


def analizar(fuentes, cuantos, carpeta, log=print):
    """fuentes = URLs de canal o de video. Devuelve {videos:[…], resumen, propuesta}."""
    carpeta = pathlib.Path(carpeta)
    vistos, filas, textos = set(), [], []
    for u in fuentes:
        log(f"→ Listando {u}")
        for vid, titulo in lista_videos(u, cuantos, log):
            if vid in vistos:
                continue
            vistos.add(vid)
            log(f"   · {vid} {titulo[:60]}")
            t = bajar_texto(vid, carpeta, log)
            if not t or len(t) < 4000:
                if t:
                    log(f"⚠ {vid}: demasiado corto ({len(t)} caracteres), se omite")
                continue
            m = medir(t)
            m.update(id=vid, titulo=titulo)
            filas.append(m)
            textos.append(t)
    if not filas:
        raise RuntimeError("No pude medir ningún video (sin subtítulos o YouTube bloqueó la descarga). Prueba más tarde o con otros canales.")
    r = resumen(filas, textos)
    return {"videos": filas, "resumen": r, "propuesta": propuesta(r), "fecha": time.strftime("%Y-%m-%d %H:%M")}

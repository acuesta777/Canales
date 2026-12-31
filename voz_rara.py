#!/usr/bin/env python3
"""voz_rara.py — Encuentra los párrafos donde la voz cambia de tono (de pronto suena más aguda) y permite regrabar SOLO ese párrafo.

Pedido del usuario (2026-12-31). Solo avisa: no detiene nada ni gasta créditos por su cuenta; regrabar y usar el nuevo son dos clics suyos.
El párrafo nuevo se ajusta a la MISMA duración del viejo: así subtítulos, línea de tiempo e imágenes siguen cuadrando y nada se rehace.

  python3 voz_rara.py revisar <carpeta>        (unos segundos; queda en _regrabar/revision.json)
  python3 voz_rara.py grabar <carpeta> <id>    (GASTA créditos de ai33; lo llama el botón de la app)
"""
import array, difflib, json, os, pathlib, re, shutil, statistics as st, subprocess, sys, time

import verificar_voz as vv

AGUDA = 1.45              # tantas veces el tono normal = suena a otra voz (y nunca menos de 165 Hz)
MARGEN = 3.0              # segundos de contexto al escuchar el antes y el nuevo
RAPIDO, LENTO = 1.15, 0.88      # cuánto se puede acelerar o frenar el párrafo nuevo para que quepa sin que se note
FMT = "aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono"


def carpeta_regrabar(c):
    return pathlib.Path(c) / "_regrabar"


def _huella(c):
    m, s = c / f"{c.name}.mp3", c / f"{c.name}.srt"
    return [m.stat().st_size, int(m.stat().st_mtime), int(s.stat().st_mtime)]


def leer(c):
    """La revisión guardada si es de este mismo audio; None si hay que revisar."""
    c = pathlib.Path(c)
    try:
        d = json.loads((carpeta_regrabar(c) / "revision.json").read_text(encoding="utf-8"))
        return d if d["huella"] == _huella(c) else None
    except (OSError, ValueError, KeyError):
        return None


def _guardar(c, d):
    f = carpeta_regrabar(c) / "revision.json"
    f.parent.mkdir(exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)


def curva(mp3):
    """[(segundo, tono en Hz)] cada 0,1 s, solo donde hay voz."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", str(vv.SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = array.array("h")
    x.frombytes(raw[:len(raw) // 2 * 2])
    paso = vv.SR // 10
    return [(i / vv.SR, f) for i in range(0, len(x), paso) if (f := vv._f0(x, i))]


def agudos(mp3):
    """(tono normal, [(desde, hasta)]) de los pedazos de 2,5 s o más que suenan a otra voz. No necesita guion ni subtítulos."""
    g = curva(mp3)
    if not g:
        return 0, []
    normal = st.median(f for _, f in g)
    limite, out = max(165, AGUDA * normal), []
    for k in range(0, max(1, len(g) - 24), 5):
        v = g[k:k + 25]
        if len(v) == 25 and v[-1][0] - v[0][0] < 6 and st.median(f for _, f in v) > limite:
            if out and v[0][0] - out[-1][1] < 2:
                out[-1][1] = v[-1][0]
                out[-1][2] += 1
            else:
                out.append([v[0][0], v[-1][0], 1])
    return normal, [(a, b) for a, b, veces in out if veces > 1]      # una sola ventana suelta suele ser una pregunta dicha con ánimo


def _silencios(mp3, desde, hasta, minimo=0.12):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", f"{max(0, desde):.3f}", "-t", f"{hasta - max(0, desde):.3f}", "-i", str(mp3), "-af",
                        f"silencedetect=noise=-35dB:d={minimo}", "-f", "null", "-"], capture_output=True, text=True).stderr
    a = [float(v) + max(0, desde) for v in re.findall(r"silence_start: (-?[\d.]+)", r)]
    b = [float(v) + max(0, desde) for v in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(a, b + [hasta] * (len(a) - len(b))))


def _palabras_audio(c):
    """[(inicio, palabra)] de lo que suena: Whisper si es de este audio; si no, los subtítulos."""
    f, mp3 = c / "05-montaje" / "whisper_palabras.json", c / f"{c.name}.mp3"
    if f.exists() and f.stat().st_mtime >= mp3.stat().st_mtime:
        crudas = [(float(a), w) for a, _, w in json.loads(f.read_text(encoding="utf-8"))["palabras"]]
    else:
        crudas = []
        for bloque in re.split(r"\n\s*\n", (c / f"{c.name}.srt").read_text(encoding="utf-8")):
            m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+) --> (\d+):(\d+):(\d+)[,.](\d+)\s*\n(.*)", bloque, re.S)
            if not m:
                continue
            h = [int(v) for v in m.groups()[:8]]
            a, b = h[0] * 3600 + h[1] * 60 + h[2] + h[3] / 1000, h[4] * 3600 + h[5] * 60 + h[6] + h[7] / 1000
            ws = m[9].split()
            total, t = sum(len(w) + 1 for w in ws) or 1, a
            for w in ws:
                crudas.append((t, w))
                t += (b - a) * (len(w) + 1) / total
    return [(t, p) for t, w in crudas for p in vv.palabras(w)]


def parrafos(c):
    """[{"texto", "inicio"}] de cada párrafo del guion ubicado en el audio (el que no se encuentra va unido al anterior)."""
    guion = (c / f"{c.name}.txt").read_text(encoding="utf-8")
    ps = [p.strip() for p in re.split(r"\n\s*\n", guion) if vv.palabras(p)]
    a, dueno = [], []
    for i, p in enumerate(ps):
        w = vv.palabras(p)
        a += w
        dueno += [(i, k) for k in range(len(w))]
    oidas = _palabras_audio(c)
    primero = {}
    for bl in difflib.SequenceMatcher(None, a, [w for _, w in oidas], autojunk=False).get_matching_blocks():
        for k in range(bl.size):
            i, n = dueno[bl.a + k]
            if i not in primero:
                primero[i] = (n, oidas[bl.b + k][0])
    out = []
    for i, p in enumerate(ps):
        if i in primero and primero[i][0] <= 4:      # si se perdieron las primeras palabras, se retrocede lo que duran
            n, t = primero[i]
            out.append({"texto": p, "inicio": max(0.0, t - 0.33 * n)})
        elif out:      # no se ubicó (p. ej. empieza con una cifra): va unido al anterior, que es donde suena; así un recorte nunca se lleva texto sin regrabarlo
            out[-1]["texto"] += "\n\n" + p
    return out


def _corte(mp3, t, tope):
    """El centro de la pausa real más cercana al comienzo estimado del párrafo; None si no hay pausa cerca."""
    if t < 0.4:
        return 0.0
    pausas = [p for p in _silencios(mp3, t - 1.6, min(t + 1.6, tope)) if p[1] - p[0] >= 0.15]
    if not pausas:
        return None
    a, b = min(pausas, key=lambda p: abs(p[1] - t) - 0.8 * min(p[1] - p[0], 0.8))      # la pausa entre párrafos es larga: pesa a favor
    return (a + b) / 2


def revisar(c, forzar=False):
    c = pathlib.Path(c).resolve()
    if not forzar and (d := leer(c)):
        return d
    mp3 = c / f"{c.name}.mp3"
    for f in carpeta_regrabar(c).glob("*_*.*"):      # párrafos regrabados para otro audio: se apartan, no se borran
        (carpeta_regrabar(c) / "anteriores").mkdir(exist_ok=True)
        shutil.move(str(f), str(carpeta_regrabar(c) / "anteriores" / f"{time.strftime('%m%d%H%M%S')}_{f.name}"))
    huella, tonos = _huella(c), curva(mp3)
    normal = st.median(f for _, f in tonos) if tonos else 0
    limite, dura = max(165, AGUDA * normal), vv_duracion(mp3)
    f = c / "opinion_tramo.json"
    op = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
    ps = parrafos(c)
    for p, sig in zip(ps, ps[1:] + [{"inicio": dura}]):
        p["fin"] = sig["inicio"]
    malos = []
    for i, p in enumerate(ps):
        if op and p["inicio"] < op["fin"] - 0.5 and p["fin"] > op["inicio"] + 0.5:      # ahí hablas tú: otra voz es lo correcto
            continue
        g = [f for t, f in tonos if p["inicio"] <= t < p["fin"]]
        # todo el párrafo agudo, o un tramo seguido de 3 s dentro de uno largo
        if len(g) < 10:
            continue
        racha = any(st.median(g[k:k + 25]) > limite for k in range(0, max(1, len(g) - 24), 5)) if len(g) >= 25 else False
        if st.median(g) > limite or racha:
            malos.append(i)
    tramos, k = [], 0
    while k < len(malos):      # párrafos seguidos = un solo tramo
        j = k
        while j + 1 < len(malos) and malos[j + 1] == malos[j] + 1:
            j += 1
        grupo = ps[malos[k]:malos[j] + 1]
        ini = _corte(mp3, grupo[0]["inicio"], dura)
        fin = dura if grupo[-1]["fin"] >= dura - 0.4 else _corte(mp3, grupo[-1]["fin"], dura)
        texto = "\n\n".join(re.sub(r"\[[^\]]*\]\s*", "", p["texto"]).strip() for p in grupo)      # sin etiquetas: pueden empujar el tono
        t = {"id": str(int(grupo[0]["inicio"] * 100)), "texto": texto, "letras": len(texto),
             "desde": round(ini if ini is not None else grupo[0]["inicio"], 3), "hasta": round(fin if fin is not None else grupo[-1]["fin"], 3)}
        if ini is None or fin is None or fin - ini < 1:
            t["sin_corte"] = True      # no hay pausa limpia donde cortar: se avisa, pero no se ofrece regrabar
        tramos.append(t)
        k = j + 1
    d = {"huella": huella, "normal": round(normal), "tramos": tramos}
    _guardar(c, d)
    return d


def vv_duracion(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)]))


def rutas(c, t):
    r = carpeta_regrabar(c)
    return {k: r / f"{t['id']}_{k}.{'wav' if k == 'ajustado' else 'mp3'}" for k in ("crudo", "ajustado", "antes", "nuevo")}


def ajustar(c, t):
    """crudo.mp3 → el mismo largo exacto del tramo viejo, mismo volumen, con la voz donde empezaba la otra. '' si salió; si no, el motivo."""
    mp3, r = c / f"{c.name}.mp3", rutas(c, t)
    largo = t["hasta"] - t["desde"]
    n = vv_duracion(r["crudo"])
    pausas = _silencios(r["crudo"], 0, n, 0.05)
    a = pausas[0][1] if pausas and pausas[0][0] < 0.05 else 0.0
    b = pausas[-1][0] if pausas and pausas[-1][1] > n - 0.08 else n
    viejas = _silencios(mp3, t["desde"], t["hasta"], 0.05)
    va = viejas[0][1] - t["desde"] if viejas and viejas[0][0] < t["desde"] + 0.05 else 0.0
    vb = viejas[-1][0] - t["desde"] if viejas and viejas[-1][1] > t["hasta"] - 0.08 else largo
    habla = max(0.2, b - a)
    ritmo = min(max(habla / max(0.2, vb - va), LENTO), RAPIDO)
    if habla / ritmo > largo - 0.06:
        ritmo = habla / (largo - 0.06)
    if ritmo > RAPIDO:
        return f"El párrafo nuevo salió {habla - (vb - va):.1f} s más largo y no cabe en su sitio sin acelerarlo demasiado."
    pone = max(0.03, min(va, largo - habla / ritmo - 0.03))
    import voz_opinion
    vol_v = voz_opinion.volumen(mp3)
    vol_n = voz_opinion.volumen(r["crudo"])
    gana = max(-12, min(12, vol_v - vol_n)) if vol_v is not None and vol_n is not None else 0
    m = round(largo * 44100)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(r["crudo"]), "-af",
                    f"{FMT},atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,atempo={ritmo:.4f},afade=t=in:d=0.015,volume={gana:.2f}dB,alimiter=limit=0.95:level=false,"
                    f"adelay={int(pone * 1000)},apad=whole_len={m},atrim=end_sample={m}", "-c:a", "pcm_s16le", str(r["ajustado"])], check=True)
    _pegar(mp3, t, r["ajustado"], r["nuevo"], trozo_viejo(c, t))
    return ""


def trozo_viejo(c, t):
    """Deja en _regrabar/<id>_antes.mp3 el tramo como está ahora, con contexto. Devuelve (desde, hasta) de lo recortado."""
    d0, d1 = max(0, t["desde"] - MARGEN), t["hasta"] + MARGEN
    f = rutas(c, t)["antes"]
    f.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{d0:.3f}", "-t", f"{d1 - d0:.3f}", "-i", str(c / f"{c.name}.mp3"), "-b:a", "128k", str(f)], check=True)
    return d0, d1


def _pegar(mp3, t, nuevo, salida, solo=None):
    """El audio completo con el tramo cambiado; con `solo`, únicamente ese pedazo (para escucharlo en su contexto)."""
    a, b = round(t["desde"] * 44100), round(t["hasta"] * 44100)
    recorte = f",atrim={solo[0]:.3f}:{solo[1]:.3f},asetpts=PTS-STARTPTS" if solo else ""
    partes = ([f"[x]atrim=end_sample={a},asetpts=PTS-STARTPTS[p0]"] if a else ["[x]anullsink"]) + [f"[1:a]{FMT}[p1]", f"[y]atrim=start_sample={b},asetpts=PTS-STARTPTS[p2]"]
    orden = ("[p0]" if a else "") + "[p1][p2]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp3), "-i", str(nuevo), "-filter_complex",
                    f"[0:a]{FMT},asplit[x][y];" + ";".join(partes) + f";{orden}concat=n={3 if a else 2}:v=0:a=1{recorte}[o]",
                    "-map", "[o]", "-b:a", "192k", str(salida)], check=True)


def buscar(c, ident):
    d = leer(c)
    t = next((t for t in (d or {}).get("tramos", []) if t["id"] == ident), None)
    return d, t


def grabar(c, ident):
    """Manda SOLO ese párrafo a la voz del canal, una vez. No toca el audio del video: deja el nuevo listo para escucharlo."""
    c = pathlib.Path(c).resolve()
    d, t = buscar(c, ident)
    if not t or t.get("sin_corte"):
        return "Ese tramo ya no está: vuelve a abrir el paso 9"
    import nombres, tts_single, voz_opinion
    r = rutas(c, t)
    guarda = carpeta_regrabar(c) / "anteriores"
    guarda.mkdir(exist_ok=True)
    if r["crudo"].exists():      # el intento anterior ya se pagó: no se borra
        shutil.move(str(r["crudo"]), str(guarda / f"{ident}_{time.strftime('%H%M%S')}.mp3"))
    for k in ("ajustado", "antes", "nuevo"):
        r[k].unlink(missing_ok=True)
    voz_opinion.revisar(t["texto"])
    voz = tts_single.voz_por_canal(c) or voz_opinion.voz_del_canal(nombres.nicho(c))
    voz_opinion.misma_velocidad(c / "_partes_voz")
    cfg = tts_single.PROVIDERS["AI33"]
    cfg.pop("_canal_voice_id", None)
    if voz:
        cfg["_canal_voice_id"] = voz
    t.pop("error", None)
    if not tts_single.run_tts("AI33", t["texto"], str(r["crudo"])):
        return "ai33 no entregó el audio. No se reintentó: revisa su historial antes de volver a pulsar."
    error = ajustar(c, t)
    tonos = [f for _, f in curva(r["crudo"])]
    t["sigue_aguda"] = bool(tonos) and st.median(tonos) > max(165, AGUDA * d["normal"])
    if error:
        t["error"] = error
    _guardar(c, d)
    return error


def usar(c, ident):
    """Pone el párrafo nuevo en el audio del video. El de antes queda en _backup. Devuelve '' o el motivo por el que no se pudo."""
    c = pathlib.Path(c).resolve()
    d, t = buscar(c, ident)
    r = rutas(c, t) if t else {}
    if not t or not r["ajustado"].exists():
        return "No hay párrafo nuevo listo para ese tramo"
    mp3 = c / f"{c.name}.mp3"
    antes, tmp = mp3.stat(), carpeta_regrabar(c) / "_completo.mp3"
    _pegar(mp3, t, r["ajustado"], tmp)
    if abs(vv_duracion(tmp) - vv_duracion(mp3)) > 0.12:
        tmp.unlink()
        return "El audio quedó con otra duración: no lo cambié"
    dest = c / "_backup" / f"voz_antes_de_regrabar_{time.strftime('%Y%m%d_%H%M%S')}"
    dest.mkdir(parents=True)
    shutil.copy2(mp3, dest / mp3.name)
    # misma fecha: el audio dura lo mismo, así que la línea de tiempo y lo ya armado siguen valiendo (cola_noche.linea_vieja mira la fecha)
    os.utime(tmp, ns=(antes.st_atime_ns, antes.st_mtime_ns))
    tmp.replace(mp3)
    d["tramos"] = [x for x in d["tramos"] if x["id"] != ident]
    d["cambiados"] = d.get("cambiados", []) + [{"desde": t["desde"], "hasta": t["hasta"], "respaldo": str(dest.relative_to(c))}]
    d["huella"] = _huella(c)
    _guardar(c, d)
    w = c / "05-montaje" / "whisper_palabras.json"      # los tiempos por palabra siguen valiendo: sin esto se volvería a escuchar todo el audio
    if w.exists():
        p = json.loads(w.read_text(encoding="utf-8"))
        if p.get("audio") == [antes.st_size, int(antes.st_mtime)]:
            p["audio"] = d["huella"][:2]
            marca = w.stat()
            w.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
            os.utime(w, ns=(marca.st_atime_ns, marca.st_mtime_ns))
    return ""


def aviso_partes(c):
    """Lo que se vio al recibir el audio: si una de las 2 partes suena distinta de la otra. [] si no, o si el audio ya es otro."""
    try:
        d = json.loads((pathlib.Path(c) / "_partes_voz" / "aviso_tono.json").read_text(encoding="utf-8"))
        return d["partes"]
    except (OSError, ValueError, KeyError):
        return []


def aviso(c):
    """Una línea para el resumen de la cola: '' si no hay nada raro o todavía no se revisó."""
    c = pathlib.Path(c)
    ts = [t for t in (leer(c) or {}).get("tramos", []) if not t.get("ignorado")]
    m = lambda s: f"{int(s // 60)}:{int(s % 60):02d}"
    L = aviso_partes(c) + (["La voz cambia de tono en " + ", ".join(m(t["desde"]) for t in ts)] if ts else [])
    return " · ".join(L) + ": escúchalo en el paso 9" if L else ""


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "revisar":
        d = revisar(sys.argv[2], "--forzar" in sys.argv)
        print("tono normal", d["normal"], "Hz")
        for t in d["tramos"]:
            print(f"{t['id']}  {t['desde']:.2f}-{t['hasta']:.2f}  {'(sin pausa para cortar) ' if t.get('sin_corte') else ''}{t['texto'][:110]!r}")
    elif len(sys.argv) == 4 and sys.argv[1] == "grabar":
        error = grabar(sys.argv[2], sys.argv[3])
        print("⛔ " + error if error else "✅ Párrafo nuevo listo")
        sys.exit(1 if error else 0)
    else:
        sys.exit(__doc__)

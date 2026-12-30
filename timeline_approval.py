#!/usr/bin/env python3
"""
timeline_approval.py — Servidor de aprobación de segmentos reutilizable.

Uso desde cualquier canal:

    from timeline_approval import run_approval, upload_to_baserow, BASEROW_DEFAULTS

    approved, fuente = run_approval(
        segments    = all_segments,
        video_name  = "Mi Video",
        carpeta     = carpeta,
        trigger_colors = {
            "DINERO": "#10b981",
            "POBREZA": "#f59e0b",
            # ... los triggers del canal
        },
        port = 5099,   # opcional, default 5099
    )
    if not approved:
        sys.exit(0)

    if fuente == "flow":
        pass  # Upload a Baserow lo hace harvester_timeline.py
    elif fuente == "ai33pro":
        generate_ai33pro(approved, carpeta)
    elif fuente == "muapi":
        generate_muapi(approved, carpeta)
"""

import json, os, sys, time, pathlib, subprocess

# ── Baserow defaults (sobrescribibles por canal) ──────────────────────────────
BASEROW_DEFAULTS = {
    "token":    "4QrZH5MkTLHKtGqTG97Gz2yQTAIhknMq",
    "table_id": "1100194",
    "api_base": "https://api.baserow.io/api",
}

# ── Colores por defecto (el canal puede pasar los suyos) ─────────────────────
DEFAULT_TRIGGER_COLORS = {
    "DINERO":       "#10b981",
    "POBREZA":      "#f59e0b",
    "CIUDAD":       "#3b82f6",
    "PRENSA":       "#8b5cf6",
    "HOSPITAL":     "#ef4444",
    "CINE":         "#ec4899",
    "RADIO":        "#06b6d4",
    "CONCIERTO":    "#a855f7",
    "ACCIDENTE":    "#dc2626",
    "MONEY":        "#10b981",
    "PROPERTY":     "#f97316",
    "PLACE":        "#3b82f6",
    "POSSESSIONS":  "#a855f7",
    "TRAICION":     "#ef4444",
    "SECRETO":      "#8b5cf6",
    "PODER":        "#f59e0b",
    "CRIMEN":       "#dc2626",
    "CAIDA":        "#64748b",
}


def _fmt_time(secs):
    m = int(secs // 60)
    return f"{m}:{secs - 60 * m:04.1f}"


def _resolve_color(trigger_type, trigger_colors):
    t = trigger_type.upper()
    if t in trigger_colors:
        return trigger_colors[t]
    # coincidencia parcial (ej "CIUDAD / LUGAR MEXICO" → "CIUDAD")
    for key, color in trigger_colors.items():
        if key in t:
            return color
    return "#6366f1"


def _celda_tipo(tipo, color_tipo, trigger, color_trigger, texto_tipo="#fff"):
    """Columna Trigger: primero el TIPO de segmento (color propio) y al lado el trigger que lo disparó."""
    t = f'<span class="badge" style="background:{color_tipo};color:{texto_tipo};border:1px solid rgba(255,255,255,.35)">{tipo}</span>'
    g = (f' <span class="badge" style="background:{color_trigger};margin-left:4px;opacity:.95">{trigger}</span>' if trigger else "")
    return f'<td style="white-space:nowrap">{t}{g}</td>'


def _color_plano(atlas_id):
    """Un color propio por estilo de plano (fijo para todos los videos): (texto, fondo)."""
    import re as _r
    m = _r.search(r"\d+", atlas_id or "")
    n = int(m.group()) + (100 if (atlas_id or "").upper().startswith("V") else 0) if m else 0   # V01 no choca con #01
    h = (n * 47) % 360 if m else 200       # 47 es primo con 360: ningún estilo repite tono
    return f"hsl({h},90%,78%)", f"hsl({h},55%,20%)"


def _motivo_plano(s):
    """Qué disparó este plano animado. No hay tabla de triggers como en Flow: salvo cifras, noticias y los temas
    que el guion marca (propiedad, lista…), los planos entran por cuota (mínimo 4 por minuto, repartidos)."""
    if s.get("motivo"):
        return f'elegido: {s["motivo"]}'[:40], "#16a34a"
    if s.get("atlas_id") == "V02":
        return "cifra o año dicho", "#ca8a04"
    if s.get("plano_tipo") == "periodico":
        return "noticia o prensa", "#be123c"
    if s.get("relleno") is False:
        return f'tema del guion: {(s.get("plano_tipo") or "").replace("_", " ")}', "#7c3aed"
    return "cuota 4 por minuto", "#475569"


RELLENO_TIPOS = {  # tipo -> (etiqueta, color)
    "yt": ("🎞 clip YT", "#dc2626"), "web": ("🎞 clip YT", "#dc2626"),
    "collage": ("🧩 YT en collage", "#ea580c"),
    "grande": ("🏞 foto grande", "#0d9488"), "chica": ("📸 foto con diseño", "#db2777"),
    "fotograma": ("🎞 fotograma animado", "#a16207"),
}


def _miniatura(carpeta, clip):
    """Fotograma pequeño del clip, en base64 (se guarda en 05-montaje/_miniaturas)."""
    import base64, subprocess as sp
    c = pathlib.Path(carpeta)
    src = next((x for x in (c / "clips" / clip, c / "clips" / "fotos" / clip) if x.exists()), None)
    if not src:
        return ""
    jpg = c / "05-montaje" / "_miniaturas" / (pathlib.Path(clip).stem + ".jpg")
    if not jpg.exists():
        jpg.parent.mkdir(parents=True, exist_ok=True)
        sp.run(["ffmpeg", "-y", "-v", "error", "-ss", "1", "-i", str(src), "-frames:v", "1", "-vf", "scale=110:-2", str(jpg)])
    return base64.b64encode(jpg.read_bytes()).decode() if jpg.exists() else ""


def _miniatura_imagen(carpeta, rel):
    import base64, io
    from PIL import Image
    if not rel:
        return ""
    f = pathlib.Path(carpeta) / rel
    if not f.exists():
        return ""
    im = Image.open(f).convert("RGB"); im.thumbnail((170, 100))
    b = io.BytesIO(); im.save(b, "JPEG", quality=70)
    return base64.b64encode(b.getvalue()).decode()


def _celda_web(carpeta, s):
    """Imagen elegida (gratis) con su afinidad CLIP. El botón de Brave (gasta 1 crédito) solo se habilita si no hay imagen
    o la mejor candidata gratis no alcanza el umbral de CLIP."""
    from agregar_imagenes import UMBRAL_WEB
    if "imagen" not in s:  # todavía no se ha buscado: se hace con "Aprobar y armar"
        return (f'<b>Se buscará:</b> {s.get("busqueda", "")}<br>'
                '<span style="color:#94a3b8;font-size:.75rem">la foto se baja al pulsar «Aprobar y armar»</span>')
    mini = _miniatura_imagen(carpeta, s.get("imagen", "")) if carpeta else ""
    af = s.get("afinidad_imagen")
    cumple = bool(mini) and af is not None and af >= UMBRAL_WEB
    img = (f'<br><img src="data:image/jpeg;base64,{mini}" style="border-radius:4px;margin-top:4px"><br>'
           f'<span style="color:#94a3b8;font-size:.7rem">fuente: {s.get("fuente_imagen", "")} · afinidad CLIP {af if af is not None else "?"}</span>') if mini else \
          '<br><span style="color:#f87171;font-size:.75rem">no se encontró imagen gratis</span>'
    if cumple:
        return img + '<br><span style="color:#34d399;font-size:.72rem">✓ encaja con lo narrado</span>'
    motivo = "no hay imagen gratis" if not mini else f"afinidad {af} < {UMBRAL_WEB}: no encaja bien"
    return (img + f'<br><span style="color:#fbbf24;font-size:.72rem">{motivo}</span><br>'
            f'<button class="btn" style="padding:3px 10px;font-size:.7rem;background:#0f766e;margin-top:4px" '
            f'onclick="event.stopPropagation();otraImagen({s["segment_id"]},this)">🔄 Buscar otra (Brave)</button>')


def _filas_relleno(carpeta):
    """Huecos de la propuesta de relleno como filas sólo informativas (no se aprueban ni se generan)."""
    f = pathlib.Path(carpeta) / "05-montaje" / "relleno_propuesta.json"
    if not f.exists():
        return []
    return [dict(segment_id=9000 + i, type="relleno", start_seconds=r["inicio"], end_seconds=r["fin"],
                 duration=round(r["fin"] - r["inicio"], 2), **{k: r[k] for k in ("tipo", "clip", "texto", "afinidad", "mejor_afinidad")})
            for i, r in enumerate(json.loads(f.read_text()))]


def _analisis_relleno(s):
    import sys as _sys
    _sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from web_relleno import entidades
    tipo, a = s["tipo"], s.get("afinidad")
    if tipo in ("grande", "chica"):
        return "El hueco no pide una imagen concreta: foto del personaje " + ("con zoom lento." if tipo == "grande" else "con diseño que rota.")
    ents = entidades(s.get("texto", ""), "")[:2]
    habla = f"El audio menciona {', '.join(ents)}. " if ents else "El audio no nombra nada concreto. "
    if a is not None and a >= 0.20:
        return f"{habla}Este clip encaja con lo que se dice (afinidad {a:.2f})."
    mejor = f" (mejor afinidad {s['mejor_afinidad']:.2f})" if s.get("mejor_afinidad") is not None else ""
    return f"{habla}Nada del video encaja claramente{mejor}: va un clip de YT normal del personaje."


def _panel_mezcla(carpeta):
    """Ventana de mezcla del relleno: % de cada tipo en los huecos. Se detecta según lo que haya en la carpeta
    y se puede cambiar; al mover uno, los demás se reajustan solos para que el total sea siempre 100 %."""
    import sys as _sys
    _sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    import mezcla_relleno as mr
    n_yt, n_g, n_c = mr.disponible(carpeta)
    hay = {"yt": n_yt >= 10, "collage": n_yt >= 10, "grande": n_g > 0, "chica": n_c > 0, "fotograma": n_yt >= 10}
    m = mr.ajustar(mr.cargar(carpeta), hay["yt"], hay["grande"], hay["chica"])
    suma = sum(m.values()) or 1
    ent = {t: int(100 * m[t] / suma) for t in mr.TIPOS}          # enteros que suman 100
    for t in sorted(mr.TIPOS, key=lambda t: -(100 * m[t] / suma - ent[t]))[:100 - sum(ent.values())]:
        ent[t] += 1
    cant = {"yt": f"{n_yt} clips", "collage": f"{n_yt} clips", "grande": f"{n_g} fotos", "chica": f"{n_c} fotos", "fotograma": f"{n_yt} clips"}
    campos = "".join(
        f'<label style="display:inline-block;margin-right:16px;font-size:.8rem">{mr.NOMBRES[t]} <span style="color:#94a3b8">({cant[t]}{"" if hay[t] else " · no hay"})</span><br>'
        f'<input type="number" min="0" max="100" step="5" id="mz_{t}" value="{ent[t]}" {"" if hay[t] else "disabled"} onchange="balancear(\'{t}\')" '
        f'style="width:70px;background:#0f172a;color:#e2e8f0;border:1px solid #475569;border-radius:6px;padding:4px"> %</label>'
        for t in mr.TIPOS)
    disp = "{" + ",".join(f'"{t}":{"true" if hay[t] else "false"}' for t in mr.TIPOS) + "}"
    js = """<script>
const MZ=["yt","collage","grande","chica","fotograma"], DISP=%s;
const gv=t=>+document.getElementById("mz_"+t).value||0;
function totalMz(){const s=MZ.reduce((a,t)=>a+gv(t),0);const e=document.getElementById("mz_tot");e.textContent="Total: "+s+" %%";e.style.color=s===100?"#34d399":"#f87171";}
function balancear(c){
  const v=Math.min(100,Math.max(0,gv(c)));document.getElementById("mz_"+c).value=v;
  const otros=MZ.filter(t=>t!==c&&DISP[t]);const resto=100-v;
  if(!otros.length){document.getElementById("mz_"+c).value=100;totalMz();return;}
  const suma=otros.reduce((a,t)=>a+gv(t),0), nuevo={}, ent={};let acum=0;
  otros.forEach(t=>{nuevo[t]=suma>0?gv(t)*resto/suma:resto/otros.length;ent[t]=Math.floor(nuevo[t]);acum+=ent[t];});
  let falta=resto-acum;
  [...otros].sort((a,b)=>(nuevo[b]-ent[b])-(nuevo[a]-ent[a])).forEach(t=>{if(falta>0){ent[t]++;falta--;}});
  otros.forEach(t=>document.getElementById("mz_"+t).value=ent[t]);totalMz();
}
async function aplicarMezcla(){const b={};for(const t of MZ)b[t]=gv(t);
  document.getElementById("mz_st").textContent="Regenerando…";
  const r=await fetch("/mezcla",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b)});
  if(r.ok)location.reload();else document.getElementById("mz_st").textContent="Error al regenerar";}
totalMz();
</script>""" % disp
    return (f'<div style="background:#111827;border:1px solid #475569;border-radius:10px;padding:12px 16px;margin-bottom:12px">'
            f'<div style="font-weight:700;margin-bottom:6px">Mezcla del relleno (los huecos que no cubren Flow ni planos)</div>{campos}'
            f'<b id="mz_tot" style="margin-right:12px"></b>'
            f'<button class="btn" style="padding:6px 16px;font-size:.8rem" onclick="aplicarMezcla()">Aplicar y regenerar</button>'
            f'<span id="mz_st" style="margin-left:10px;color:#94a3b8;font-size:.78rem">Al cambiar uno, los demás se reajustan para sumar 100 %. Lo que no existe queda en 0 %.</span>{js}</div>')


def _resumen_html(segments, carpeta):
    """Cuántos segmentos hay de cada tipo, cuánto tiempo y qué % del video (el timeline no debe tener huecos)."""
    import subprocess as sp
    mp3 = next((f for f in sorted(pathlib.Path(carpeta).glob("*.mp3")) if not f.name.startswith("_") and "_test" not in f.name and "_src" not in f.name), None) if carpeta else None
    dur = float(sp.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)])) if mp3 \
        else max(x["end_seconds"] for x in segments)
    def clave(x):
        t = x.get("type", "flow")
        if t == "relleno":
            return {"web": "yt"}.get(x["tipo"], x["tipo"])
        return {"plano_animado": "plano", "imagen_web": "web", "imagen_real_x": "manual"}.get(t, "flow")
    orden = [("flow", "🌊 Flow", "#2563eb"), ("plano", "✦ Planos animados", "#0e7490"), ("web", "🌐 Imagen web", "#34d399"),
             ("manual", "🖼 Imagen real X", "#f59e0b"), ("yt", "🎞 Clip YT", "#dc2626"), ("collage", "🧩 YT en collage", "#ea580c"),
             ("grande", "🏞 Foto grande", "#0d9488"), ("chica", "📸 Foto con diseño", "#db2777"), ("fotograma", "🎞 Fotograma animado", "#a16207")]
    corte = max((x["end_seconds"] for x in segments if x.get("type") != "relleno"), default=dur)  # hasta donde hay planos/Flow
    ac, ar = {}, {}
    for x in segments:
        k, d = clave(x), x["end_seconds"] - x["start_seconds"]
        ac[k] = ac.get(k, [0, 0]); ac[k][0] += 1; ac[k][1] += d
        dr = max(0, min(x["end_seconds"], corte) - x["start_seconds"])
        if dr:
            ar[k] = ar.get(k, [0, 0]); ar[k][0] += 1; ar[k][1] += dr
    cubierto = sum(v[1] for v in ac.values())
    filas = ""
    for k, nombre, color in orden:
        n, t = ac.get(k, [0, 0]); n2, t2 = ar.get(k, [0, 0])
        if not n:
            continue
        filas += (f'<tr><td><span class="badge" style="background:{color}">{nombre}</span></td><td>{n}</td><td>{t:.0f}s</td>'
                  f'<td><b>{100 * t / dur:.0f}%</b></td><td><div style="background:{color};height:8px;width:{100 * t / dur * 2:.0f}px;border-radius:4px"></div></td>'
                  f'<td style="color:#94a3b8">{n2}</td><td style="color:#94a3b8">{100 * t2 / corte:.0f}%</td></tr>')
    hueco = dur - cubierto
    aviso = (f'<span style="color:#f87171">⚠ {hueco:.0f} s sin cubrir</span>' if hueco > 1
             else '<span style="color:#34d399">✓ sin huecos: todo el video está cubierto</span>')
    return _panel_mezcla(carpeta) + (f'<div style="background:#111827;border:1px solid #334155;border-radius:10px;padding:12px 16px;margin-bottom:16px">'
            f'<div style="font-weight:700;margin-bottom:6px">Resumen del video ({dur / 60:.1f} min) · {aviso}</div>'
            f'<table style="width:auto;font-size:.8rem"><tr><th>Tipo</th><th>Cant.</th><th>Tiempo</th><th>% del video</th><th></th>'
            f'<th>Cant. hasta min {corte / 60:.0f}</th><th>% hasta min {corte / 60:.0f}</th></tr>{filas}</table></div>' + _filtro_tipos())


def _filtro_tipos():
    """Filtro por tipo de segmento: muestra solo las filas del tipo elegido (o todas). Va en el navegador, no toca el timeline."""
    return ('''<div style="margin:0 0 10px;display:flex;align-items:center;gap:8px;flex-wrap:wrap">
<b style="font-size:.85rem">Ver solo:</b><select id="f_tipo" onchange="filtrarTipo()" style="background:#0f172a;color:#e2e8f0;border:1px solid #475569;border-radius:6px;padding:5px 8px"><option value="">Todos</option></select>
<select id="f_plano" onchange="filtrarTipo()" style="display:none;background:#0f172a;color:#e2e8f0;border:1px solid #0e7490;border-radius:6px;padding:5px 8px"><option value="">Todos los planos</option></select>
<span id="f_cuenta" style="color:#94a3b8;font-size:.78rem"></span></div>
<script>
function _tipoFila(r){const b=r.querySelector('.badge[style*="border:1px solid"]');return b?b.textContent.trim():null;}
function filtrarTipo(){const v=document.getElementById("f_tipo").value;const sp=document.getElementById("f_plano");
  const esPlano=v==="✦ plano animado";sp.style.display=esPlano?"":"none";if(!esPlano)sp.value="";const pl=sp.value;let n=0;
  document.querySelectorAll("tr[data-id]").forEach(r=>{const ok=(!v||_tipoFila(r)===v)&&(!pl||r.dataset.plano===pl);r.style.display=ok?"":"none";if(ok)n++;});
  document.getElementById("f_cuenta").textContent=(v||pl)?(n+" segmentos"):"";}
window.addEventListener("load",()=>{const c={};document.querySelectorAll("tr[data-id]").forEach(r=>{const t=_tipoFila(r);if(t)c[t]=(c[t]||0)+1;});
  const s=document.getElementById("f_tipo");Object.keys(c).forEach(t=>{const o=document.createElement("option");o.value=t;o.textContent=t+" ("+c[t]+")";s.appendChild(o);});
  const pc={};document.querySelectorAll("tr[data-plano]").forEach(r=>{const k=r.dataset.plano;pc[k]=(pc[k]||0)+1;});
  const sp=document.getElementById("f_plano");Object.keys(pc).sort().forEach(k=>{const o=document.createElement("option");o.value=k;o.textContent=k+" ("+pc[k]+")";sp.appendChild(o);});});
</script>''')


def _boton_dashboard(carpeta):
    """Enlace al dashboard de ESTE personaje."""
    if not carpeta:
        return ""
    import url_dashboard
    try:
        enlace = url_dashboard.url(carpeta)
    except ValueError:
        return ""
    return f'<a class="btn" href="{enlace}" target="_blank" style="background:#0ea5e9;color:#fff;text-decoration:none">📊 Abrir dashboard</a>'


def _build_page(segments, video_name, trigger_colors, carpeta=None):
    _n_flow = sum(1 for _s in segments if _s.get("type", "flow") == "flow" and str(_s.get("ia_prompt", "")).strip())
    # sin imágenes de Flow no hay prompts que copiar: el botón queda apagado y lo dice
    _flow_attr = "" if _n_flow else 'disabled title="Este video no tiene imágenes de Flow: no hay prompts que copiar"'
    if carpeta:
        segments = sorted(list(segments) + _filas_relleno(carpeta), key=lambda x: x["start_seconds"])
    rows_html = ""
    display_num = 0
    for s in segments:
        seg_type = s.get("type", "flow")  # "flow" o "plano_animado"
        is_anim  = seg_type == "plano_animado"
        es_img   = seg_type in ("imagen_web", "imagen_real_x")
        es_rel   = seg_type == "relleno"

        # Segmentos flow sin prompt: skip
        if not is_anim and not es_img and not es_rel and len(s.get("ia_prompt", "").strip()) < 10:
            continue

        display_num += 1
        ttype = s.get("trigger_type", "")

        if es_rel:
            # ── Fila HUECO: relleno propuesto (clip YT / collage / foto) ──────
            etiqueta, color = RELLENO_TIPOS.get(s["tipo"], RELLENO_TIPOS["yt"])
            mini = _miniatura(carpeta, s["clip"]) if carpeta else ""
            img = f'<img src="data:image/jpeg;base64,{mini}" style="height:44px;border-radius:4px;vertical-align:middle;margin-right:8px">' if mini else ""
            rows_html += (
                f'<tr data-id="{s["segment_id"]}" data-start="{s["start_seconds"]}" '
                f'class="anim-row" style="cursor:pointer;background:#1a1a1f">'
                f'<td class="check-col"><span style="font-size:1rem">{etiqueta.split()[0]}</span></td>'
                f'<td style="color:{color};font-weight:700">{display_num}</td>'
                f'<td>{_fmt_time(s["start_seconds"])}</td>'
                f'<td>{_fmt_time(s["end_seconds"])}</td>'
                f'<td style="color:#fbbf24">{s["duration"]:.1f}s</td>'
                + _celda_tipo(etiqueta, color, "hueco", "#475569") +
                f'<td style="color:#cbd5e1;font-size:.8rem;max-width:220px">{s.get("texto","")[:80]}</td>'
                f'<td style="color:#e2e8f0;font-size:.78rem;max-width:380px;word-break:break-word">'
                f'{img}{_analisis_relleno(s)} <span style="color:#94a3b8">({s["clip"]})</span></td>'
                f'</tr>\n'
            )
            continue   # los huecos llevan su propio número: el orden de la tabla es el del dashboard
        if es_img:
            # ── Fila IMAGEN REAL: web (Brave) o manual (imagen real X) ───────
            web  = seg_type == "imagen_web"
            fondo, borde, etiqueta = ("#0f2e22", "#34d399", "🌐 imagen web") if web else ("#33230b", "#f59e0b", "🖼 imagen real X")
            termino = s.get("busqueda", "") if web else s.get("imagen", "")
            rows_html += (
                f'<tr data-id="{s["segment_id"]}" data-start="{s["start_seconds"]}" '
                f'class="anim-row" style="cursor:pointer;background:{fondo}">'
                f'<td class="check-col"><span style="font-size:1rem">{etiqueta.split()[0]}</span></td>'
                f'<td style="color:{borde};font-weight:700">{display_num}</td>'
                f'<td>{_fmt_time(s["start_seconds"])}</td>'
                f'<td>{_fmt_time(s["end_seconds"])}</td>'
                f'<td style="color:#fbbf24">{s["duration"]:.1f}s</td>'
                + _celda_tipo(etiqueta, borde, s.get("disparador") or ("nombre propio" if web else "afinidad con el audio"), "#475569", "#000") +
                f'<td style="color:#cbd5e1;font-size:.8rem;max-width:220px">{s.get("covers_text","")[:80]}</td>'
                f'<td style="color:#e2e8f0;font-size:.8rem;max-width:340px;word-break:break-word">'
                f'{"Búsqueda: " if web else "Foto manual: "}<b>{termino}</b>'
                + (_celda_web(carpeta, s) if web else "") + '</td>'
                f'</tr>\n'
            )
        elif is_anim:
            # ── Fila PLANO ANIMADO ──────────────────────────────────────────
            beats     = s.get("animation_beats", [])
            beats_str = " → ".join(b["label"] if isinstance(b, dict) else b for b in beats)
            min_dur   = s.get("min_duration", s["duration"])
            expand    = " ⚠ EXPANDIR" if s.get("needs_duration_expansion") else ""
            dur_label = f'{min_dur:.1f}s{expand}'
            # narración limpia sin prefijo [Estilo #XX]
            import re as _re
            narr_clean = _re.sub(r'^\[.*?\]\s*', '', s.get('covers_text',''))
            atlas_id   = s.get('atlas_id','')
            atlas_st   = s.get('atlas_style','')
            ia_p       = s.get('ia_prompt','')
            _fg, _bg = _color_plano(atlas_id)
            rows_html += (
                f'<tr data-id="{s["segment_id"]}" data-start="{s["start_seconds"]}" data-plano="{atlas_id} {atlas_st}" '
                f'class="anim-row" style="cursor:pointer;background:#0d1f2d">'
                f'<td class="check-col"><span style="font-size:1rem">🎬</span></td>'
                f'<td style="color:#67e8f9;font-weight:700">{display_num}</td>'
                f'<td>{_fmt_time(s["start_seconds"])}</td>'
                f'<td>{_fmt_time(s["end_seconds"])}</td>'
                f'<td style="color:#fbbf24">{dur_label}</td>'
                + _celda_tipo("✦ plano animado", "#0e7490", *_motivo_plano(s)) +
                f'<td style="color:#cbd5e1;font-size:.8rem;max-width:220px">'
                f'<div style="margin-bottom:3px;color:{_fg};font-size:.68rem;font-weight:700;background:{_bg};padding:1px 5px;border-radius:4px;display:inline-block">{atlas_id} {atlas_st}</div>'
                f'{narr_clean[:80]}</td>'
                f'<td style="color:#e2e8f0;font-size:.78rem;max-width:340px;word-break:break-word">'
                f'{ia_p[:180]}</td>'
                f'</tr>\n'
            )
        else:
            # ── Fila FLOW (comportamiento original) ─────────────────────────
            color = _resolve_color(ttype, trigger_colors)
            badge = ttype.lower().replace(" / ", " · ").replace("_", " ")
            rows_html += (
                f'<tr data-id="{s["segment_id"]}" data-start="{s["start_seconds"]}" style="cursor:pointer">'
                f'<td class="check-col"><input type="checkbox" checked></td>'
                f'<td>{display_num}</td>'
                f'<td>{_fmt_time(s["start_seconds"])}</td>'
                f'<td>{_fmt_time(s["end_seconds"])}</td>'
                f'<td>{s["duration"]:.1f}s</td>'
                + _celda_tipo("🌊 flow", "#2563eb", badge, color) +
                f'<td style="color:#cbd5e1;font-size:.8rem;max-width:200px">'
                f'{(s.get("scene_description") or s.get("scene_description_es") or "")[:65]}</td>'
                f'<td class="prompt-text" data-prompt="{s.get("ia_prompt","").strip().replace(chr(34), "&quot;")}" '
                f'style="color:#e2e8f0;font-size:.8rem;max-width:360px;word-break:break-word">'
                f'{(s.get("escena_es") or s.get("ia_prompt","").strip())[:120]}</td>'
                f'</tr>\n'
            )

    total = sum(1 for x in segments if x.get('type') != 'relleno')
    resumen_html = _resumen_html(segments, carpeta) if carpeta else ''
    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<title>Aprobar Timeline — {video_name}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0f172a;color:#e2e8f0;padding:24px 32px}}
h1{{font-size:1.2rem;font-weight:700;margin-bottom:4px;color:#f8fafc}}
.sub{{color:#94a3b8;font-size:.82rem;margin-bottom:20px}}
table{{width:100%;border-collapse:collapse;font-size:.85rem}}
th{{text-align:left;padding:8px 12px;background:#1e293b;color:#94a3b8;font-weight:600;border-bottom:1px solid #334155;white-space:nowrap}}
td{{padding:7px 12px;border-bottom:1px solid #1e293b;vertical-align:middle}}
tr:hover td{{background:#1e293b66}}
tr.disabled td{{opacity:.35;text-decoration:line-through}}
tr.anim-row td{{border-left:3px solid #22d3ee}}
.badge{{display:inline-block;padding:2px 9px;border-radius:999px;font-size:.72rem;font-weight:700;color:#fff;white-space:nowrap}}
.check-col{{width:40px;text-align:center}}
input[type=checkbox]{{width:17px;height:17px;accent-color:#6366f1;cursor:pointer}}
.footer{{margin-top:24px;display:flex;align-items:flex-end;gap:32px;flex-wrap:wrap}}
.fuente-group{{display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
.fuente-group label{{display:flex;align-items:center;gap:6px;font-size:.87rem;cursor:pointer;padding:8px 16px;border-radius:8px;border:2px solid #334155;transition:.15s}}
.fuente-group label:has(input:checked){{border-color:#6366f1;background:#1e293b}}
.fuente-group input[type=radio]{{accent-color:#6366f1;width:15px;height:15px}}
.btn{{padding:11px 28px;background:#6366f1;color:#fff;border:none;border-radius:8px;font-size:.95rem;font-weight:700;cursor:pointer;white-space:nowrap}}
.btn:hover{{background:#4f46e5}}
.btn:disabled{{background:#475569!important;opacity:.6;cursor:not-allowed}}
.status{{color:#94a3b8;font-size:.82rem;margin-top:6px}}
</style>
</head>
<body>
<h1>Timeline · {video_name}</h1>
<p class="sub"><span id="cnt">{total}</span> de {total} segmentos activos &nbsp;·&nbsp; Desmarca los que NO quieres generar</p>
{resumen_html}
{'<div style="margin-bottom:16px"><audio id="mainAudio" controls style="width:100%;border-radius:8px;accent-color:#6366f1" src="/audio"></audio></div>' if carpeta else ''}
<table>
<thead><tr>
  <th class="check-col">✓</th>
  <th>Seg</th><th>Inicio</th><th>Fin</th><th>Dur</th><th>Trigger</th><th>Narración</th><th>Imagen generada</th>
</tr></thead>
<tbody id="tbody">
{rows_html}
</tbody>
</table>
<div class="footer">
  <div>
    <p style="font-size:.78rem;color:#94a3b8;margin-bottom:8px;font-weight:600;text-transform:uppercase;letter-spacing:.05em">Fuente de imágenes</p>
    <div class="fuente-group">
      <label><input type="radio" name="fuente" value="flow" checked> 🌊 Flow</label>
      <label><input type="radio" name="fuente" value="ai33pro"> ⚡ ai33pro</label>
      <label><input type="radio" name="fuente" value="muapi"> 🎨 muapi</label>
    </div>
  </div>
  <div style="display:flex;flex-direction:column;gap:8px;align-items:flex-start">
    <div style="display:flex;gap:10px;flex-wrap:wrap">
      {_boton_dashboard(carpeta)}
      <button class="btn" id="btnCopyAll" style="background:#0f766e" onclick="copiarTodosPrompts()" {_flow_attr}>📋 Copiar TODOS los prompts{"" if _n_flow else " (sin Flow)"}</button>
      <button class="btn" id="btnAprobar" style="background:#6366f1" onclick="armar()">🚀 Aprobar y armar</button>
      <button class="btn" style="background:#111827;border:1px solid #fff" onclick="aCapcut(this)">🎬 Abrir en CapCut</button>
      <button class="btn" style="background:#1e293b;border:1px solid #94a3b8" onclick="aCola()">🌙 Dejar en cola</button>
    </div>
    <p class="status" id="status"></p>
    <p class="status" id="avance" style="white-space:pre-line"></p>
  </div>
</div>
<script>
const rows  = document.querySelectorAll('#tbody tr');
const total = {total};

function upd(){{
  const n = [...rows].filter(r=>{{const cb=r.querySelector('input[type=checkbox]');return cb&&cb.checked;}}).length;
  document.getElementById('cnt').textContent = n;
}}
rows.forEach(r=>{{
  const cb = r.querySelector('input[type=checkbox]');
  if(cb){{
    cb.addEventListener('change',()=>{{
      r.classList.toggle('disabled',!cb.checked);
      upd();
    }});
  }}
  r.addEventListener('click', e=>{{
    if(e.target.type==='checkbox') return;
    const t = parseFloat(r.dataset.start||0);
    const audio = document.getElementById('mainAudio');
    if(audio && !isNaN(t)){{ audio.currentTime=t; audio.play(); }}
  }});
}});

async function otraImagen(id,btn){{
  btn.disabled=true; btn.textContent='Buscando en Brave…';
  const r=await fetch('/otra',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{id}})}});
  const d=await r.json();
  if(d.ok) location.reload(); else {{btn.disabled=false; btn.textContent='Sin resultados en Brave'; }}
}}

async function copiarTodosPrompts(){{
  const ids = [...rows].filter(r=>r.querySelector('input[type=checkbox]')).map(r=>+r.dataset.id);
  const btnC = document.getElementById('btnCopyAll');
  const st   = document.getElementById('status');
  btnC.disabled = true; btnC.textContent = 'Copiando…';
  let res, data;
  try{{
    res  = await fetch('/prompts', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{ids}})}});
    data = await res.json();
  }} catch(e){{
    btnC.disabled=false; btnC.textContent='📋 Copiar TODOS los prompts';
    st.textContent = '❌ Error al contactar el servidor'; return;
  }}
  const textToCopy = data.text || data.txt_text || '';
  const extraInfo  = data.txt_path ? ' (guardado en ' + data.txt_path + ')' : '';
  const ta = document.createElement('textarea');
  ta.value = textToCopy;
  ta.style.cssText = 'position:fixed;top:-9999px;left:-9999px';
  document.body.appendChild(ta);
  ta.focus(); ta.select();
  let ok = false;
  try{{ ok = document.execCommand('copy'); }} catch(_){{}}
  document.body.removeChild(ta);
  if(!ok){{ try{{ await navigator.clipboard.writeText(textToCopy); ok=true; }} catch(_){{}} }}
  btnC.disabled=false;
  if(ok){{
    btnC.textContent='✅ Copiados';
    st.textContent = data.count + ' prompts copiados al portapapeles' + extraInfo;
    setTimeout(()=>{{ btnC.textContent='📋 Copiar TODOS los prompts'; }}, 2500);
  }} else {{
    btnC.textContent='📋 Copiar TODOS los prompts';
    st.textContent = '⚠ No se pudo copiar automáticamente' + extraInfo;
  }}
}}

async function copiarPrompts(){{
  const ids = [...rows].filter(r=>{{const cb=r.querySelector('input[type=checkbox]');return cb&&cb.checked;}}).map(r=>+r.dataset.id);
  const btnC = document.getElementById('btnCopy');
  const st   = document.getElementById('status');
  btnC.disabled = true; btnC.textContent = 'Copiando…';
  let res, data;
  try{{
    res  = await fetch('/prompts', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{ids}})}});
    data = await res.json();
  }} catch(e){{
    btnC.disabled=false; btnC.textContent='📋 Copiar prompts';
    st.textContent = '❌ Error al contactar el servidor'; return;
  }}
  const textToCopy2 = data.text || data.txt_text || '';
  const extraInfo2  = data.txt_path ? ' (guardado en ' + data.txt_path + ')' : '';
  const ta2 = document.createElement('textarea');
  ta2.value = textToCopy2;
  ta2.style.cssText = 'position:fixed;top:-9999px;left:-9999px';
  document.body.appendChild(ta2);
  ta2.focus(); ta2.select();
  let ok = false;
  try{{ ok = document.execCommand('copy'); }} catch(_){{}}
  document.body.removeChild(ta2);
  if(!ok){{ try{{ await navigator.clipboard.writeText(textToCopy2); ok=true; }} catch(_){{}} }}
  btnC.disabled=false;
  if(ok){{
    btnC.textContent='✅ Copiados';
    st.textContent = data.count + ' prompts copiados al portapapeles' + extraInfo2;
    setTimeout(()=>{{ btnC.textContent='📋 Copiar prompts'; }}, 2500);
  }} else {{
    btnC.textContent='📋 Copiar prompts';
    st.textContent = '⚠ No se pudo copiar automáticamente' + extraInfo2;
  }}
}}

async function aprobar(){{
  const checked_ids = [...rows].filter(r=>{{const cb=r.querySelector('input[type=checkbox]');return !cb||cb.checked;}}).map(r=>+r.dataset.id);
  const yt_ids      = [...rows].filter(r=>{{const cb=r.querySelector('input[type=checkbox]');return cb&&!cb.checked;}}).map(r=>+r.dataset.id);
  const fuente      = document.querySelector('input[name=fuente]:checked').value;
  const btn         = document.getElementById('btnAprobar');
  btn.disabled = true; btn.textContent = 'Guardando…';
  document.getElementById('status').textContent = 'Guardando selección…';
  const res = await fetch('/save', {{
    method:'POST', headers:{{'Content-Type':'application/json'}},
    body: JSON.stringify({{ids: checked_ids, yt_ids, fuente}})
  }});
  if(res.ok){{
    btn.textContent = '✅ Aprobado';
    document.getElementById('status').textContent =
      checked_ids.length + ' con imagen (' + fuente + ') · ' + yt_ids.length + ' con clip YT — estado guardado. Los planos animados ya se están generando: puedes ir haciendo las imágenes Flow.';
  }} else {{
    btn.disabled = false; btn.textContent = '✅ Aprobar';
    document.getElementById('status').textContent = '❌ Error al guardar';
  }}
}}

async function armar(){{
  const marcada = r => {{const cb=r.querySelector('input[type=checkbox]');return !cb||cb.checked;}};
  const ids    = [...rows].filter(marcada).map(r=>+r.dataset.id);
  const yt_ids = [...rows].filter(r=>!marcada(r)).map(r=>+r.dataset.id);
  const fuente = document.querySelector('input[name=fuente]:checked').value;
  const res = await fetch('/armar', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{ids, yt_ids, fuente}})}});
  const j = res.ok ? await res.json() : {{ok:false, mensaje:'❌ No se pudo lanzar'}};
  document.getElementById('status').textContent = j.ok ? 'Armando y, al terminar, animando tu ZIP de Flow.' : j.mensaje;
  if(!j.ok) alert(j.mensaje);
  verAvance();
}}

async function aCola(){{
  const marcada = r => {{const cb=r.querySelector('input[type=checkbox]');return !cb||cb.checked;}};
  const ids    = [...rows].filter(marcada).map(r=>+r.dataset.id);
  const yt_ids = [...rows].filter(r=>!marcada(r)).map(r=>+r.dataset.id);
  const fuente = document.querySelector('input[name=fuente]:checked').value;
  const res = await fetch('/cola', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{ids, yt_ids, fuente}})}});
  const j = await res.json();
  document.getElementById('status').textContent = j.mensaje; alert(j.mensaje);
}}

async function aCapcut(b){{
  b.disabled = true; b.textContent = 'Guardando y abriendo…';
  try {{
    const j = await (await fetch('/capcut', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:'{{}}'}})).json();
    document.getElementById('status').textContent = j.mensaje; alert(j.mensaje);
  }} catch(e) {{ alert('No se pudo abrir en CapCut'); }}
  b.disabled = false; b.textContent = '🎬 Abrir en CapCut';
}}

async function verAvance(){{
  const d = await (await fetch('/estado')).json();
  const icono = {{'listo':'✅','corriendo':'⏳','espera':'▫️','falló':'⚠️'}};
  const linea = (titulo, e) => !e ? '' : titulo + ': ' + (e.corriendo ? '⏳ en marcha (' + e.hechos + ' de ' + e.total + ')'
      : (e.fallos.length ? '⚠ terminó con fallos' : '✅ listo'))
      + (e.tareas||[]).map(t=>'\\n   ' + icono[t[1]] + ' ' + t[0]).join('') + e.fallos.map(f=>'\\n   • '+f).join('') + '\\n';
  document.getElementById('avance').textContent = linea('Armado', d.armar) + linea('ZIP', d.zip);
  document.getElementById('btnAprobar').disabled = !!(d.armar && d.armar.corriendo);
  clearTimeout(window._av);
  if((d.armar && d.armar.corriendo) || (d.zip && d.zip.corriendo)) window._av = setTimeout(verAvance, 4000);
}}
verAvance();

async function generarFlowMCP(){{
  const ids = [...rows].filter(r=>{{const cb=r.querySelector('input[type=checkbox]');return cb&&cb.checked;}}).map(r=>+r.dataset.id);
  const btn = document.getElementById('btnFlowMCP');
  const st  = document.getElementById('status');
  if(ids.length === 0){{ st.textContent = '⚠ No hay segmentos seleccionados'; return; }}
  btn.disabled = true; btn.textContent = 'Lanzando…';
  st.textContent = 'Iniciando generación con Flow MCP…';
  const res  = await fetch('/generate_flow_mcp', {{
    method:'POST', headers:{{'Content-Type':'application/json'}},
    body: JSON.stringify({{ids}})
  }});
  const data = await res.json();
  if(res.ok && data.ok){{
    btn.disabled = false; btn.textContent = '🤖 Flow MCP';
    st.textContent = '✅ Cola guardada (' + data.count + ' segmentos) — en tu Claude escribe: procesa flow_mcp_queue';
  }} else {{
    btn.disabled = false; btn.textContent = '🤖 Flow MCP';
    st.textContent = '❌ ' + (data.error || 'Error al lanzar Flow MCP');
  }}
}}

async function subirBaserow(){{
  const btn = document.getElementById('btnBaserow');
  const st  = document.getElementById('status');
  btn.disabled = true; btn.textContent = 'Subiendo…';
  st.textContent = 'Borrando Baserow y subiendo segmentos aprobados…';
  const res = await fetch('/upload_baserow', {{method:'POST'}});
  const data = await res.json();
  if(res.ok && data.ok){{
    btn.textContent = '✅ Subido';
    st.textContent = data.count + ' segmentos subidos a Baserow';
  }} else {{
    btn.disabled = false; btn.textContent = '⬆ Subir a Baserow';
    st.textContent = '❌ ' + (data.error || 'Error al subir');
  }}
}}
</script>
</body></html>"""


def run_approval(segments, video_name, carpeta=None, trigger_colors=None, port=5099):
    """
    Lanza la página de aprobación y devuelve (approved_segments, fuente).
    fuente es "flow", "ai33pro" o "muapi".
    Devuelve (None, None) si el usuario cancela.
    """
    import threading, webbrowser, subprocess as _sp
    # Matar cualquier proceso que tenga el puerto ocupado (fix raíz)
    try:
        pids = _sp.check_output(["lsof", "-t", f"-i:{port}"], text=True).split()
        for pid in pids:
            _sp.call(["kill", "-9", pid])
        if pids:
            time.sleep(0.5)
    except Exception:
        pass
    try:
        from flask import Flask as _Flask, request as _req, jsonify as _jsonify, Response as _Resp
    except ImportError:
        print("  ⚠ Flask no disponible — aprobando todos los segmentos sin revisión.")
        return segments, "flow"

    if carpeta:   # estilo de cine del canal en las descripciones de Flow, antes de que se copien
        import estilo_cine
        if estilo_cine.aplicar(segments, carpeta):
            tl_f = pathlib.Path(carpeta) / "05-montaje" / "timeline.json"
            if tl_f.exists():
                tl = json.loads(tl_f.read_text(encoding="utf-8"))
                nuevos = {x["segment_id"]: x for x in segments if x.get("estilo_cine")}
                for x in tl["visual_timeline"]:
                    if x.get("segment_id") in nuevos:
                        x.update(ia_prompt=nuevos[x["segment_id"]]["ia_prompt"], estilo_cine=nuevos[x["segment_id"]]["estilo_cine"])
                tl_f.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    colors  = {**DEFAULT_TRIGGER_COLORS, **(trigger_colors or {})}
    page    = _build_page(segments, video_name, colors, carpeta=carpeta)
    _app    = _Flask(f"approval_{port}")
    _result = {"segments": None, "fuente": "flow", "done": threading.Event()}
    seg_by_id = {s["segment_id"]: s for s in segments}

    @_app.route("/")
    def index():
        return _Resp(_build_page(segments, video_name, colors, carpeta=carpeta) if carpeta else page, mimetype="text/html")

    @_app.route("/otra", methods=["POST"])
    def otra_imagen():
        import agregar_imagenes as _ai
        try:
            ok = _ai.otra(carpeta, int(_req.get_json()["id"]))
        except Exception as e:
            return _jsonify({"ok": False, "error": str(e)[:200]}), 500
        if ok:  # el timeline en memoria también cambia
            _tl = json.loads((pathlib.Path(carpeta) / "05-montaje" / "timeline.json").read_text(encoding="utf-8"))["visual_timeline"]
            nuevo = {x["segment_id"]: x for x in _tl}
            for sg in segments:
                if sg.get("segment_id") in nuevo and sg.get("type") == "imagen_web":
                    sg.update({k: nuevo[sg["segment_id"]].get(k) for k in ("imagen", "fuente_imagen", "afinidad_imagen", "cand")})
        return _jsonify({"ok": ok})

    @_app.route("/mezcla", methods=["POST"])
    def mezcla():
        import mezcla_relleno as _mr, subprocess as _sp3
        _mr.guardar(carpeta, _req.get_json())
        raiz3 = pathlib.Path(__file__).resolve().parent
        r = _sp3.run(["python3", str(raiz3 / "armar_relleno.py"), str(pathlib.Path(carpeta).resolve()), "--propuesta"],
                     cwd=raiz3, capture_output=True, text=True, timeout=900)
        return _jsonify({"ok": r.returncode == 0, "log": r.stdout[-300:] + r.stderr[-300:]}), (200 if r.returncode == 0 else 500)

    @_app.route("/audio")
    def serve_audio():
        if carpeta is None:
            return _Resp("no audio", status=404)
        import os
        from flask import send_file
        folder = pathlib.Path(carpeta)
        # Preferir audio.mp3 explícito; si no, el primero alfabético
        explicit = folder / "audio.mp3"
        if explicit.exists():
            return send_file(str(explicit), mimetype="audio/mpeg")
        # Sin los que empiezan con "_" (_xxx_sin_intro.mp3, _intro_clip.mp3): el audio del video es el que lleva la intro
        mp3s = sorted(f for f in folder.glob("*.mp3") if not f.name.startswith("_") and "_test" not in f.name and "_src" not in f.name)
        if not mp3s:
            return _Resp("no mp3", status=404)
        return send_file(str(mp3s[0]), mimetype="audio/mpeg")

    @_app.route("/prompts", methods=["POST"])
    def get_prompts():
        data = _req.get_json()
        ids  = set(data.get("ids", []))
        # Si el cliente pide "todos" (btnCopyAll envía todos los IDs del DOM),
        # ignorar los IDs del cliente y devolver todos los del servidor — evita
        # que un DOM cacheado de otra sesión traiga IDs de otro personaje.
        use_all = not ids or ids == set(seg_by_id.keys())
        if use_all:
            valid_ids = sorted(seg_by_id.keys())
        else:
            valid_ids = sorted(ids & set(seg_by_id.keys()))
        lines = [
            seg_by_id[i].get("ia_prompt", "").strip()
            for i in valid_ids
            if seg_by_id[i].get("ia_prompt", "").strip()
        ]
        text = "\n\n".join(lines)
        # si son más de 50000 chars → guardar a txt ADEMÁS de devolver el texto
        resp = {"text": text, "count": len(lines)}
        if len(text) > 50000:
            txt_path = pathlib.Path(carpeta) / "05-montaje" / "prompts_aprobados.txt" if carpeta else pathlib.Path("prompts_aprobados.txt")
            txt_path.parent.mkdir(parents=True, exist_ok=True)
            txt_path.write_text(text, encoding="utf-8")
            resp["txt_path"] = str(txt_path)
        return _jsonify(resp)

    # archivo persistente de selección
    state_file = (pathlib.Path(carpeta) / "05-montaje" / "aprobados.json") if carpeta else pathlib.Path("aprobados.json")

    @_app.route("/save", methods=["POST"])
    def save():
        data      = _req.get_json()
        ids       = set(data.get("ids", []))
        yt_ids    = set(data.get("yt_ids", []))
        fuente    = data.get("fuente", "flow")
        approved  = [seg_by_id[i] for i in sorted(ids)    if i in seg_by_id]
        yt_segs   = [{**seg_by_id[i], "source": "yt"} for i in sorted(yt_ids) if i in seg_by_id]
        state     = {"fuente": fuente, "approved_ids": sorted(ids), "yt_ids": sorted(yt_ids)}
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(state, indent=2), encoding="utf-8")
        _result["segments"] = approved
        _result["yt_segs"]  = yt_segs
        _result["fuente"]   = fuente
        _result["done"].set()

        # ── Disparar generador de clips Remotion en background ──────────────
        planos = [s for s in approved if s.get("type") == "plano_animado"]
        if planos and carpeta:
            import subprocess as _sp, pathlib as _pl
            raiz = _pl.Path(__file__).resolve().parent
            dirp = _pl.Path(carpeta).resolve()
            log = raiz / "logs" / f"planos_{dirp.name}.log"
            log.parent.mkdir(exist_ok=True)
            # proceso propio: sigue aunque el servidor de aprobación se cierre
            with open(log, "w") as salida:
                _sp.Popen(["python3", str(raiz / "generar_clips_remotion.py"), str(dirp.relative_to(raiz))],
                          cwd=raiz, stdout=salida, stderr=_sp.STDOUT, start_new_session=True)
            print(f"[timeline_approval] ▶ generando {len(planos)} planos animados (log: {log})")

        imgs = [s for s in approved if s.get("type") in ("imagen_web", "imagen_real_x")]
        if imgs and carpeta:
            import subprocess as _sp2, pathlib as _pl2
            raiz2 = _pl2.Path(__file__).resolve().parent
            dir2 = _pl2.Path(carpeta).resolve()
            log2 = raiz2 / "logs" / f"imagenes_{dir2.name}.log"
            with open(log2, "w") as salida2:
                _sp2.Popen(["python3", str(raiz2 / "agregar_imagenes.py"), str(dir2), "--materializar"],
                           cwd=raiz2, stdout=salida2, stderr=_sp2.STDOUT, start_new_session=True)
            print(f"[timeline_approval] ▶ preparando {len(imgs)} imágenes reales (log: {log2})")

        return _jsonify({"ok": True})

    def _lanzar(modo, todo=False):
        raiz = pathlib.Path(__file__).resolve().parent
        dirp = pathlib.Path(carpeta).resolve()
        e = _leer_estado(modo)
        if e and e.get("corriendo") and subprocess.run(["pgrep", "-f", f"armar_todo.py ({modo}|todo) {dirp}$"],
                                                       capture_output=True).returncode == 0:
            return
        log = raiz / "logs" / f"{modo}_{dirp.name}.log"
        log.parent.mkdir(exist_ok=True)
        (dirp / "05-montaje" / f"estado_{modo}.json").write_text(json.dumps(
            {"corriendo": True, "paso": "Arrancando", "hechos": 0, "total": 1, "fallos": []}), encoding="utf-8")
        entorno = dict(os.environ)
        if todo:
            (dirp / "05-montaje" / "estado_zip.json").unlink(missing_ok=True)
            if (dirp / "05-montaje" / "flow.zip").exists():
                entorno["ARMAR_ZIP"] = str(dirp / "05-montaje" / "flow.zip")    # el ZIP ya verificado
        with open(log, "w") as salida:  # proceso propio: sigue aunque se cierre la página
            subprocess.Popen([sys.executable, str(raiz / "armar_todo.py"), "todo" if todo else modo, str(dirp)],
                             cwd=raiz, env=entorno, stdout=salida, stderr=subprocess.STDOUT, start_new_session=True)

    def _leer_estado(modo):
        p = pathlib.Path(carpeta) / "05-montaje" / f"estado_{modo}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    @_app.route("/armar", methods=["POST"])
    def armar_route():
        # Un solo botón: verifica fotos, video y ZIP; arma y después anima el ZIP
        data = _req.get_json()
        import cola_noche
        ok, mensaje, pedidas, _ = cola_noche.revisar(carpeta)
        if not ok:
            return _jsonify({"ok": False, "mensaje": "⛔ No se armó. " + mensaje})
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps({"fuente": data.get("fuente", "flow"), "approved_ids": sorted(data.get("ids", [])),
                                          "yt_ids": sorted(data.get("yt_ids", []))}, indent=2), encoding="utf-8")
        _lanzar("armar", todo=bool(pedidas))
        return _jsonify({"ok": True})

    @_app.route("/cola", methods=["POST"])
    def cola_route():
        data = _req.get_json()
        import cola_noche
        ok, mensaje = cola_noche.anadir(carpeta)
        if ok:      # sin ZIP no se guarda nada
            state_file.parent.mkdir(parents=True, exist_ok=True)
            state_file.write_text(json.dumps({"fuente": data.get("fuente", "flow"), "approved_ids": sorted(data.get("ids", [])),
                                              "yt_ids": sorted(data.get("yt_ids", []))}, indent=2), encoding="utf-8")
        else:
            mensaje = "⛔ ERROR, no se guardó. " + mensaje
        return _jsonify({"ok": ok, "mensaje": mensaje})

    @_app.route("/capcut", methods=["POST"])
    def capcut_route():
        if not _req.is_json:
            return _jsonify({"mensaje": "Petición no válida"}), 400
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().parent / "exportar_capcut.py"),
                            str(pathlib.Path(carpeta).resolve()), "--lanzar"], capture_output=True, text=True, timeout=900)
        lineas = (r.stdout if r.returncode == 0 else r.stderr).strip().splitlines()
        return _jsonify({"mensaje": lineas[-1] if lineas else "No se pudo exportar"})

    @_app.route("/estado")
    def estado_route():
        return _jsonify({"armar": _leer_estado("armar"), "zip": _leer_estado("zip")})

    @_app.route("/generate_flow_mcp", methods=["POST"])
    def generate_flow_mcp_route():
        data = _req.get_json()
        ids  = set(data.get("ids", []))
        segs = [seg_by_id[i] for i in sorted(ids) if i in seg_by_id and seg_by_id[i].get("ia_prompt", "").strip()]
        if not segs:
            return _jsonify({"ok": False, "error": "No hay segmentos con prompt"}), 400
        try:
            generate_flow_mcp(segs, str(carpeta) if carpeta else ".")
            return _jsonify({"ok": True, "count": len(segs)})
        except Exception as e:
            return _jsonify({"ok": False, "error": str(e)}), 500

    @_app.route("/upload_baserow", methods=["POST"])
    def upload_baserow_route():
        if not state_file.exists():
            return _jsonify({"ok": False, "error": "Primero haz clic en Aprobar"}), 400
        state    = json.loads(state_file.read_text())
        approved = [seg_by_id[i] for i in state.get("approved_ids", []) if i in seg_by_id]
        try:
            upload_to_baserow(approved, str(carpeta) if carpeta else ".", **BASEROW_DEFAULTS)
            return _jsonify({"ok": True, "count": len(approved)})
        except Exception as e:
            return _jsonify({"ok": False, "error": str(e)}), 500

    import logging
    log = logging.getLogger("werkzeug")
    log.setLevel(logging.ERROR)

    srv = threading.Thread(
        target=lambda: _app.run(port=port, debug=False, use_reloader=False),
        daemon=True,
    )
    srv.start()
    time.sleep(0.8)

    print(f"\n  🌐 Aprobación en http://localhost:{port}")
    print(f"     Selecciona segmentos, elige fuente y haz clic en 'Aprobar'\n")
    webbrowser.open(f"http://localhost:{port}")
    _result["done"].wait()
    return _result["segments"], _result["fuente"], _result.get("yt_segs", [])


# ── Generadores ───────────────────────────────────────────────────────────────

def upload_to_baserow(approved, carpeta, token, table_id, api_base, **_):
    """Sube segmentos aprobados a Baserow (borra filas previas)."""
    def curl(method, path, data=None):
        cmd = ["curl", "-s", "-X", method, api_base + path,
               "-H", f"Authorization: Token {token}",
               "-H", "Content-Type: application/json"]
        if data:
            cmd += ["-d", json.dumps(data)]
        out = subprocess.check_output(cmd, timeout=30)
        return json.loads(out) if out.strip() else {}

    existing = curl("GET", f"/database/rows/table/{table_id}/?user_field_names=true&size=200")
    for row in existing.get("results", []):
        curl("DELETE", f"/database/rows/table/{table_id}/{row['id']}/")

    for seg in approved:
        ia_p  = (seg.get("ia_prompt") or "").strip()
        sid   = seg.get("segment_id", 0)
        desc  = seg.get("scene_description") or seg.get("scene_description_es") or ""
        veo_p = f"[{sid}] Slow cinematic zoom in. {desc}"
        curl("POST", f"/database/rows/table/{table_id}/?user_field_names=true",
             data={"Image Prompt": ia_p, "VEO Prompt": veo_p, "Mode": "Imagegen", "Status": "pending"})

    print(f"  ✅ {len(approved)} segmentos subidos a Baserow")


def generate_ai33pro(approved, carpeta):
    """Genera imágenes con ai33pro para cada segmento aprobado."""
    script = pathlib.Path(__file__).parent / "imagen_ai33pro.py"
    for seg in approved:
        subprocess.Popen([sys.executable, str(script), str(carpeta), "--seg", str(seg["segment_id"])])
    print(f"  ✅ ai33pro lanzado para {len(approved)} segmentos")


def generate_flow_mcp(approved, carpeta, mode="image"):
    """Guarda cola JSON para que Claude la procese con el MCP google-flow."""
    output_dir = pathlib.Path(carpeta) / "03-imagenes" if carpeta and carpeta != "." else pathlib.Path.home() / "Downloads" / "veo-folder-1"
    output_dir.mkdir(parents=True, exist_ok=True)

    queue = {
        "canal": __import__('nombres').nicho(carpeta) if carpeta else "",
        "proyecto": str(pathlib.Path(carpeta).name) if carpeta else "",
        "output_dir": str(output_dir),
        "mode": mode,  # "image" o "video"
        "total": len(approved),
        "segmentos": [
            {"segment_id": seg["segment_id"], "ia_prompt": seg.get("ia_prompt", "").strip()}
            for seg in approved
        ]
    }

    queue_path = pathlib.Path(carpeta) / "05-montaje" / "flow_mcp_queue.json" if carpeta else pathlib.Path("flow_mcp_queue.json")
    queue_path.parent.mkdir(parents=True, exist_ok=True)
    queue_path.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n  🤖 Cola Flow MCP guardada: {queue_path}")
    print(f"     {len(approved)} segmentos listos para generar")
    print(f"\n  ▶ En tu Claude, escribe:")
    print(f"     procesa flow_mcp_queue en {queue_path}")


def generate_muapi(approved, carpeta):
    """Genera imágenes con muapi para cada segmento aprobado."""
    script = pathlib.Path(__file__).parent / "imagen_muapi.py"
    if script.exists():
        for seg in approved:
            subprocess.Popen([sys.executable, str(script), str(carpeta), "--seg", str(seg["segment_id"])])
        print(f"  ✅ muapi lanzado para {len(approved)} segmentos")
    else:
        print("  ⚠ imagen_muapi.py no encontrado — usando ai33pro como fallback")
        generate_ai33pro(approved, carpeta)

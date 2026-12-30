#!/usr/bin/env python3
"""
generar_plano_animado.py
========================
Genera clips animados (plano_animado) para todos los segmentos
con animation_beats en el timeline.json de un personaje.

Uso:
  python3 generar_plano_animado.py <carpeta_personaje>
  python3 generar_plano_animado.py riqueza/maria_gabriela_chavez/
  python3 generar_plano_animado.py riqueza/maria_gabriela_chavez/ --segs 2,7,13

Para cada segmento plano_animado:
  1. Crea carpeta seg{N}/remotion/ con proyecto Remotion completo
  2. Copia imagen de fondo desde 03-imagenes/ (flow_NNNN_zp.mp4 → extrae frame)
     o desde la ruta indicada en ia_prompt_image
  3. Genera los archivos .tsx/.json con los beats del timeline
  4. Renderiza: out/seg{N}.mp4
  5. Actualiza clip_path en timeline.json

REGLA: beats posicionados en zona inferior (y >= 680/1080) — NUNCA tapan texto de arriba.
"""

import sys, json, os, pathlib, subprocess, shutil, argparse, re, random

FPS = 30
W, H = 1920, 1080

# ── Fondos globales — copiados de veo-folder-1/fondos ──────────────────────
FONDOS_DIR = pathlib.Path("/Users/anyelocuesta/Downloads/Canales/assets/fondos-animado")

# ── Y base de los beats — zona inferior del frame ──────────────────────────
# y=760 = 70% del frame → beats siempre debajo del texto principal
BEAT_Y_TITULO = 760
BEAT_Y_VALOR  = 840


def extraer_frame_de_video(video_path: pathlib.Path, out_jpg: pathlib.Path, t: float = 1.0):
    """Extrae un frame de un video como JPEG para usar de fondo."""
    subprocess.run([
        "ffmpeg", "-y", "-ss", str(t), "-i", str(video_path),
        "-frames:v", "1", "-q:v", "2", str(out_jpg)
    ], check=True, capture_output=True)


def _parse_srt(srt_path) -> list:
    """Parsea un SRT y retorna lista de {start, end, text}."""
    import re as _re
    blocks = pathlib.Path(srt_path).read_text(encoding="utf-8", errors="ignore").strip().split("\n\n")
    result = []
    def tc(s):
        h, m, sec = s.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(sec)
    for block in blocks:
        lines = block.strip().split("\n")
        if len(lines) < 3:
            continue
        m = _re.match(r"([\d:,]+) --> ([\d:,]+)", lines[1])
        if not m:
            continue
        result.append({
            "start": tc(m.group(1)),
            "end":   tc(m.group(2)),
            "text":  " ".join(lines[2:]).lower(),
        })
    return result


def distribuir_tiempos(beats: list, duracion: float,
                       seg_start: float = None, srt_path=None) -> list:
    """
    Mapea cada beat al momento en que se menciona en el SRT.
    Si encuentra el keyword del beat en el rango del segmento, usa ese
    timestamp (relativo al inicio del clip). Fallback: distribución uniforme.
    """
    n = len(beats)
    inicio_fb = 1.5
    fin_fb    = duracion - 2.5

    # Intentar sincronizar con SRT
    srt_entries = []
    if srt_path and pathlib.Path(str(srt_path)).exists() and seg_start is not None:
        try:
            srt_entries = _parse_srt(srt_path)
        except Exception:
            pass

    seg_end = (seg_start or 0) + duracion
    rango = [e for e in srt_entries if e["start"] < seg_end and e["end"] > (seg_start or 0)]

    # Encontrar en qué bloque SRT cae cada beat
    from collections import defaultdict as _dd
    beat_entries = []
    for b in beats:
        kw = b.lower().strip()
        match = None
        for entry in rango:
            if kw in entry["text"]:
                match = entry; break
        if match is None and len(kw) >= 4:
            for entry in rango:
                if kw[:4] in entry["text"]:
                    match = entry; break
        beat_entries.append(match)

    t_ins = [None] * n
    if any(e is not None for e in beat_entries):
        # Agrupar beats por bloque SRT — los del mismo bloque se distribuyen dentro de él
        grupos = _dd(list)
        for i, entry in enumerate(beat_entries):
            key = (entry["start"], entry["end"]) if entry else None
            grupos[key].append(i)
        for key, idxs in grupos.items():
            if key is None:
                continue
            blk_start, blk_end = key
            t_rel_blk = round(max(blk_start, seg_start) - seg_start - 0.15, 2)
            t_rel_blk = max(0.5, t_rel_blk)
            blk_dur = max(blk_end - blk_start, 0.1)
            # Distribuir uniformemente dentro del bloque (mín 0.7s por beat)
            sep = max(0.7, blk_dur / len(idxs))
            for pos, i in enumerate(idxs):
                t_ins[i] = round(t_rel_blk + pos * sep, 2)

    found = [(i, t) for i, t in enumerate(t_ins) if t is not None]
    if found:
        # Rellenar faltantes interpolando entre vecinos conocidos
        for i in range(n):
            if t_ins[i] is not None:
                continue
            prevs = [(j, t) for j, t in found if j < i]
            nexts = [(j, t) for j, t in found if j > i]
            if prevs and nexts:
                pi, pt = prevs[-1]; ni, nt = nexts[0]
                t_ins[i] = round(pt + (nt - pt) * (i - pi) / (ni - pi), 2)
            elif prevs:
                t_ins[i] = round(prevs[-1][1] + 0.8 * (i - prevs[-1][0]), 2)
            elif nexts:
                t_ins[i] = round(max(0.5, nexts[0][1] - 0.8 * (nexts[0][0] - i)), 2)
            else:
                slot = (fin_fb - inicio_fb) / n
                t_ins[i] = round(inicio_fb + i * slot, 2)
        # Garantizar orden creciente (mín 0.6s entre beats)
        for i in range(1, n):
            if t_ins[i] <= t_ins[i-1]:
                t_ins[i] = round(t_ins[i-1] + 0.6, 2)

        result = []
        for i, beat in enumerate(beats):
            t_out = t_ins[i+1] - 0.1 if i + 1 < n else duracion
            result.append({"label": beat, "t_in": t_ins[i], "t_out": round(t_out, 2)})
        return result

    # Fallback uniforme
    slot = (fin_fb - inicio_fb) / n
    result = []
    for i, beat in enumerate(beats):
        t_in  = inicio_fb + i * slot
        t_out = inicio_fb + (i + 1) * slot - 0.1
        result.append({"label": beat, "t_in": round(t_in, 2), "t_out": round(t_out, 2)})
    return result


def generar_t_json(beats_timing: list, duracion: float) -> dict:
    """Genera el dict de tiempos para t.json."""
    t = {}
    for b in beats_timing:
        key = re.sub(r'[^a-z0-9]', '_', b["label"].lower())
        key = re.sub(r'_+', '_', key).strip('_') or f"beat_{i}"
        if key and key[0].isdigit():
            key = f"b_{key}"
        t[key] = b["t_in"]
    t["fin"] = duracion
    return t


def generar_camera_tsx(beats_timing: list, duracion: float) -> str:
    fps = FPS
    dur_frames = int(duracion * fps)

    # Ken Burns: pulso en cada beat — zoom in al aparecer, leve pull-back entre beats
    # Estructura: frame de inicio en 1.0, en cada beat sube 0.22, entre beats baja 0.07
    kb_keys = [{"frame": 0, "scale": 1.0, "tx": 0, "ty": 0}]
    base_scale = 1.0
    for i, b in enumerate(beats_timing):
        f_in  = max(0, int(b["t_in"] * fps) - 4)   # 4 frames antes: empezar a subir
        f_peak = int(b["t_in"] * fps) + 10           # peak: 10 frames después del beat
        f_out  = int(b["t_out"] * fps) - 6 if b.get("t_out") else f_peak + 20
        peak_scale = round(base_scale + 0.22, 2)
        rest_scale = round(peak_scale - 0.07, 2)
        # tx/ty: leve desplazamiento alternado para dar dinamismo
        tx = round((-1 if i % 2 == 0 else 1) * 12, 1)
        ty = round((-1 if i % 3 == 0 else 1) * 8, 1)
        kb_keys.append({"frame": f_in,   "scale": base_scale,  "tx": 0,  "ty": 0})
        kb_keys.append({"frame": f_peak, "scale": peak_scale,  "tx": tx, "ty": ty})
        if f_out > f_peak:
            kb_keys.append({"frame": f_out, "scale": rest_scale, "tx": round(tx*0.4, 1), "ty": round(ty*0.4, 1)})
        base_scale = rest_scale
    kb_keys.append({"frame": dur_frames, "scale": base_scale, "tx": 0, "ty": 0})
    # Eliminar duplicados de frame y ordenar
    seen = set()
    kb_keys_clean = []
    for k in sorted(kb_keys, key=lambda x: x["frame"]):
        if k["frame"] not in seen:
            seen.add(k["frame"])
            kb_keys_clean.append(k)
    kb_keys = kb_keys_clean

    keys_str = "\n".join(
        f"  {{ frame: {k['frame']}, scale: {k['scale']}, tx: {k['tx']}, ty: {k['ty']} }},"
        for k in kb_keys
    )

    return f"""export const FPS = {fps};
export const DURACION = {dur_frames}; // {duracion}s

export const KB_KEYS = [
{keys_str}
];

function lerp(a: number, b: number, t: number) {{ return a + (b - a) * t; }}
function easeInOut(t: number) {{ return t < 0.5 ? 2*t*t : -1+(4-2*t)*t; }}

export function kenBurns(frame: number): {{ scale: number; tx: number; ty: number }} {{
  let ki = KB_KEYS.length - 2;
  for (let i = 0; i < KB_KEYS.length - 1; i++) {{
    if (frame >= KB_KEYS[i].frame && frame < KB_KEYS[i+1].frame) {{ ki = i; break; }}
  }}
  const k0 = KB_KEYS[ki];
  const k1 = KB_KEYS[Math.min(ki+1, KB_KEYS.length-1)];
  const span = (k1.frame - k0.frame) || 1;
  const t = easeInOut(Math.min(1, Math.max(0, (frame - k0.frame) / span)));
  return {{
    scale: lerp(k0.scale, k1.scale, t),
    tx:    lerp(k0.tx,    k1.tx,    t),
    ty:    lerp(k0.ty,    k1.ty,    t),
  }};
}}

export function handheld(frame: number) {{
  const t = frame / FPS;
  return {{
    dx:  Math.sin(t * 0.4) * 3.5 + Math.sin(t * 1.1) * 1.4,
    dy:  Math.cos(t * 0.35) * 2.8 + Math.cos(t * 0.8) * 1.0,
    rot: Math.sin(t * 0.3) * 0.12,
  }};
}}
"""


def _detectar_estilo(beats: list) -> str:
    """
    Elige el estilo según el contenido:
    - post_its: SOLO cuando hay muchos ítems visuales (≥5 beats) — tipo galería
    - mapa_transporte: rutas, geografía, conexiones entre lugares
    - tipo_cinetica: cifras, montos, porcentajes
    - noir_detective: default para texto investigativo (nombres, fechas, documentos, evidencias)
    """
    if not beats or not isinstance(beats[0], dict):
        return "noir_detective"
    texto = " ".join(b["label"].lower() for b in beats)
    n = len(beats)

    # Muchos ítems visuales → post_its (galería)
    if n >= 5:
        return "post_its"

    # Rutas internacionales/países → Globo 3D
    global_kw = ["país","pais","panama","venezuela","colombia","rusia","iran","turquia",
                 "eeuu","usa","europa","continente","internacional","extradicion","embajada",
                 "pasaporte","vuelo","aeropuerto","frontera"]
    if any(k in texto for k in global_kw):
        return "three_globo"

    # Ruta/geografía local → Mapa de Transporte
    ruta_kw = ["puerto","banco","ruta","ciudad","conexion","conexión",
               "contrato","acuerdo","traslado","viaje","transferencia","canal","destino",
               "origen","llegada"]
    if any(k in texto for k in ruta_kw):
        return "mapa_transporte"

    # Cifras/montos → Tipografía Cinética
    cifra_kw = ["$","millones","millardo","billones","%","usd","bs","€","£","dólares","dolares"]
    if any(k in texto for k in cifra_kw):
        return "tipo_cinetica"

    # Default: Noir Detective — para nombres, fechas, documentos, evidencias
    return "noir_detective"


def _world_mapa_transporte(beats: list, t_json: dict) -> str:
    """Estilo 07 — líneas que se dibujan entre estaciones con nombres grandes."""
    COLS = ["#e63946","#f4a261","#2a9d8f","#e9c46a","#a8dadc","#457b9d"]
    n = len(beats)
    # Distribuir estaciones en arco horizontal (zona inferior del frame)
    import math
    estaciones = []
    for i, b in enumerate(beats):
        t = i / max(1, n - 1)
        x = int(240 + t * 1440)
        y = int(680 + math.sin(t * math.pi) * 200)
        estaciones.append({"x": x, "y": y, "label": b["label"], "color": COLS[i % len(COLS)]})

    keys = []
    for b in beats:
        k = re.sub(r'[^a-z0-9]', '_', b["label"].lower())
        k = re.sub(r'_+', '_', k).strip('_') or "beat"
        if k and k[0].isdigit(): k = f"b_{k}"
        keys.append(k)

    lines_code = []
    for i in range(len(estaciones) - 1):
        e0, e1 = estaciones[i], estaciones[i+1]
        ancla_key = keys[i+1]
        col = estaciones[i+1]["color"]
        lines_code.append(f'      <LineaRuta x1={{{e0["x"]}}} y1={{{e0["y"]}}} x2={{{e1["x"]}}} y2={{{e1["y"]}}} anclaKey="{ancla_key}" color="{col}" />')

    estaciones_code = []
    for i, (e, k) in enumerate(zip(estaciones, keys)):
        estaciones_code.append(f'      <Estacion x={{{e["x"]}}} y={{{e["y"]}}} label="{e["label"]}" anclaKey="{k}" color="{e["color"]}" />')

    return f"""import React from "react";
import {{ useCurrentFrame, interpolate, Easing }} from "remotion";
import T from "./t.json";
import {{ FPS }} from "./Camera";

function sp(frame: number, anclaF: number) {{
  const t = Math.max(0, (frame - anclaF) / FPS);
  const w = Math.sqrt(180); const d = 20 / (2 * Math.sqrt(180));
  const wd = w * Math.sqrt(1 - d*d);
  return Math.max(0, 1 - Math.exp(-d*w*t) * Math.cos(wd*t));
}}

interface LR {{ x1:number;y1:number;x2:number;y2:number;anclaKey:string;color:string }}
const LineaRuta: React.FC<LR> = ({{x1,y1,x2,y2,anclaKey,color}}) => {{
  const frame = useCurrentFrame();
  const anclaF = Math.round((T as any)[anclaKey] * FPS);
  const p = interpolate(frame,[anclaF, anclaF+22],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.cubic)}});
  return (
    <g>
      <line x1={{x1}} y1={{y1}} x2={{x1+(x2-x1)*p}} y2={{y1+(y2-y1)*p}} stroke="rgba(0,0,0,0.5)" strokeWidth={{14}} strokeLinecap="round"/>
      <line x1={{x1}} y1={{y1}} x2={{x1+(x2-x1)*p}} y2={{y1+(y2-y1)*p}} stroke={{color}} strokeWidth={{8}} strokeLinecap="round"/>
      {{p>0.05 && <circle cx={{x1+(x2-x1)*p}} cy={{y1+(y2-y1)*p}} r={{14}} fill="#fff" opacity={{0.95}}/>}}
    </g>
  );
}};

interface ES {{ x:number;y:number;label:string;anclaKey:string;color:string }}
const Estacion: React.FC<ES> = ({{x,y,label,anclaKey,color}}) => {{
  const frame = useCurrentFrame();
  const anclaF = Math.round((T as any)[anclaKey] * FPS);
  const sc = sp(frame, anclaF);
  if (sc <= 0.01) return null;
  const R = 32;
  const lw = label.length * 20 + 32;
  return (
    <g transform={{`translate(${{x}},${{y}}) scale(${{sc}})`}}>
      <circle r={{R*2.2}} fill="none" stroke={{color}} strokeWidth={{3}} opacity={{0.3}}/>
      <circle r={{R+8}} fill="#111" stroke={{color}} strokeWidth={{5}}/>
      <circle r={{R*0.5}} fill={{color}}/>
      <rect x={{R+18}} y={{-24}} width={{lw}} height={{48}} rx={{10}} fill="rgba(0,0,0,0.88)"/>
      <rect x={{R+18}} y={{-24}} width={{lw}} height={{48}} rx={{10}} fill="none" stroke={{color}} strokeWidth={{2}} opacity={{0.6}}/>
      <text x={{R+34}} y={{16}} fontSize={{26}} fontWeight="800" fontFamily="'Courier New',monospace" fill="#fff" letterSpacing="2">{{label}}</text>
    </g>
  );
}};

interface WP {{ frame:number }}
export const Mundo: React.FC<WP> = ({{frame}}) => (
  <g>
{chr(10).join(lines_code)}
{chr(10).join(estaciones_code)}
  </g>
);
"""


def _world_post_its(beats: list, t_json: dict) -> str:
    """Texto grande con wipe-in usando TextoGrande, posición distinta por beat."""
    POSICIONES = [
        (480,  820),
        (1440, 760),
        (960,  900),
        (380,  740),
        (1520, 850),
        (960,  800),
    ]
    keys = []
    for b in beats:
        k = re.sub(r'[^a-z0-9]', '_', b["label"].lower())
        k = re.sub(r'_+', '_', k).strip('_') or "beat"
        if k and k[0].isdigit(): k = f"b_{k}"
        keys.append(k)

    items_code = []
    for i, (b, k) in enumerate(zip(beats, keys)):
        x, y = POSICIONES[i % len(POSICIONES)]
        if i + 1 < len(beats):
            nk = keys[i+1]
            sale = f"T.{nk} - 0.1"
        else:
            sale = "T.fin"
        items_code.append(
            f'      <TextoGrande id="{k}_tit" text="{b["label"]}"' +
            f' x={{{x}}} y={{{y}}} size={{160}} color="#ffffff"' +
            f' ancla={{T.{k}}} sale={{{sale}}}/>')

    return '''import React from "react";
import T from "./t.json";
import { TextoGrande } from "./Piezas";

interface WorldProps { frame: number }
export const Mundo: React.FC<WorldProps> = ({ frame }) => (
  <g>
''' + "\n".join(items_code) + '''
  </g>
);
'''


def _world_tipo_cinetica(beats: list, t_json: dict) -> str:
    """Estilo 10 — texto que entra con impacto, grande, centrado."""
    keys = []
    for b in beats:
        k = re.sub(r'[^a-z0-9]', '_', b["label"].lower())
        k = re.sub(r'_+', '_', k).strip('_') or "beat"
        if k and k[0].isdigit(): k = f"b_{k}"
        keys.append(k)

    items_code = []
    COLS = ["#ffffff","#f4d35e","#e63946","#2a9d8f","#f4a261"]
    for i, (b, k) in enumerate(zip(beats, keys)):
        col = COLS[i % len(COLS)]
        if i + 1 < len(beats):
            nk = keys[i+1]
            sale = f'(T as any)["{nk}"] - 0.1'
        else:
            sale = 'T.fin'
        size = max(140, min(220, int(2800 / max(1, len(b["label"])))))
        items_code.append(f"""  <Impacto label="{b["label"]}" anclaKey="{k}" saleExpr={{{sale}}} color="{col}" size={{{size}}}/>""")

    return f"""import React from "react";
import {{ useCurrentFrame, interpolate, Easing }} from "remotion";
import T from "./t.json";
import {{ FPS }} from "./Camera";

interface IP {{label:string;anclaKey:string;saleExpr:number;color:string;size:number}}
const Impacto: React.FC<IP> = ({{label,anclaKey,saleExpr,color,size}}) => {{
  const frame = useCurrentFrame();
  const anclaF = Math.round((T as any)[anclaKey]*FPS);
  const saleF  = Math.round(saleExpr*FPS);
  // entrada: scale 0→1 con back (overshoot), 30 frames
  const sc = interpolate(frame,[anclaF,anclaF+30],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.back)}});
  // fade in rapido
  const fadeIn = interpolate(frame,[anclaF,anclaF+10],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.quad)}});
  // salida: se achica + fade
  const scOut  = interpolate(frame,[saleF,saleF+16],[1,0.7],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.in(Easing.quad)}});
  const fadeOut = 1 - interpolate(frame,[saleF,saleF+16],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.in(Easing.cubic)}});
  if (sc <= 0 || fadeOut <= 0) return null;
  const finalSc = sc * scOut;
  return (
    <g opacity={{fadeIn * fadeOut}}>
      <text x={{960}} y={{760}} fontSize={{size}} fontWeight="900"
        fontFamily="'Arial Black',sans-serif" fill={{color}} textAnchor="middle"
        transform={{`scale(${{finalSc}}) translate(${{(1/finalSc-1)*960}},${{(1/finalSc-1)*760}})`}}
      >{{label}}</text>
    </g>
  );
}};

interface WP {{frame:number}}
export const Mundo: React.FC<WP> = ({{frame}}) => (
  <g>
{chr(10).join(items_code)}
  </g>
);
"""



def _world_noir_detective(beats: list, t_json: dict) -> str:
    """Estilo 35 — Noir de Detective: B&W, foco cenital, pizarrón con evidencias."""
    keys = []
    for b in beats:
        k = re.sub(r'[^a-z0-9]', '_', b["label"].lower())
        k = re.sub(r'_+', '_', k).strip('_') or "beat"
        if k and k[0].isdigit(): k = f"b_{k}"
        keys.append(k)

    n = len(beats)
    # Posiciones en el pizarrón: distribuidas verticalmente
    YS = [300, 500, 680, 820, 950]
    items_code = []
    for i, (b, k) in enumerate(zip(beats, keys)):
        y = YS[i % len(YS)]
        if i + 1 < n:
            nk = keys[i+1]
            sale = f'(T as any)["{nk}"] - 0.1'
        else:
            sale = 'T.fin'
        # Número de evidencia
        num = i + 1
        items_code.append(f"""  <Evidencia num={{{num}}} label="{b["label"]}" anclaKey="{k}" saleKey={{{sale}}} y={{{y}}} />""")

    return f"""import React from "react";
import {{ useCurrentFrame, interpolate, Easing }} from "remotion";
import T from "./t.json";
import {{ FPS }} from "./Camera";

const Evidencia: React.FC<{{num:number;label:string;anclaKey:string;saleKey:number;y:number}}> = ({{num,label,anclaKey,saleKey,y}}) => {{
  const frame = useCurrentFrame();
  const anclaF = Math.round((T as any)[anclaKey]*FPS);
  const saleF  = Math.round(saleKey*FPS);
  // entrada: slide desde izquierda (-500 → 0) + fade, 28 frames
  const slideX = interpolate(frame,[anclaF,anclaF+28],[-500,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.cubic)}});
  const fadeIn  = interpolate(frame,[anclaF,anclaF+12],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.quad)}});
  // salida: slide hacia derecha + fade, 18 frames
  const slideOut = interpolate(frame,[saleF,saleF+18],[0,300],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.in(Easing.cubic)}});
  const fadeOut  = 1 - interpolate(frame,[saleF,saleF+18],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.in(Easing.quad)}});
  if (fadeIn <= 0 || fadeOut <= 0) return null;
  const tx = slideX + slideOut;
  // línea: se dibuja con aceleración inOut, 30 frames
  const lw = interpolate(frame,[anclaF+6,anclaF+36],[0,1500],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.inOut(Easing.quad)}});
  return (
    <g opacity={{fadeIn * fadeOut}} transform={{`translate(${{tx}},0)`}}>
      {{/* círculo numerado */}}
      <circle cx={{200}} cy={{y}} r={{28}} fill="none" stroke="#e8d5b0" strokeWidth={{2}}/>
      <text x={{200}} y={{y+8}} fontSize={{22}} fill="#e8d5b0" textAnchor="middle"
        fontFamily="'Courier New',monospace" fontWeight="bold">{{String(num).padStart(2,"0")}}</text>
      {{/* label */}}
      <text x={{256}} y={{y+10}} fontSize={{100}} fill="#f0e6cc" textAnchor="start"
        fontFamily="'Courier New',monospace" fontWeight="bold" letterSpacing="0.06em">
        {{label}}
      </text>
    </g>
  );
  // línea sale separada para que no se mueva con el texto
  return (
    <g opacity={{fadeIn * fadeOut}}>
      <g transform={{`translate(${{tx}},0)`}}>
        <circle cx={{200}} cy={{y}} r={{28}} fill="none" stroke="#e8d5b0" strokeWidth={{2}}/>
        <text x={{200}} y={{y+8}} fontSize={{22}} fill="#e8d5b0" textAnchor="middle"
          fontFamily="'Courier New',monospace" fontWeight="bold">{{String(num).padStart(2,"0")}}</text>
        <text x={{256}} y={{y+10}} fontSize={{100}} fill="#f0e6cc" textAnchor="start"
          fontFamily="'Courier New',monospace" fontWeight="bold" letterSpacing="0.06em">
          {{label}}
        </text>
      </g>
      <line x1={{220}} y1={{y+2}} x2={{220+lw}} y2={{y+2}} stroke="#c8b89a" strokeWidth={{1.5}} strokeDasharray="8 5" opacity={{fadeIn*fadeOut}}/>
      <line x1={{256}} y1={{y+20}} x2={{256 + label.length*62}} y2={{y+20}} stroke="#c0392b" strokeWidth={{3}} opacity={{Math.min(fadeIn,interpolate(frame,[anclaF+20,anclaF+36],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}}))*fadeOut}}/>
    </g>
  );
}};

interface WP {{frame:number}}
export const Mundo: React.FC<WP> = ({{frame}}) => (
  <g>
    {{/* fondo pizarrón oscuro con viñeta */}}
    <rect x={{0}} y={{0}} width={{1920}} height={{1080}} fill="rgba(8,8,12,0.55)"/>
    <radialGradient id="vig" cx="50%" cy="50%" r="70%">
      <stop offset="0%" stopColor="transparent"/>
      <stop offset="100%" stopColor="rgba(0,0,0,0.75)"/>
    </radialGradient>
    <rect x={{0}} y={{0}} width={{1920}} height={{1080}} fill="url(#vig)"/>

{chr(10).join(items_code)}
  </g>
);
"""



def _world_three_globo(beats: list, t_json: dict) -> str:
    """Estilo Three.js — globo 3D con rutas y marcadores por beat."""
    keys = []
    for b in beats:
        k = re.sub(r'[^a-z0-9]', '_', b["label"].lower())
        k = re.sub(r'_+', '_', k).strip('_') or "beat"
        if k and k[0].isdigit(): k = f"b_{k}"
        keys.append(k)

    n = len(beats)
    # Posiciones distribuidas en el globo (phi=latitud, theta=longitud)
    # Generamos posiciones variadas para que no queden todas juntas
    import math
    positions = []
    for i in range(n):
        phi   = math.pi * (0.25 + 0.5 * i / max(n - 1, 1))   # 45° a 135° (zona ecuatorial visible)
        theta = 2 * math.pi * i / max(n, 1) + 0.3
        positions.append((round(phi, 4), round(theta, 4)))

    markers = []
    for i, (b, k) in enumerate(zip(beats, keys)):
        phi, theta = positions[i]
        if i + 1 < n:
            nk = keys[i+1]
            sale = f'(T as any)["{nk}"] - 0.1'
        else:
            sale = 'T.fin'
        markers.append(f'  <Marcador phi={{{phi}}} theta={{{theta}}} label="{b["label"]}" anclaKey="{k}" saleKey={{{sale}}} idx={{{i}}} />')

    markers_str = "\n".join(markers)

    return f"""import React, {{ useRef }} from "react";
import {{ useCurrentFrame, interpolate, Easing, staticFile }} from "remotion";
import {{ ThreeCanvas }} from "@remotion/three";
import {{ useLoader }} from "@react-three/fiber";
import * as THREE from "three";
import T from "./t.json";
import {{ FPS }} from "./Camera";

// --- Globo rotante con textura Earth ---
const GloboMesh: React.FC<{{frame:number}}> = ({{frame}}) => {{
  const texture = useLoader(THREE.TextureLoader, staticFile("earth.jpg"));
  const rot = (frame / FPS) * 0.18;
  return (
    <group rotation={{[0, rot, 0]}}>
      <mesh>
        <sphereGeometry args={{[2, 64, 64]}} />
        <meshStandardMaterial map={{texture}} roughness={{0.6}} metalness={{0.1}} />
      </mesh>
      {{/* Atmósfera sutil */}}
      <mesh>
        <sphereGeometry args={{[2.06, 32, 32]}} />
        <meshBasicMaterial color="#4488ff" opacity={{0.08}} transparent side={{THREE.BackSide}} />
      </mesh>
    </group>
  );
}};
const Globo: React.FC<{{frame:number}}> = ({{frame}}) => (
  <React.Suspense fallback={{null}}>
    <GloboMesh frame={{frame}} />
  </React.Suspense>
);

// --- Marcador con label ---
const Marcador: React.FC<{{phi:number;theta:number;label:string;anclaKey:string;saleKey:number;idx:number}}> =
  ({{phi, theta, label, anclaKey, saleKey, idx}}) => {{
  const frame = useCurrentFrame();
  const rot = (frame / FPS) * 0.18;
  const anclaF = Math.round((T as any)[anclaKey] * FPS);
  const saleF  = Math.round(saleKey * FPS);
  const p  = interpolate(frame, [anclaF, anclaF+18], [0, 1], {{extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.out(Easing.cubic)}});
  const op = 1 - interpolate(frame, [saleF, saleF+10], [0, 1], {{extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.inOut(Easing.cubic)}});
  if (p <= 0 || op <= 0) return null;
  const thetaRot = theta + rot;
  const x = 2.08 * Math.sin(phi) * Math.cos(thetaRot);
  const y = 2.08 * Math.cos(phi);
  const z = 2.08 * Math.sin(phi) * Math.sin(thetaRot);
  const COLS = ["#38bdf8","#f4d35e","#e63946","#2a9d8f","#f4a261","#c084fc"];
  const col = COLS[idx % COLS.length];
  return (
    <group position={{[x, y, z]}} opacity={{op}}>
      {{/* punto */}}
      <mesh scale={{[p*0.08, p*0.08, p*0.08]}}>
        <sphereGeometry args={{[1, 16, 16]}} />
        <meshBasicMaterial color={{col}} />
      </mesh>
      {{/* halo */}}
      <mesh scale={{[p*0.14+0.02, p*0.14+0.02, p*0.14+0.02]}}>
        <sphereGeometry args={{[1, 16, 16]}} />
        <meshBasicMaterial color={{col}} opacity={{0.25*op}} transparent />
      </mesh>
    </group>
  );
}};

// --- Escena Three.js ---
const Escena: React.FC<{{frame:number}}> = ({{frame}}) => {{
  return (
    <>
      <ambientLight intensity={{0.3}} />
      <directionalLight position={{[5, 3, 5]}} intensity={{2.5}} color="#ffffff" />
      <pointLight position={{[-4, 2, -3]}} intensity={{0.6}} color="#88aaff" />
      <Globo frame={{frame}} />
{markers_str}
    </>
  );
}};

// --- Labels 2D en SVG (superpuestos al canvas) ---
const Labels2D: React.FC<{{frame:number}}> = ({{frame}}) => {{
  const rot = (frame / FPS) * 0.18;
  const labels = [
{chr(10).join(f'    {{ phi: {positions[i][0]}, theta: {positions[i][1]}, label: "{beats[i]["label"]}", anclaKey: "{keys[i]}", idx: {i} }},' for i in range(n))}
  ];
  return (
    <svg width="1920" height="1080" style={{{{position:"absolute",inset:0,pointerEvents:"none"}}}}>
      {{labels.map((m, i) => {{
        const anclaF = Math.round((T as any)[m.anclaKey] * FPS);
        const p = interpolate(frame, [anclaF, anclaF+18], [0, 1], {{extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.inOut(Easing.cubic)}});
        if (p <= 0) return null;
        const thetaRot = m.theta + rot;
        const nx = Math.sin(m.phi) * Math.cos(thetaRot);
        const ny = Math.cos(m.phi);
        const nz = Math.sin(m.phi) * Math.sin(thetaRot);
        // Proyección simple desde cámara en z=6
        const camZ = 6;
        const scale = camZ / (camZ - nz * 2.08);
        const sx = 960 + nx * 2.08 * scale * 180;
        const sy = 540 - ny * 2.08 * scale * 180;
        if (nz < -0.1) return null; // detrás del globo
        const COLS = ["#38bdf8","#f4d35e","#e63946","#2a9d8f","#f4a261","#c084fc"];
        const col = COLS[m.idx % COLS.length];
        return (
          <g key={{i}} opacity={{p}}>
            <line x1={{sx}} y1={{sy-6}} x2={{sx}} y2={{sy-30}} stroke={{col}} strokeWidth={{1.5}} opacity={{0.7}}/>
            <text x={{sx}} y={{sy-38}} fontSize={{52}} fontWeight="800"
              fontFamily="'Arial Black',sans-serif" fill={{col}} textAnchor="middle"
              style={{{{filter:`drop-shadow(0 2px 8px ${{col}}88)`}}}}>
              {{m.label}}
            </text>
          </g>
        );
      }})}}
    </svg>
  );
}};

interface WP {{ frame: number }}
export const Mundo: React.FC<WP> = ({{ frame }}) => (
  <>
    <ThreeCanvas
      style={{{{ position: "absolute", inset: 0 }}}}
      width={{1920}} height={{1080}}
      camera={{{{ position: [0, 0, 6], fov: 42 }}}}
    >
      <Escena frame={{frame}} />
    </ThreeCanvas>
    <Labels2D frame={{frame}} />
  </>
);
"""


def generar_world_tsx(beats_timing: list, duracion: float, seg_label: str, estilo_forzado: str = None) -> str:
    """Elige el mejor estilo Atlas según el contenido y genera World.tsx."""
    estilo = estilo_forzado if estilo_forzado else _detectar_estilo(beats_timing)
    t_json = {b["label"]: b["t_in"] for b in beats_timing}
    if estilo == "mapa_transporte":
        return _world_mapa_transporte(beats_timing, t_json)
    elif estilo == "tipo_cinetica":
        return _world_tipo_cinetica(beats_timing, t_json)
    elif estilo == "noir_detective":
        return _world_noir_detective(beats_timing, t_json)
    elif estilo == "three_globo":
        return _world_three_globo(beats_timing, t_json)
    else:
        return _world_post_its(beats_timing, t_json)


COMPOSITION_TSX = '''\
import React from "react";
import { AbsoluteFill, useCurrentFrame, staticFile, Video } from "remotion";
import { kenBurns, handheld, FPS, DURACION } from "./Camera";
import { Mundo } from "./World";

export const SegComp: React.FC = () => {
  const frame = useCurrentFrame();
  const kb = kenBurns(frame);
  const hh = handheld(frame);

  const transform = [
    `scale(${kb.scale.toFixed(4)})`,
    `translate(${(kb.tx + hh.dx).toFixed(2)}px, ${(kb.ty + hh.dy).toFixed(2)}px)`,
    `rotate(${hh.rot.toFixed(3)}deg)`,
  ].join(" ");

  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      <div style={{
        position: "absolute", inset: 0,
        transformOrigin: "center center",
        transform,
        willChange: "transform",
      }}>
        <Video
          src={staticFile("fondo.mp4")}
          style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
          muted
          loop
        />
      </div>
      {/* Overlay oscuro sobre el fondo */}
      <div style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.52)", pointerEvents: "none" }} />
      <svg
        width={1920} height={1080}
        viewBox="0 0 1920 1080"
        style={{ position: "absolute", inset: 0 }}
      >
        <Mundo frame={frame} />
      </svg>
      <div style={{
        position: "absolute", inset: 0, pointerEvents: "none",
        background: "radial-gradient(ellipse 85% 75% at 50% 50%, transparent 40%, rgba(0,0,0,0.65) 100%)",
      }} />

    </AbsoluteFill>
  );
};
'''


COMPOSITION_THREE_TSX = '''\
import React from "react";
import { AbsoluteFill, useCurrentFrame, staticFile, Video } from "remotion";
import { kenBurns, handheld, FPS, DURACION } from "./Camera";
import { Mundo } from "./World";

export const SegComp: React.FC = () => {
  const frame = useCurrentFrame();
  const kb = kenBurns(frame);
  const hh = handheld(frame);

  const transform = [
    `scale(${kb.scale.toFixed(4)})`,
    `translate(${(kb.tx + hh.dx).toFixed(2)}px, ${(kb.ty + hh.dy).toFixed(2)}px)`,
    `rotate(${hh.rot.toFixed(3)}deg)`,
  ].join(" ");

  return (
    <AbsoluteFill style={{ background: "#000", overflow: "hidden" }}>
      {/* fondo con Ken Burns */}
      <div style={{
        position: "absolute", inset: 0,
        transformOrigin: "center center",
        transform,
        willChange: "transform",
      }}>
        <Video
          src={staticFile("fondo.mp4")}
          style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
          muted
          loop
        />
      </div>
      {/* Overlay oscuro sobre el fondo */}
      <div style={{ position: "absolute", inset: 0, background: "rgba(0,0,0,0.52)", pointerEvents: "none" }} />
      {/* ThreeCanvas y labels 2D van directo como HTML, sin SVG wrapper */}
      <Mundo frame={frame} />
      <div style={{
        position: "absolute", inset: 0, pointerEvents: "none",
        background: "radial-gradient(ellipse 85% 75% at 50% 50%, transparent 40%, rgba(0,0,0,0.35) 100%)",
      }} />
    </AbsoluteFill>
  );
};
'''

ROOT_TSX = '''\
import React from "react";
import { Composition } from "remotion";
import { SegComp } from "./Composition";
import { DURACION, FPS } from "./Camera";

export const RemotionRoot: React.FC = () => (
  <Composition
    id="SegComp"
    component={SegComp}
    durationInFrames={DURACION}
    fps={FPS}
    width={1920}
    height={1080}
  />
);
'''

INDEX_TS = '''\
import { registerRoot } from "remotion";
import { RemotionRoot } from "./Root";
registerRoot(RemotionRoot);
'''

TSCONFIG = '''{
  "compilerOptions": {
    "lib": ["dom", "es6"],
    "jsx": "react",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  }
}
'''

PACKAGE_JSON = '''{
  "name": "plano-animado",
  "version": "1.0.0",
  "scripts": {
    "render": "npx remotion render src/index.ts SegComp out/seg.mp4 --muted --video-bitrate=14M"
  },
  "dependencies": {
    "@remotion/bundler": "^4.0.287",
    "@remotion/cli": "^4.0.287",
    "@remotion/renderer": "^4.0.287",
    "@remotion/three": "^4.0.287",
    "@react-three/fiber": "^8.0.0",
    "three": "^0.160.0",
    "@types/three": "^0.160.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "remotion": "^4.0.287"
  },
  "devDependencies": {
    "@types/react": "^18.0.0",
    "typescript": "^5.0.0"
  },
  "allowScripts": {
    "esbuild@0.25.0": true
  }
}
'''

PIEZAS_TSX = '''\
/**
 * Piezas.tsx — componentes para plano_animado genérico.
 * REGLA: TextoGrande siempre en zona inferior (y >= 680) — no tapa texto de arriba.
 */
import React from "react";
import { interpolate, useCurrentFrame, Easing } from "remotion";
import { FPS } from "./Camera";

function easeOut(t: number) { return 1 - Math.pow(1 - t, 3); }

function entrada(frame: number, anclaF: number, dur = 18) {
  return easeOut(Math.min(1, Math.max(0, (frame - anclaF) / dur)));
}
function salida(frame: number, saleF: number, dur = 12) {
  return 1 - easeOut(Math.min(1, Math.max(0, (frame - saleF) / dur)));
}
function vida(frame: number, anclaF: number, saleF: number) {
  if (frame < anclaF) return 0;
  if (frame > saleF + 12) return 0;
  return Math.min(entrada(frame, anclaF), salida(frame, saleF));
}

interface TextoProps {
  id: string; text: string;
  x: number; y: number; size: number;
  color?: string;
  ancla: number; sale: number;
}
export const TextoGrande: React.FC<TextoProps> = ({ id, text, x, y, size, color = "#ffffff", ancla, sale }) => {
  const frame = useCurrentFrame();
  const anclaF = Math.round(ancla * FPS);
  const saleF  = Math.round(sale  * FPS);
  const p = vida(frame, anclaF, saleF);
  if (p <= 0) return null;

  const slideY    = interpolate(frame, [anclaF, anclaF+28], [size*1.2, 0],  { extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.out(Easing.cubic) });
  const sc        = interpolate(frame, [anclaF, anclaF+28], [0.75, 1],     { extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.out(Easing.back) });
  const slideYout = interpolate(frame, [saleF, saleF+16], [0, -size*0.8], { extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.in(Easing.cubic) });
  const fadeOut   = 1 - interpolate(frame, [saleF, saleF+16], [0, 1],     { extrapolateLeft:"clamp", extrapolateRight:"clamp", easing: Easing.in(Easing.quad) });
  const finalY    = y + slideY + slideYout;
  const wipe = Math.min(1, (frame - anclaF) / 20);
  const clipW = wipe * text.length * size * 0.62;

  const padX = size * 0.35;
  const padY = size * 0.22;
  const bgW  = text.length * size * 0.62 + padX * 2;
  const bgH  = size * 1.1 + padY * 2;
  const bgX  = x - bgW / 2;
  const bgY  = finalY - size - padY;

  return (
    <g opacity={p * fadeOut} transform={`scale(${sc}) translate(${(1/sc - 1) * x},${(1/sc - 1) * finalY})`}>
      <defs>
        <clipPath id={`clip_${id}`}>
          <rect x={bgX} y={bgY} width={clipW + padX} height={bgH} />
        </clipPath>
      </defs>
      <rect x={bgX} y={bgY} width={bgW} height={bgH} rx={size * 0.1}
        fill="rgba(0,0,0,0.78)" />
      <rect x={bgX} y={bgY} width={bgW} height={bgH} rx={size * 0.1}
        fill="none" stroke="rgba(255,255,255,0.35)" strokeWidth={2} />
      <text x={x} y={finalY} fontSize={size} fontWeight="700"
        fontFamily="\'Courier New\', monospace"
        fill={color} textAnchor="middle"
        clipPath={`url(#clip_${id})`}>{text}</text>
    </g>
  );
};

interface PuntoProps {
  x: number; y: number; label: string; sublabel?: string;
  ancla: number; sale: number; color?: string;
}
export const Punto: React.FC<PuntoProps> = ({ x, y, label, sublabel, ancla, sale, color = "#ffffff" }) => {
  const frame = useCurrentFrame();
  const anclaF = Math.round(ancla * FPS);
  const saleF  = Math.round(sale  * FPS);
  const p = vida(frame, anclaF, saleF);
  if (p <= 0) return null;

  const sc = frame < anclaF + 8
    ? interpolate(frame, [anclaF, anclaF + 8], [2.2, 1.0], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.back) })
    : 1.0;
  const R = 22; const haloR = R * 1.9; const labelFS = 36;
  const labelW = label.length * labelFS * 0.62 + 28;

  return (
    <g opacity={p} transform={`translate(${x}, ${y}) scale(${sc})`}>
      <circle r={haloR} fill="none" stroke={color} strokeWidth={5} opacity={0.35} />
      <circle r={R} fill={color} opacity={0.92} />
      <circle r={R * 0.38} fill="#fff" />
      <rect x={R + 16} y={-labelFS * 0.72} width={labelW} height={labelFS * 1.25}
        fill="rgba(0,0,0,0.82)" rx={8} />
      <text x={R + 30} y={labelFS * 0.28} fontSize={labelFS} fontWeight="700" fill={color}
        fontFamily="\'Courier New\', monospace" letterSpacing="1">{label}</text>
      {sublabel && (
        <text x={R + 30} y={labelFS * 1.1} fontSize={labelFS * 0.7} fill="rgba(255,255,255,0.75)"
          fontFamily="\'Courier New\', monospace">{sublabel}</text>
      )}
    </g>
  );
};

interface LineaProps {
  x1: number; y1: number; x2: number; y2: number;
  ancla: number; sale: number; color?: string;
}
export const LineaConexion: React.FC<LineaProps> = ({ x1, y1, x2, y2, ancla, sale, color = "#ffffff" }) => {
  const frame = useCurrentFrame();
  const anclaF = Math.round(ancla * FPS);
  const saleF  = Math.round(sale  * FPS);
  const p = vida(frame, anclaF, saleF);
  if (p <= 0) return null;

  const progreso = Math.min(1, (frame - anclaF) / 25);
  const mx = x1 + (x2 - x1) * progreso;
  const my = y1 + (y2 - y1) * progreso;

  return (
    <g opacity={p * 0.85}>
      <line x1={x1} y1={y1} x2={mx} y2={my}
        stroke="rgba(0,0,0,0.5)" strokeWidth={9} strokeLinecap="round" />
      <line x1={x1} y1={y1} x2={mx} y2={my}
        stroke={color} strokeWidth={5} strokeDasharray="18 8" strokeLinecap="round" />
      {progreso > 0.05 && <circle cx={mx} cy={my} r={10} fill={color} opacity={0.95} />}
    </g>
  );
};
'''


def setup_remotion_project(remotion_dir: pathlib.Path, fondo_jpg: pathlib.Path,
                            beats_timing: list, duracion: float, seg_label: str,
                            estilo_forzado: str = None, usa_video_fondo: bool = False):
    """Crea o sobreescribe el proyecto Remotion en remotion_dir."""
    src = remotion_dir / "src"
    pub = remotion_dir / "public"
    out = remotion_dir / "out"
    for d in [src, pub, out]:
        d.mkdir(parents=True, exist_ok=True)

    # Fondo — solo copiar si no existe ya (para no pisar el fondo elegido manualmente)
    if not (pub / "fondo.jpg").exists():
        shutil.copy2(fondo_jpg, pub / "fondo.jpg")

    # Textura Earth para three_globo — descargar y copiar si aplica
    if estilo_forzado == "three_globo":
        earth_dst = pub / "earth.jpg"
        if not earth_dst.exists():
            # Buscar en assets/ del proyecto primero
            assets_earth = pathlib.Path(__file__).parent / "assets" / "earth.jpg"
            if assets_earth.exists():
                shutil.copy2(assets_earth, earth_dst)
            else:
                # Descargar textura NASA/three.js (580 KB, libre)
                import urllib.request
                url = "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/textures/land_ocean_ice_cloud_2048.jpg"
                try:
                    print("  🌍 Descargando textura earth.jpg...")
                    urllib.request.urlretrieve(url, earth_dst)
                    # Guardar copia en assets/ para proximos segs
                    assets_earth.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(earth_dst, assets_earth)
                    print(f"  🌍 earth.jpg descargada ({earth_dst.stat().st_size//1024}KB)")
                except Exception as e:
                    print(f"  ⛔ No se pudo descargar earth.jpg: {e}")

    # package.json — solo si no existe (para no regenerar node_modules)
    pkg = remotion_dir / "package.json"
    if not pkg.exists():
        pkg.write_text(PACKAGE_JSON)

    # tsconfig.json
    (remotion_dir / "tsconfig.json").write_text(TSCONFIG)

    # t.json
    t_data = generar_t_json(beats_timing, duracion)
    (src / "t.json").write_text(json.dumps(t_data, indent=2))

    # Camera.tsx
    (src / "Camera.tsx").write_text(generar_camera_tsx(beats_timing, duracion))

    # Piezas.tsx (componentes reutilizables)
    (src / "Piezas.tsx").write_text(PIEZAS_TSX)

    # World.tsx
    (src / "World.tsx").write_text(generar_world_tsx(beats_timing, duracion, seg_label, estilo_forzado=estilo_forzado))

    # Composition.tsx — three_globo usa versión sin SVG wrapper
    comp_content = COMPOSITION_THREE_TSX if estilo_forzado == "three_globo" else COMPOSITION_TSX
    # Inyectar bandera de video fondo

    (src / "Composition.tsx").write_text(comp_content)

    # Root.tsx
    (src / "Root.tsx").write_text(ROOT_TSX)

    # index.ts
    (src / "index.ts").write_text(INDEX_TS)


def npm_install_si_falta(remotion_dir: pathlib.Path):
    nm = remotion_dir / "node_modules"
    if not nm.exists():
        print(f"  📦 npm install en {remotion_dir.name}...")
        subprocess.run(["npm", "install", "--legacy-peer-deps"], cwd=remotion_dir, check=False)


def render_clip(remotion_dir: pathlib.Path, out_name: str) -> pathlib.Path:
    out_path = remotion_dir / "out" / out_name
    out_path.parent.mkdir(exist_ok=True)
    print(f"  🎬 Renderizando → {out_path.name}...")
    subprocess.run([
        "npx", "remotion", "render", "src/index.ts", "SegComp",
        str(out_path), "--muted", "--video-bitrate=14M", "--timeout=60000",
        "--log=error",
    ], cwd=remotion_dir, check=True)
    return out_path


def buscar_fondo(seg_id: int, carpeta: pathlib.Path) -> pathlib.Path | None:
    """
    Fondo para el clip animado: SIEMPRE desde assets/fondos-animado/ (veo-folder-1/fondos).
    NUNCA frames de clips YT.
    """
    if FONDOS_DIR.exists():
        fondos = sorted(FONDOS_DIR.glob("*.jpeg")) + sorted(FONDOS_DIR.glob("*.jpg")) + sorted(FONDOS_DIR.glob("*.png"))
        if fondos:
            # Seed por seg_id para que sea reproducible pero varíe entre segs
            fondo = fondos[seg_id % len(fondos)]
            print(f"  🖼  Fondo: {fondo.name}")
            return fondo
    return None


SFX_ASSETS = pathlib.Path(__file__).parent / "assets" / "sfx"

SFX_MAP = {
    "noir_detective":  ("sfx_whoosh.mp3", 0.22),
    "post_its":        ("sfx_pop.mp3",    0.25),
    "tipo_cinetica":   ("sfx_impact.mp3", 0.22),
    "mapa_transporte": ("sfx_tick.mp3",   0.20),
}


def mezclar_sfx(mp4_path: pathlib.Path, beats_timing: list,
                estilo: str, duracion: float) -> pathlib.Path:
    """
    Mezcla SFX en el MP4 silencioso usando ffmpeg.
    Genera una pista de audio con un sonido por beat y la embebe en el video.
    Devuelve la misma ruta (sobrescribe el archivo).
    """
    sfx_file, sfx_vol = SFX_MAP.get(estilo, ("sfx_pop.mp3", 0.60))
    sfx_src = SFX_ASSETS / sfx_file
    if not sfx_src.exists():
        print(f"  ⚠ SFX {sfx_file} no encontrado en assets/sfx/ — omitiendo audio")
        return mp4_path

    # Construir filtro: adelay por beat, amix de todas las pistas
    # La duración del video en ms para el silencio base
    dur_ms = int(duracion * 1000)
    # Crear lista de inputs y filtros
    inputs_args = ["-i", str(mp4_path)]
    for _ in beats_timing:
        inputs_args += ["-i", str(sfx_src)]

    n_sfx = len(beats_timing)
    filter_parts = []
    for idx, bt in enumerate(beats_timing):
        delay_ms = int(bt["t_in"] * 1000)
        # adelay en ambos canales (stereo)
        filter_parts.append(
            f"[{idx+1}:a]volume={sfx_vol},adelay={delay_ms}|{delay_ms}[s{idx}]"
        )

    mix_inputs = "".join(f"[s{i}]" for i in range(n_sfx))
    filter_parts.append(
        f"{mix_inputs}amix=inputs={n_sfx}:duration=longest:normalize=0[aout]"
    )
    filter_complex = ";".join(filter_parts)

    tmp = mp4_path.with_suffix(".sfx_tmp.mp4")
    cmd = [
        "ffmpeg", "-y",
        *inputs_args,
        "-filter_complex", filter_complex,
        "-map", "0:v",
        "-map", "[aout]",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(duracion),
        str(tmp),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"  ⚠ ffmpeg SFX error: {result.stderr[-200:]}")
        return mp4_path  # devolver original sin audio en caso de error
    tmp.replace(mp4_path)
    print(f"  🔊 SFX mezclados: {n_sfx} beats ({sfx_file})")
    return mp4_path



def main():
    parser = argparse.ArgumentParser(description="Genera clips plano_animado desde timeline.json")
    parser.add_argument("carpeta", help="Carpeta del personaje (ej: riqueza/maria_gabriela_chavez/)")
    parser.add_argument("--segs", help="Segmentos a procesar (ej: 2,7,13). Por defecto: todos")
    parser.add_argument("--force", action="store_true", help="Re-renderizar aunque ya exista el clip")
    parser.add_argument("--style", default=None, help="Forzar estilo: mapa_transporte|tipo_cinetica|noir_detective|post_its")
    args = parser.parse_args()

    base = pathlib.Path("/Users/anyelocuesta/Downloads/Canales")
    carpeta = base / args.carpeta.rstrip("/")
    tl_path = carpeta / "05-montaje" / "timeline.json"

    if not tl_path.exists():
        print(f"❌ No existe: {tl_path}")
        sys.exit(1)

    tl = json.loads(tl_path.read_text())
    segs = tl.get("visual_timeline", [])

    # Filtrar plano_animado
    pa_segs = [s for s in segs if s.get("type") == "plano_animado"]
    if not pa_segs:
        print("⚠ No hay segmentos plano_animado en el timeline.")
        sys.exit(0)

    # Filtro por --segs
    if args.segs:
        ids_filter = {int(x) for x in args.segs.split(",")}
        pa_segs = [s for s in pa_segs if s.get("segment_id") in ids_filter]

    print(f"📋 {len(pa_segs)} segmentos plano_animado a procesar en {carpeta.name}")

    actualizados = 0
    for seg in pa_segs:
        seg_id  = seg.get("segment_id")
        beats    = seg.get("animation_beats", [])
        # duration ya incluye los 2.5s de hold — si no, agregar aquí
        _dur_raw = seg.get("duration", seg.get("end_seconds", 8) - seg.get("start_seconds", 0))
        duracion = _dur_raw if _dur_raw >= 6 else _dur_raw + 2.5

        if not beats:
            print(f"  ⚠ seg{seg_id:02d}: sin animation_beats — saltando")
            continue

        remotion_dir = carpeta / "_trabajo" / f"seg{seg_id:02d}" / "remotion"
        out_name     = f"seg{seg_id:02d}.mp4"
        out_path     = remotion_dir / "out" / out_name

        if out_path.exists() and not args.force:
            print(f"  ✓ seg{seg_id:02d}: ya existe {out_name} — usar --force para re-renderizar")
            # Asegurar clip_path actualizado
            seg["clip_path"] = str(out_path)
            seg["seg_id"] = f"seg{seg_id:02d}"
            actualizados += 1
            continue

        print(f"\n  ── seg{seg_id:02d} ({duracion}s) beats: {beats}")

        # Fondo: primero buscar imagen de flow en 03-imagenes/ (misma posición en timeline),
        # si no hay, usar fondos-animado/ rotando por seg_id.
        # Con --force siempre reemplazar.
        pub_fondo = remotion_dir / "public" / "fondo.jpg"
        fondo_jpg = carpeta / "_trabajo" / f"seg{seg_id:02d}" / "fondo.jpg"
        fondo_jpg.parent.mkdir(parents=True, exist_ok=True)

        if args.force or not pub_fondo.exists():
            imagenes_dir = carpeta / "03-imagenes"
            fondo_src = None
            if imagenes_dir.exists():
                imgs = sorted(imagenes_dir.glob("*.jpg")) + sorted(imagenes_dir.glob("*.jpeg")) + sorted(imagenes_dir.glob("*.png"))
                if imgs:
                    fondo_src = imgs[seg_id % len(imgs)]
            if fondo_src is None:
                fondo_src = buscar_fondo(seg_id, carpeta)
            if fondo_src:
                pub_fondo.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(fondo_src, pub_fondo)
                print(f"  🖼  Fondo: {fondo_src.name}")
            else:
                print(f"  ⛔ seg{seg_id:02d}: fondo no encontrado")
                continue
        else:
            print(f"  🖼  Fondo: fondo.jpg (ya existe)")
        
        usa_video_fondo = False
        # Limpiar video de fondo si existe
        pub_video = remotion_dir / "public" / "fondo.mp4"
        if pub_video.exists(): pub_video.unlink()

        # Distribuir tiempos de beats
        # Buscar SRT del personaje para sincronización de beats
        srt_path = next(carpeta.glob("*.srt"), None)
        seg_start_abs = seg.get("start_seconds", 0)
        # beats puede ser lista de strings o de dicts {"label","t_in"}
        beat_labels  = [b["label"] if isinstance(b, dict) else b for b in beats]
        beats_timing = distribuir_tiempos(beat_labels, duracion,
                                          seg_start=seg_start_abs, srt_path=srt_path)
        print(f"  ⏱  Tiempos: {[(b['label'], b['t_in']) for b in beats_timing]}")

        # Crear proyecto Remotion
        estilo_detectado = getattr(args, "style", None) or _detectar_estilo(beats_timing)
        setup_remotion_project(remotion_dir, fondo_jpg, beats_timing, duracion, f"seg{seg_id:02d}",
                               estilo_forzado=getattr(args, "style", None),
                               usa_video_fondo=usa_video_fondo)

        # Copiar fondo.mp4 al public/ DESPUÉS de setup (setup puede recrear public/)
        # Fondo video: usar versión ligera (3.7 MB, carga rápido en Remotion)
        _fondo_light = pathlib.Path(__file__).parent / "assets" / "fondo_animado_light.mp4"
        _pub_video   = remotion_dir / "public" / "fondo.mp4"
        if _fondo_light.exists() and (args.force or not _pub_video.exists()):
            shutil.copy2(_fondo_light, _pub_video)
            print(f"  🎬 Fondo video: fondo_animado_light.mp4")
        elif _pub_video.exists():
            print(f"  🎬 Fondo video: fondo.mp4 (ya existe)")

        # npm install si falta
        npm_install_si_falta(remotion_dir)

        # Renderizar
        try:
            rendered = render_clip(remotion_dir, out_name)
            # Mezclar SFX en post-proceso con ffmpeg
            rendered = mezclar_sfx(rendered, beats_timing, estilo_detectado, duracion)
            size_mb = rendered.stat().st_size / 1_048_576
            print(f"  ✅ seg{seg_id:02d}: {rendered.name} ({size_mb:.1f} MB)")

            seg["clip_path"] = str(rendered)
            seg["seg_id"] = f"seg{seg_id:02d}"
            actualizados += 1
        except subprocess.CalledProcessError as e:
            print(f"  ❌ seg{seg_id:02d}: error al renderizar")

    # Guardar timeline actualizado
    if actualizados > 0:
        tl_path.write_text(json.dumps(tl, indent=2, ensure_ascii=False))
        print(f"\n✅ timeline.json actualizado ({actualizados} clip_path escritos)")

    print(f"\n🎬 Listo. {actualizados}/{len(pa_segs)} clips procesados.")


if __name__ == "__main__":
    main()

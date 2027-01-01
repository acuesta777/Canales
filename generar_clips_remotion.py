#!/usr/bin/env python3
"""
generar_clips_remotion.py — Genera clips de plano_animado post-aprobación del timeline.

Flujo por segmento aprobado:
  1. Si atlas_id en STYLES_NEED_BG → genera imagen de fondo con AI33 Pro v3
  2. Genera TSX en <carpeta>/<seg_id>/remotion/Composition.tsx usando prompt del Atlas
  3. Copia imagen (si aplica) a public/bg_<seg_id>.jpg
  4. Renderiza con npx remotion render → 03-imagenes/plano_animado_<seg_id>.mp4

Uso:
    python3 generar_clips_remotion.py <carpeta_personaje> [--seg N] [--workers N]

Env: SCRATCHPAD — trabaja en scratchpad, NO toca pipeline hasta integración.
"""

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agencias import url_de_agencia, archivo_de_agencia
import sys, os, json, time, subprocess, shutil, urllib.request, tempfile, argparse, zlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── Estilos que necesitan imagen de fondo AI33 ────────────────────────────────
STYLES_NEED_BG = set()   # #07 ya no usa fondo pagado: el mapa se dibuja entero en código
# Estilos que necesitan FOTO REAL del protagonista (carpeta fotos_protagonista/), no imagen AI
STYLES_NEED_PHOTO = {"#26"}
TEMPLATES_DIR = Path(__file__).resolve().parent / "atlas_templates"
PLANO_TIPOS_NEED_BG = {"pregunta"}

# Prompt de fondo por estilo + datos del segmento
def build_bg_prompt(seg):
    atlas_id   = seg.get("atlas_id", "")
    covers     = seg.get("covers_text", "")
    origen     = seg.get("traslado_origen", "")
    destino    = seg.get("traslado_destino", "")
    stat       = seg.get("stat_display", "")
    location   = seg.get("propiedad_location", "")

    if atlas_id == "#07":  # Mapa de Transporte
        cities = f"{origen} y {destino}" if origen and destino else covers[:60]
        return (
            f"Vista satelital nocturna desde el espacio mostrando {cities}. "
            "Luces de ciudades brillantes, océano oscuro, nubes sutiles. "
            "Estilo Google Earth de noche, fotorrealista, 4K cinematográfico. Sin texto ni etiquetas."
        )
    if atlas_id == "#08":  # Mapa Topográfico
        lugar = location or covers[:60]
        return (
            f"Vista aérea cinematográfica sobre {lugar}. "
            "Terreno natural con montañas, valles y ríos visto desde el aire. "
            "Luz dorada de amanecer o atardecer, fotorrealista, 4K. Sin texto."
        )
    if atlas_id == "#35":  # Noir Detective
        return (
            f"Escena noir blanco y negro: {covers[:80]}. "
            "Iluminación dura, foco cenital, sombras profundas, atmósfera de los años 40. "
            "Blanco y negro de alto contraste, cinematográfico. Sin texto."
        )
    if seg.get("plano_tipo") == "pregunta":  # Pregunta sobre imagen
        # Usar ia_prompt del segmento directamente — ya fue definido al crear el segmento
        return seg.get("ia_prompt", f"Imagen cinematográfica relacionada con: {covers[:80]}. Fotorrealista, 4K, sin texto.")
    return None

import threading
_SEMILLA = os.urandom(8).hex()
_TURNO = threading.local()


def _turno(seg, carpeta):
    """Qué número de plano de su estilo es este dentro del video."""
    familia = lambda a: {"V01": "V", "V02": "V", "V03": "V"}.get(a, a)
    tl = Path(carpeta) / "05-montaje" / "timeline.json"
    segs = json.loads(tl.read_text())["visual_timeline"] if tl.exists() else []
    ids = [x["segment_id"] for x in sorted(segs, key=lambda x: x["start_seconds"])
           if x.get("type") == "plano_animado" and familia(x.get("atlas_id")) == familia(seg.get("atlas_id"))]
    return ids.index(seg["segment_id"]) if seg["segment_id"] in ids else 0


def _plantilla(nombre):
    """Plantilla del estilo: la original o una de sus variantes de animación (mismo diseño), al azar en cada corrida.
    Las variantes las crea variantes.py en atlas_templates/variantes/<plantilla>/."""
    import random
    global ULTIMA_PLANTILLA
    ULTIMA_PLANTILLA = nombre
    original = TEMPLATES_DIR / nombre
    forzada = os.environ.get("FORZAR_VARIANTE")
    if forzada:
        return Path(forzada).read_text()
    opciones = [original, *sorted((TEMPLATES_DIR / "variantes" / original.stem).glob("v*.tsx"))]
    random.Random(f"{_SEMILLA}{nombre}").shuffle(opciones)   # barajadas distinto en cada corrida
    return opciones[getattr(_TURNO, "k", 0) % len(opciones)].read_text()   # sin repetir dentro del video


# ── Prompts TSX completos del Atlas (un componente listo para render) ─────────
# Cada función recibe el segmento y retorna el TSX completo parametrizado
def build_tsx(seg, bg_filename=None, foto_filename=None, carpeta=None):
    if seg.get("texto_grande"):      # una cosa nombrada sin foto clara: el plano muestra solo esa palabra, en grande
        seg = {**seg, "covers_text": seg["texto_grande"]}
    if seg.get("atlas_id") in ("V04", "V05", "V06"):
        import planos_nuevos
        return planos_nuevos.codigo(seg, max(90, min(300, int(seg.get("duration", 6.0) * 30))),
                                    _frases_cortas(seg.get("covers_text", ""))[0],
                                    seg.get("variante") or carpeta.name)
    if seg.get("atlas_id", "").startswith("V"):
        return _tsx_vidrush(seg, carpeta, max(90, min(360, int(seg.get("duration", 6.0) * 30))))
    atlas_id    = seg.get("atlas_id", "")
    covers      = seg.get("covers_text", "")[:120]
    origen      = seg.get("traslado_origen", "")
    destino     = seg.get("traslado_destino", "")
    stat        = seg.get("stat_display", "")
    duration_f  = max(90, min(300, int(seg.get("duration", 6.0) * 30)))
    seg_id      = seg.get("segment_id", 0)

    # Importaciones base
    bg_import = ""
    bg_element = ""
    if bg_filename:
        bg_import = ', Img, staticFile'
        bg_element = f'''
      {{/* Fondo AI33 */}}
      <Img src={{staticFile("{bg_filename}")}} style={{{{ position:"absolute", top:0, left:0, width:1920, height:1080, objectFit:"cover" }}}} />
      <div style={{{{ position:"absolute", top:0, left:0, width:1920, height:1080, background:"rgba(0,0,20,0.42)" }}}} />'''

    if _re.search(CTA, covers, _re.I):
        atlas_id = seg["atlas_id"] = "#03"
    if atlas_id == "#26":
        return _tsx_diario(seg, foto_filename, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#23":
        return _tsx_manga(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#16":
        return _tsx_acuarela(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#21":
        return _tsx_diorama(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#08":
        return _tsx_topografico(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#18":
        return _tsx_sumie(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#22":
        return _tsx_postits(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#14":
        return _tsx_plano(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#15" and len(_cuaderno_props(seg)["items"]) >= 2:
        return _tsx_cuaderno(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if seg.get("plano_tipo") == "pregunta":
        pregunta = seg.get("pregunta_texto", covers[:60].upper())
        return _tsx_pregunta(pregunta, duration_f, bg_import, bg_element)
    if atlas_id == "#12":
        return _tsx_hilos(seg, carpeta, duration_f)
    if atlas_id == "#19":
        return _tsx_sombras(seg, carpeta, duration_f)
    if atlas_id == "#11":
        return _tsx_flujo(seg, carpeta, duration_f)
    if atlas_id == "#07":
        return _tsx_mapa(seg, carpeta, duration_f)
    if atlas_id == "#10":
        return _tsx_cinetica(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#09":
        return _tsx_editorial(seg, carpeta, duration_f)
    if atlas_id in ("#36", "#37", "#40", "#42", "#01", "#03", "#05", "#13", "#27", "#28", "#31", "#32", "#33", "#17", "#20", "#29", "#30", "#34", "#35"):
        return _tsx_con_foto(seg, carpeta, min(300, max(150, int(seg.get("duration", 6.0) * 30))))
    if atlas_id == "#08":
        return _tsx_mapa_topografico(covers, duration_f, bg_import, bg_element)
    # Fallback: tipografía cinética con el texto del segmento
    return _tsx_tipografia_cinetica(covers[:60], covers, duration_f)


# ── TSX #07 Mapa de Transporte ────────────────────────────────────────────────
def _tsx_mapa_transporte(origen, destino, covers, duration_f, bg_import, bg_element):
    bg_color = "#000" if bg_element else "#f4f1ea"
    station_dark = "#1a1a2e"
    return f'''import {{ AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig, Easing{bg_import} }} from "remotion";

export const FPS = 30;
export const DURACION_F = {duration_f};

const CREAM="#f4f1ea"; const DARK="#1a1a2e";
const LINE_Y="#f4a261"; const LINE_R="#e63946"; const LINE_B="#457b9d";
const GRID="#d4c5b2";

const PTS=[{{x:260,y:480}},{{x:420,y:480}},{{x:560,y:540}},{{x:760,y:440}},{{x:960,y:380}},{{x:1200,y:420}},{{x:1480,y:480}}];
function totalLen(pts){{let l=0;for(let i=1;i<pts.length;i++){{const dx=pts[i].x-pts[i-1].x,dy=pts[i].y-pts[i-1].y;l+=Math.sqrt(dx*dx+dy*dy);}}return l;}}
function ptAt(pts,p){{const tot=totalLen(pts);let t=tot*p;for(let i=1;i<pts.length;i++){{const dx=pts[i].x-pts[i-1].x,dy=pts[i].y-pts[i-1].y,s=Math.sqrt(dx*dx+dy*dy);if(t<=s){{const u=t/s;return{{x:pts[i-1].x+dx*u,y:pts[i-1].y+dy*u}};}}t-=s;}}return pts[pts.length-1];}}
function polyD(pts){{return pts.map((p,i)=>`${{i===0?"M":"L"}} ${{p.x}} ${{p.y}}`).join(" ");}}

export function MetroComp(){{
  const frame=useCurrentFrame();
  const fIn=interpolate(frame,[0,15],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const fOut=interpolate(frame,[{duration_f}-25,{duration_f}],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const lineP=interpolate(frame,[10,Math.floor({duration_f}*0.55)],[0,1],{{easing:Easing.inOut(Easing.cubic),extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const trainP=interpolate(frame,[20,Math.floor({duration_f}*0.88)],[0,1],{{easing:Easing.inOut(Easing.cubic),extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const pathLen=Math.round(totalLen(PTS));
  const trainPos=ptAt(PTS,trainP);
  const angle=(()=>{{const e=0.01,p0=ptAt(PTS,Math.max(0,trainP-e)),p1=ptAt(PTS,Math.min(1,trainP+e));return Math.atan2(p1.y-p0.y,p1.x-p0.x)*180/Math.PI;}})();

  return(
    <AbsoluteFill style={{{{opacity:fIn*fOut,background:"{bg_color}"}}}}>
{bg_element}
      <svg width={{1920}} height={{1080}} style={{{{position:"absolute",top:0,left:0}}}}>
        <defs>
          <radialGradient id="vig" cx="50%" cy="50%" r="70%"><stop offset="60%" stopColor="transparent"/><stop offset="100%" stopColor="rgba(60,40,20,0.4)"/></radialGradient>
          <filter id="gn"><feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="3" stitchTiles="stitch" result="n"/><feColorMatrix type="saturate" values="0" in="n" result="g"/><feBlend in="SourceGraphic" in2="g" mode="multiply" result="b"/><feComposite in="b" in2="SourceGraphic" operator="in"/></filter>
        </defs>
        {"" if bg_element else '<rect width={1920} height={1080} fill="#f4f1ea"/>'}
        <g opacity={{0.07}}>
          {{Array.from({{length:54}}).map((_,i)=><line key={{`v${{i}}`}} x1={{i*36}} y1={{0}} x2={{i*36}} y2={{1080}} stroke="#c5b8a5" strokeWidth={{0.8}}/>)}}
          {{Array.from({{length:30}}).map((_,i)=><line key={{`h${{i}}`}} x1={{0}} y1={{i*36}} x2={{1920}} y2={{i*36}} stroke="#c5b8a5" strokeWidth={{0.8}}/>)}}
        </g>
        {{[300,480,660].map((r,i)=><circle key={{i}} cx={{960}} cy={{540}} r={{r}} fill="none" stroke="#c5b8a5" strokeWidth={{1}} opacity={{0.15}}/>)}}
        <path d={{polyD(PTS)}} fill="none" stroke="#f4f1ea" strokeWidth={{28}} strokeLinejoin="round" strokeLinecap="round"/>
        <path d={{polyD(PTS)}} fill="none" stroke="#f4a261" strokeWidth={{22}} strokeLinejoin="round" strokeLinecap="round"
          strokeDasharray={{`${{pathLen}} ${{pathLen}}`}} strokeDashoffset={{pathLen - pathLen*lineP}}/>
        {{trainP>0.02&&trainP<0.98&&<g transform={{`translate(${{trainPos.x}},${{trainPos.y}}) rotate(${{angle}})`}}>
          <rect x={{-36}} y={{-14}} width={{72}} height={{28}} rx={{14}} fill="rgba(0,0,0,0.2)" transform="translate(3,4)"/>
          <rect x={{-36}} y={{-14}} width={{72}} height={{28}} rx={{14}} fill="#f4a261"/>
          {{[-18,-4,10,24].map(wx=><rect key={{wx}} x={{wx}} y={{-7}} width={{10}} height={{8}} rx={{2}} fill="#fff" opacity={{0.7}}/>)}}
          <circle cx={{34}} cy={{0}} r={{4}} fill="#fff" opacity={{0.9}}/>
        </g>}}
        {{[{{x:260,y:480,label:"{origen}",isDest:false}},{{x:960,y:380,label:"",isDest:false}},{{x:1480,y:480,label:"{destino}",isDest:true}}].map((st,i)=>{{
          const frac=i===0?0:i===1?0.45:0.9;
          const sc=spring({{frame:frame-frac*{duration_f},fps:30,config:{{damping:14,stiffness:180}}}});
          const op=interpolate(trainP,[frac,frac+0.1],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          if(trainP<frac-0.05)return null;
          return(<g key={{i}} transform={{`translate(${{st.x}},${{st.y}})`}}>
            <circle r={{st.isDest?22:16}} fill="#f4f1ea" stroke={{st.isDest?"{station_dark}":"#f4a261"}} strokeWidth={{st.isDest?6:4}} transform={{`scale(${{sc}})`}}/>
            {{st.isDest&&<circle r={{8}} fill="#f4a261" transform={{`scale(${{sc}})`}}/>}}
            {{st.label&&<g transform={{`translate(0,${{st.isDest?48:-34}})`}} opacity={{op}}>
              <text textAnchor="middle" style={{{{font:`800 ${{st.isDest?26:20}}px Arial Black,sans-serif`}}}} fill={{st.isDest?"#fff":"#1a1a2e"}} letterSpacing={{2}}>{{st.label}}</text>
            </g>}}
          </g>);
        }})}}
        <g transform="translate(960,1010)" opacity={{interpolate(frame,[20,50],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}})}}>
          <text textAnchor="middle" style={{{{font:"900 38px Arial Black,sans-serif"}}}} fill="#fff" letterSpacing={{4}}>{origen.upper()} → {destino.upper()}</text>
        </g>
        {{trainP>0.9&&[1,2,3].map(i=>{{
          const rp=interpolate(frame,[Math.floor({duration_f}*0.88)+i*8,{duration_f}],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.cubic)}});
          return<circle key={{i}} cx={{1480}} cy={{480}} r={{30+rp*80}} fill="none" stroke={{i===1?"#f4a261":i===2?"#e63946":"#457b9d"}} strokeWidth={{Math.max(0,4-rp*4)}} opacity={{1-rp}}/>;
        }})}}
        <rect width={{1920}} height={{1080}} fill="url(#vig)"/>
        <rect width={{1920}} height={{1080}} fill="transparent" filter="url(#gn)" opacity={{0.07}}/>
      </svg>
    </AbsoluteFill>
  );
}}
'''


# ── TSX #10 Tipografía Cinética ───────────────────────────────────────────────
def _tsx_tipografia_cinetica(frase, covers, duration_f):
    # Extrae la primera pregunta del covers, o primera oración si no hay "?"
    import re as _re
    m = _re.search(r'[^.!?]*\?', covers)
    if m:
        frase_display = m.group().strip()
    else:
        # Primera oración o primera coma
        frase_display = _re.split(r'[.,]', covers)[0].strip()

    # Partir en palabras y construir líneas — ancho objetivo 700px
    # Estimar: cada char pesa ~55px a 90px de font
    # Ajustamos font_size según largo total para que siempre ocupe ~60% de pantalla
    char_total = len(frase_display)
    if char_total <= 20:
        font_size = 160
        max_chars_per_line = 16   # 1720 / 96px
    elif char_total <= 40:
        font_size = 120
        max_chars_per_line = 22   # 1720 / 72px
    elif char_total <= 65:
        font_size = 90
        max_chars_per_line = 30   # 1720 / 54px
    else:
        font_size = 70
        max_chars_per_line = 40   # 1720 / 42px

    words = frase_display.split()
    lines = []
    current = []
    for w in words:
        test = " ".join(current + [w])
        if current and len(test) > max_chars_per_line:
            lines.append(" ".join(current))
            current = [w]
        else:
            current.append(w)
    if current:
        lines.append(" ".join(current))

    n = len(lines)
    line_h = int(font_size * 1.25)
    total_h = n * line_h
    start_y = 540 - total_h // 2 + line_h // 2

    lines_jsx = "\n".join([
        f'''        {{frame>{i*18}&&<g transform={{`translate(960,{start_y + i*line_h})`}}
          opacity={{interpolate(frame,[{i*18},{i*18+15}],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}})}}>
          <text textAnchor="middle" style={{{{font:"900 {font_size}px Arial Black,sans-serif",letterSpacing:"-1px"}}}}
            fill={{frame%48<16?"#111010":"#F1EADB"}}>{ln}</text>
        </g>}}'''
        for i, ln in enumerate(lines)
    ])
    return f'''import {{ AbsoluteFill, interpolate, useCurrentFrame }} from "remotion";

export const FPS = 30;
export const DURACION_F = {duration_f};

export function MetroComp(){{
  const frame=useCurrentFrame();
  const fIn=interpolate(frame,[0,12],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const fOut=interpolate(frame,[{duration_f}-20,{duration_f}],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const bg=frame%48<16?"#F1EADB":frame%48<32?"#111010":"#C4552E";
  return(
    <AbsoluteFill style={{{{opacity:fIn*fOut,background:bg}}}}>
      <svg width={{1920}} height={{1080}} style={{{{position:"absolute",top:0,left:0}}}}>
        <text x={{20}} y={{40}} style={{{{font:"500 13px monospace"}}}} fill="rgba(0,0,0,0.3)">SEN6 · #{duration_f//30}s · TIPOGRAFÍA CINÉTICA</text>
        <line x1={{0}} y1={{50}} x2={{1920}} y2={{50}} stroke="rgba(0,0,0,0.15)" strokeWidth={{1}}/>
        <rect x={{0}} y={{1030}} width={{interpolate(frame,[0,{duration_f}],[0,1920],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}})}} height={{8}} fill="#C4552E" opacity={{0.7}}/>
{lines_jsx}
      </svg>
    </AbsoluteFill>
  );
}}
'''


# ── TSX #09 Gráfico Editorial ─────────────────────────────────────────────────
def _tsx_grafico_editorial(stat, covers, duration_f):
    return f'''import {{ AbsoluteFill, interpolate, spring, useCurrentFrame, Easing }} from "remotion";

export const FPS = 30;
export const DURACION_F = {duration_f};

export function MetroComp(){{
  const frame=useCurrentFrame();
  const fIn=interpolate(frame,[0,12],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const fOut=interpolate(frame,[{duration_f}-20,{duration_f}],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const curveP=interpolate(frame,[15,Math.floor({duration_f}*0.75)],[0,1],{{easing:Easing.inOut(Easing.cubic),extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const pts=Array.from({{length:60}},(_,i)=>{{
    const t=i/59;
    const x=160+t*1300;
    const y=t<0.6?780-t*50:780-30-(t-0.6)*1600;
    return`${{i===0?"M":"L"}}${{x}},${{Math.max(180,y)}}`;
  }});
  const pathStr=pts.join(" ");
  const pathLen=1800;
  return(
    <AbsoluteFill style={{{{opacity:fIn*fOut,background:"#f4f1ea"}}}}>
      <svg width={{1920}} height={{1080}} style={{{{position:"absolute",top:0,left:0}}}}>
        <defs><filter id="paper"><feTurbulence type="fractalNoise" baseFrequency="0.04 0.08" numOctaves="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="2" xChannelSelector="R" yChannelSelector="G"/></filter></defs>
        <rect width={{1920}} height={{1080}} fill="#f4f1ea"/>
        <line x1={{0}} y1={{80}} x2={{1920}} y2={{80}} stroke="#1a1a2e" strokeWidth={{3}}/>
        <line x1={{0}} y1={{86}} x2={{1920}} y2={{86}} stroke="#1a1a2e" strokeWidth={{1}}/>
        <text x={{80}} y={{60}} style={{{{font:"600 11px monospace",letterSpacing:4}}}} fill="#C4552E">ANÁLISIS · RIQUEZA Y FAMA</text>
        <text x={{80}} y={{160}} style={{{{font:"800 72px Georgia,serif"}}}} fill="#1a1a2e">{stat[:30]}</text>
        <line x1={{160}} y1={{820}} x2={{1500}} y2={{820}} stroke="#1a1a2e" strokeWidth={{2}}/>
        <line x1={{160}} y1={{200}} x2={{160}} y2={{820}} stroke="#1a1a2e" strokeWidth={{2}}/>
        <path d="M 160 820 L 1500 820" fill="none" stroke="#888" strokeWidth={{1}} strokeDasharray="6 4"/>
        <path d={{pts.slice(0,Math.floor(60*curveP)).join(" ")}} fill="none" stroke="#C4552E" strokeWidth={{4}} strokeLinecap="round"/>
        {{curveP>0.6&&<text x={{1420}} y={{300}} style={{{{font:"italic 700 28px Georgia,serif"}}}} fill="#C4552E">↑ aquí empieza</text>}}
        <text x={{600}} y={{870}} style={{{{font:"500 18px monospace"}}}} fill="#888">tiempo →</text>
      </svg>
    </AbsoluteFill>
  );
}}
'''


# ── TSX #13 Clase en Pizarrón ─────────────────────────────────────────────────
def _tsx_pizarron(stat, covers, duration_f):
    lineas = [covers[i:i+40] for i in range(0, min(120, len(covers)), 40)]
    lineas_jsx = "\n".join([
        f'        {{frame>{20+i*30}&&<text x={{200}} y={{{350+i*90}}} style={{{{font:"700 52px cursive"}}}} fill="white" opacity={{interpolate(frame,[{20+i*30},{35+i*30}],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}})}}>{"  ".join(list(l))[:36]}</text>}}'
        for i, l in enumerate(lineas[:3])
    ])
    return f'''import {{ AbsoluteFill, interpolate, useCurrentFrame }} from "remotion";

export const FPS = 30;
export const DURACION_F = {duration_f};

export function MetroComp(){{
  const frame=useCurrentFrame();
  const fIn=interpolate(frame,[0,12],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const fOut=interpolate(frame,[{duration_f}-20,{duration_f}],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  return(
    <AbsoluteFill style={{{{opacity:fIn*fOut}}}}>
      <svg width={{1920}} height={{1080}} style={{{{position:"absolute",top:0,left:0}}}}>
        <defs>
          <radialGradient id="bd" cx="50%" cy="50%" r="60%"><stop offset="0%" stopColor="#2d5a27"/><stop offset="100%" stopColor="#1a3d16"/></radialGradient>
          <filter id="chalk"><feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3" xChannelSelector="R" yChannelSelector="G"/></filter>
        </defs>
        <rect width={{1920}} height={{1080}} fill="url(#bd)"/>
        <rect x={{0}} y={{0}} width={{1920}} height={{60}} fill="#3d2b1f"/>
        <rect x={{0}} y={{1020}} width={{1920}} height={{60}} fill="#3d2b1f"/>
        <line x1={{120}} y1={{60}} x2={{120}} y2={{1020}} stroke="rgba(255,255,180,0.15)" strokeWidth={{2}}/>
        {lineas_jsx}
        {{frame>{duration_f-60}&&<g>
          <circle cx={{900}} cy={{500}} r={{interpolate(frame,[{duration_f-60},{duration_f-20}],[0,220],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}})}} fill="none" stroke="rgba(255,255,0,0.7)" strokeWidth={{5}} filter="url(#chalk)"/>
        </g>}}
        <text x={{960}} y={{200}} textAnchor="middle" style={{{{font:"700 80px cursive"}}}} fill="rgba(255,255,180,0.9)" filter="url(#chalk)">{stat[:25]}</text>
      </svg>
    </AbsoluteFill>
  );
}}
'''


# ── TSX #35 Noir Detective ────────────────────────────────────────────────────
def _tsx_noir(covers, duration_f, bg_import, bg_element):
    linea = covers[:50]
    return f'''import {{ AbsoluteFill, interpolate, spring, useCurrentFrame{bg_import} }} from "remotion";

export const FPS = 30;
export const DURACION_F = {duration_f};

export function MetroComp(){{
  const frame=useCurrentFrame();
  const fIn=interpolate(frame,[0,15],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const fOut=interpolate(frame,[{duration_f}-25,{duration_f}],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const rainLines=Array.from({{length:120}},(_,i)=>{{
    const x=(i*137+frame*3)%1920;
    const y=(i*97+frame*8)%1080;
    return{{x,y}};
  }});
  return(
    <AbsoluteFill style={{{{opacity:fIn*fOut,background:'#000'}}}}>
{bg_element}
      <svg width={{1920}} height={{1080}} style={{{{position:"absolute",top:0,left:0}}}}>
        <defs>
          <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="3" stitchTiles="stitch" result="n"/><feColorMatrix type="saturate" values="0" in="n" result="g"/><feBlend in="SourceGraphic" in2="g" mode="multiply"/></filter>
          <radialGradient id="spot" cx="50%" cy="30%" r="45%"><stop offset="0%" stopColor="rgba(255,255,220,0.25)"/><stop offset="100%" stopColor="transparent"/></radialGradient>
        </defs>
        {"" if bg_element else '<rect width={1920} height={1080} fill="#111"/>'}
        <rect width={{1920}} height={{1080}} fill="url(#spot)"/>
        {{rainLines.map((p,i)=><line key={{i}} x1={{p.x}} y1={{p.y}} x2={{p.x+2}} y2={{p.y+18}} stroke="rgba(180,200,255,0.18)" strokeWidth={{1}}/>)}}
        {{frame>20&&<g opacity={{interpolate(frame,[20,50],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}})}}>
          <rect x={{580}} y={{300}} width={{760}} height={{300}} fill="rgba(0,0,0,0.75)" stroke="rgba(255,255,255,0.3)" strokeWidth={{2}}/>
          <text x={{960}} y={{390}} textAnchor="middle" style={{{{font:"700 24px monospace",letterSpacing:4}}}} fill="rgba(255,255,255,0.4)">CASO ABIERTO</text>
          <text x={{960}} y={{470}} textAnchor="middle" style={{{{font:"italic 700 38px Georgia,serif"}}}} fill="rgba(255,255,220,0.9)">{linea}</text>
          <line x1={{620}} y1={{510}} x2={{1300}} y2={{510}} stroke="rgba(255,0,0,0.6)" strokeWidth={{2}}/>
        </g>}}
        <rect width={{1920}} height={{1080}} fill="transparent" filter="url(#grain)" opacity={{0.12}}/>
      </svg>
    </AbsoluteFill>
  );
}}
'''


# ── TSX #08 Mapa Topográfico ──────────────────────────────────────────────────
def _tsx_mapa_topografico(covers, duration_f, bg_import, bg_element):
    return f'''import {{ AbsoluteFill, interpolate, useCurrentFrame{bg_import} }} from "remotion";

export const FPS = 30;
export const DURACION_F = {duration_f};

function noise(x,y){{return(Math.sin(x*3.7+y*1.3)*0.5+Math.sin(x*7.1-y*4.9)*0.3+Math.sin(x*0.9+y*8.1)*0.2);}}

export function MetroComp(){{
  const frame=useCurrentFrame();
  const fIn=interpolate(frame,[0,12],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const fOut=interpolate(frame,[{duration_f}-20,{duration_f}],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const drawP=interpolate(frame,[10,Math.floor({duration_f}*0.8)],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
  const levels=10;
  const contours=Array.from({{length:levels}},(_,li)=>{{
    const th=0.1+li*0.08;
    const pts=Array.from({{length:60}},(_,i)=>{{
      const t=i/59;
      const x=100+t*1720;
      const h=noise(t*3,0.5)*0.4+noise(t*1.5,0.3)*0.6;
      const y=850-h*500*(1-Math.abs(t-0.5)*1.2);
      return`${{i===0?"M":"L"}}${{x}},${{y+li*18-80}}`;
    }});
    return pts.join(" ");
  }});
  return(
    <AbsoluteFill style={{{{opacity:fIn*fOut,background:"#f2ede4"}}}}>
{bg_element}
      <svg width={{1920}} height={{1080}} style={{{{position:"absolute",top:0,left:0}}}}>
        {"" if bg_element else '<rect width={1920} height={1080} fill="#f2ede4"/>'}
        {{contours.map((d,i)=>{{
          const pLen=1800,drawn=pLen*drawP;
          return<path key={{i}} d={{d}} fill="none"
            stroke={{i%3===0?"#8b6914":"#c4a46b"}} strokeWidth={{i%3===0?2:1}}
            strokeDasharray={{`${{pLen}} ${{pLen}}`}} strokeDashoffset={{pLen-drawn}}/>;
        }})}}
        <rect x={{20}} y={{20}} width={{220}} height={{80}} fill="#f2ede4" stroke="#1a1a2e" strokeWidth={{2}}/>
        <text x={{35}} y={{50}} style={{{{font:"700 11px monospace",letterSpacing:3}}}} fill="#1a1a2e">MAPA TOPOGRÁFICO</text>
        <text x={{35}} y={{85}} style={{{{font:"600 24px monospace"}}}} fill="#8b6914">{covers[:20]}</text>
        <text x={{1700}} y={{50}} style={{{{font:"600 13px monospace"}}}} fill="#888">N ↑</text>
        <line x1={{1700}} y1={{55}} x2={{1700}} y2={{95}} stroke="#888" strokeWidth={{2}}/>
      </svg>
    </AbsoluteFill>
  );
}}
'''



# ── TSX Pregunta sobre imagen ────────────────────────────────────────────────
def _tsx_pregunta(pregunta, duration_f, bg_import, bg_element):
    words = pregunta.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= 28:
            cur = (cur + " " + w).strip()
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    lines = lines[:3]

    lines_jsx = ""
    for i, line in enumerate(lines):
        y = 440 + i * 160
        fi, fi2 = 10 + i * 8, 25 + i * 8
        lines_jsx += (
            "\n        {frame>" + str(fi) + "&&<g opacity={interpolate(frame,[" + str(fi) + "," + str(fi2) + "],[0,1],{extrapolateLeft:\"clamp\",extrapolateRight:\"clamp\"})}>"
            "\n          <text x={960} y={" + str(y) + "} textAnchor=\"middle\""
            " style={{font:\"900 110px Arial Black,sans-serif\",letterSpacing:\"-2px\"}}"
            " fill=\"white\" stroke=\"rgba(0,0,0,0.9)\" strokeWidth={8} paintOrder=\"stroke\">" + line + "</text>"
            "\n        </g>}"
        )

    tsx = (
        "import { AbsoluteFill, interpolate, useCurrentFrame" + bg_import + " } from \"remotion\";\n\n"
        "export const FPS = 30;\n"
        "export const DURACION_F = " + str(duration_f) + ";\n\n"
        "export function MetroComp(){\n"
        "  const frame=useCurrentFrame();\n"
        "  const fIn=interpolate(frame,[0,15],[0,1],{extrapolateLeft:\"clamp\",extrapolateRight:\"clamp\"});\n"
        "  const fOut=interpolate(frame,[" + str(duration_f) + "-20," + str(duration_f) + "],[1,0],{extrapolateLeft:\"clamp\",extrapolateRight:\"clamp\"});\n"
        "  const lW=interpolate(frame,[5," + str(duration_f) + "-25],[0,1920],{extrapolateLeft:\"clamp\",extrapolateRight:\"clamp\"});\n"
        "  return(\n"
        "    <AbsoluteFill style={{opacity:fIn*fOut,background:\"#000\"}}>\n"
        + bg_element + "\n"
        "      <div style={{position:\"absolute\",bottom:0,left:0,width:1920,height:400,background:\"linear-gradient(to top, rgba(0,0,0,0.85) 0%, transparent 100%)\"}}/>\n"
        "      <div style={{position:\"absolute\",top:0,left:0,width:1920,height:200,background:\"linear-gradient(to bottom, rgba(0,0,0,0.5) 0%, transparent 100%)\"}}/>\n"
        "      <svg width={1920} height={1080} style={{position:\"absolute\",top:0,left:0}}>\n"
        "        <rect x={0} y={1072} width={lW} height={8} fill=\"#C4552E\"/>\n"
        "        {frame>5&&<text x={960} y={680} textAnchor=\"middle\" style={{font:\"900 600px Arial Black,sans-serif\"}} fill=\"rgba(255,255,255,0.04)\">?</text>}\n"
        + lines_jsx + "\n"
        "      </svg>\n"
        "    </AbsoluteFill>\n"
        "  );\n"
        "}\n"
    )
    return tsx

# ── Render con Remotion ───────────────────────────────────────────────────────

# ── #26 Diario Antiguo (dinámico: plantilla + props + foto real) ──────────────
import re as _re

def asegurar_fotos(carpeta, maximo=5):
    """Usa las fotos de la carpeta; si no hay ninguna, las busca en Brave y las guarda."""
    import io, urllib.parse
    exts = (".jpg", ".jpeg", ".png", ".webp", ".avif")
    if any(f.suffix.lower() in exts for sub in ("fotos_protagonista", "imagenes")
           for f in (carpeta / sub).glob("*")):
        return True
    import fotos_personaje      # 1.º las fotos del personaje que ya tienes en Downloads/Varios/personajes
    if fotos_personaje.traer_fotos(carpeta):
        return True
    from PIL import Image
    import identidad      # nombre + apodo + oficio: sin eso trae a un tocayo
    ficha = identidad.ficha(carpeta)
    nombre = _nombre_personaje(carpeta)
    destino = carpeta / "fotos_protagonista"
    n = 0
    try:
        key = (Path.home() / ".brave_key").read_text().strip()
        url = "https://api.search.brave.com/res/v1/images/search?" + urllib.parse.urlencode(
            {"q": identidad.completo(ficha), "count": 40, "safesearch": "strict"})
        req = urllib.request.Request(url, headers={"X-Subscription-Token": key, "Accept": "application/json"})
        resultados = json.load(urllib.request.urlopen(req, timeout=30))["results"]
    except Exception as e:
        print(f"  ⚠ Brave falló: {e}")
        return False
    for r in resultados:
        if n >= maximo:
            break
        if not identidad.es_de_el(ficha, r.get("title"), r.get("url")):
            continue
        try:
            req = urllib.request.Request(r["properties"]["url"], headers={"User-Agent": "Mozilla/5.0"})
            datos = urllib.request.urlopen(req, timeout=20).read(15_000_000)
            if url_de_agencia(r.get("url"), r["properties"]["url"]) or archivo_de_agencia(datos):
                continue
            im = Image.open(io.BytesIO(datos)).convert("RGB")
            if min(im.size) < 500:
                continue
            destino.mkdir(parents=True, exist_ok=True)
            n += 1
            im.save(destino / f"brave_{n:02d}.jpg", quality=92)
        except Exception:
            continue
    if n:
        print(f"  ⚠ {n} fotos de {nombre} bajadas de Brave a {destino}: REVISALAS (persona correcta y derechos)")
    return n > 0


FOTO_PERIODICO = (1.86, 1.06, 0.836, 1.93)      # ancho/alto del recuadro de la foto en cada página: clásica, tabloide, recorte y portada


def _pagina_periodico(seg, carpeta):
    """Página de periódico que toca: van rotando dentro del video, y al dibujar un plano otra vez le sale la misma."""
    import zlib
    return (_turno(seg, carpeta) + zlib.crc32(Path(carpeta).name.encode())) % len(FOTO_PERIODICO)


def recorte_con_cara(tam, cara, proporcion):
    """Recorte (x0, y0, x1, y1) de esa proporción con la cabeza ENTERA y aire arriba. None si en esta foto no cabe.
    cara: x, y, ancho, alto (de 0 a 1, desde arriba a la izquierda)."""
    W, H = tam
    x, y, w, h = cara[0] * W, cara[1] * H, cara[2] * W, cara[3] * H
    ancho = min(W, H * proporcion)
    alto = ancho / proporcion
    if alto < 1.75 * h:      # pelo + cara + barbilla no caben en el recuadro
        return None
    if h < 0.3 * alto:       # cara chica: se acerca, sin bajar de 480 px de ancho
        alto = min(alto, max(h / 0.34, 480 / proporcion))
        ancho = alto * proporcion
    pelo = y - 0.45 * h
    x0 = min(max(x + w / 2 - ancho / 2, 0), W - ancho)
    y0 = min(max(pelo - max(0.06 * alto, (alto - 1.75 * h) * 0.3), 0), H - alto)
    if y + h * 1.05 > y0 + alto or pelo < y0 - 0.12 * h and y0 > 0 or x < x0 or x + w > x0 + ancho:
        return None
    return tuple(int(v) for v in (x0, y0, x0 + ancho, y0 + alto))


def _foto_periodico(seg, carpeta, fotos, destino):
    """Foto del periódico, ya recortada a la medida de su página con la cabeza entera. False si ninguna sirve (o no se pudieron mirar las caras)."""
    from PIL import Image
    import zlib
    proporcion = FOTO_PERIODICO[_pagina_periodico(seg, carpeta)]
    try:
        r = subprocess.run([str(Path(__file__).resolve().parent / "leer_caras"), *map(str, fotos)], capture_output=True, text=True, timeout=120, check=True).stdout
    except Exception as e:
        print(f"  ⚠ periódico: no pude mirar las caras ({str(e)[:80]}); la foto va con el recorte de antes")
        return False
    buenas = []
    for linea in r.splitlines():
        ruta, _, cajas = linea.partition("\t")
        caras = sorted((tuple(map(float, c.split(","))) for c in cajas.split(";") if c), key=lambda c: -c[2])
        if not caras or len(caras) > 1 and caras[0][2] < 2 * caras[1][2]:
            continue
        with Image.open(ruta) as im:
            if im.width >= 480 and (corte := recorte_con_cara(im.size, caras[0], proporcion)):
                buenas.append((ruta, corte))
    if not buenas:
        return False
    ruta, corte = buenas[(_turno(seg, carpeta) * 5 + zlib.crc32(Path(carpeta).name.encode())) % len(buenas)]
    Image.open(ruta).convert("RGB").crop(corte).save(destino, quality=93)
    return True


def _pick_foto(seg, carpeta, public_dir):
    """Elige foto del protagonista (round-robin por segmento) y la copia a public/ como jpg."""
    from PIL import Image
    exts = (".jpg", ".jpeg", ".png", ".webp", ".avif")
    fotos = []
    for sub in ("fotos_protagonista", "imagenes"):
        d = carpeta / sub
        if d.exists():
            fotos += sorted(f for f in d.glob("*") if f.suffix.lower() in exts)
    fotos = _aptas(carpeta, fotos)
    if not fotos:
        return None, "50% 0%"
    # preferir verticales/grandes primero
    def score(f):
        try:
            w, h = Image.open(f).size
            return -(w * h)
        except Exception:
            return 0
    fotos.sort(key=score)
    # el recuadro del diario es apaisado (~1.9:1): una foto cuadrada o vertical queda con la cara cortada
    if seg.get("atlas_id") == "#26":
        nombre = f"foto_seg{seg.get('segment_id', 0):02d}.jpg"
        if _foto_periodico(seg, carpeta, fotos, public_dir / nombre):
            return nombre, "50% 50%"

        def apaisada(f):
            try:
                w, h = Image.open(f).size
                return w >= 600 and w / h >= 1.4
            except Exception:
                return False
        fotos = [f for f in fotos if apaisada(f)] or fotos
    f = fotos[(seg.get("segment_id", 1) - 1) % len(fotos)]
    name = f"foto_seg{seg.get('segment_id', 0):02d}.jpg"
    im = Image.open(f).convert("RGB")
    im.save(public_dir / name, quality=92)
    w, h = im.size
    return name, ("50% 0%" if h > w else "50% 30%")


def _periodico_props(seg, carpeta, foto, pos):
    """Props del periódico: override en seg['periodico'] (lo ideal: lo redacta Claude al aprobar) + heurística desde covers_text."""
    covers = seg.get("covers_text", "").strip()
    if covers:  # el segmento puede empezar o terminar a media frase
        covers = covers[0].upper() + covers[1:]
        if covers[-1] not in ".!?":
            covers = covers.rstrip(",;:") + "…"
    nombre = _nombre_personaje(carpeta)
    apellido = nombre.split()[-1].upper()
    sents = [x.strip() for x in _re.split(r'(?<=[.!?])\s+', covers) if x.strip()]
    m = _re.search(r'(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|octubre|noviembre|diciembre)\s+de\s+(\d{4})', covers, _re.I)
    y = _re.search(r'\b(19\d{2}|20[0-2]\d)\b', covers)
    fecha = f"{m.group(1).upper()} DE {m.group(2)}" if m else (f"AÑO {y.group(1)}" if y else "EDICIÓN DE COLECCIÓN")
    anio = (m.group(2) if m else (y.group(1) if y else ""))
    half = max(1, len(sents) // 2)
    d = dict(
        diario="El Diario de la Tarde", lema="El periódico de mayor circulación nacional",
        fecha=fecha, edicion="EDICIÓN ESPECIAL", clima="☁ EDICIÓN VESPERTINA",
        folio="AÑO LXII · N.° 21.891 · 24 PÁGINAS · PRECIO 150",
        titular="",  # obligatorio en seg["periodico"], lo redacta Claude con el audio del segmento
        bajada=__import__("textwrap").shorten(sents[0] if sents else covers, 120, placeholder="…"),
        col1=" ".join(sents[:half])[:360] or covers[:360],
        col3=" ".join(sents[half:])[:260],
        aviso1="NOTICIA DEL DÍA", aviso2=(f"Edición {anio}" if anio else "Edición de colección"),
        foto=foto or "", pieFoto=nombre, posFoto=pos,
    )
    d.update(seg.get("periodico", {}))
    return d


def _tsx_diario(seg, foto_filename, carpeta, duration_f):
    import json as _json
    tpl = _plantilla("diario_26.tsx") + (TEMPLATES_DIR / "diario_26_mas.tsx").read_text()
    pos = seg.get("_pos_foto", "50% 0%")
    props = _periodico_props(seg, carpeta, foto_filename, pos)
    props["diseno"] = 0
    props["pagina"] = _pagina_periodico(seg, carpeta)
    return (tpl + "\n\nconst PROPS = " + _json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <PeriodicoVario {...PROPS} />;\n")


def _cuaderno_props(seg):
    """Ítems = lista_items del segmento, o los logros "<número> <cosa>" del texto."""
    import re
    over = seg.get("cuaderno", {})
    covers = seg.get("covers_text", "")
    items = over.get("items") or seg.get("lista_items") or [
        m.strip() for m in re.findall(
            r"\b(?!(?:19|20)\d\d\b)\d[\d.,]*\s+(?:millones de (?!d[óo]lares|pesos|euros))?(?!(?:de(?!\s+(?:oro|plata|bronce))|del|y|a|en|al|millón|millones|mil|por)\b)"
            r"(?:de\s+(?:oro|plata|bronce)|(?-i:[A-ZÁÉÍÓÚ])[\w-]+(?:\s+(?:de\s+)?(?-i:[A-ZÁÉÍÓÚ])[\w-]+)?|[\w-]+(?:\s+de\s+[\w-]+)?)"
            r"(?:\s+(?:mundial(?:es)?|olímpic\w+|nacional(?:es)?|internacional(?:es)?))?",
            covers, re.IGNORECASE)]
    if len(items) < 2 and "items" not in over:   # sin cifras suficientes: las ideas de la frase
        partes = [re.sub(r"(\s+(en|de|del|a|al|con|por|para|y|que|el|la|los|las|un|una|su|sus))+$", "", " ".join(t.split()[:6]))
                  for t in re.split(r"[,;:.]+", covers) if len(t.split()) >= 2]
        items = [t[0].upper() + t[1:] for t in partes if t][:4]
    ganador = len(items) - 1 if "ganador" not in over else over["ganador"]
    if "items" not in over and re.search(r"fortuna", covers, re.IGNORECASE):
        items = items[:5] + ["¿Fortuna?"]
        ganador = len(items) - 1
    return {"titulo": over.get("titulo") or seg.get("cuaderno_titulo") or "Su carrera",
            "items": items[:6], "ganador": min(ganador, 5), "nota": over.get("nota", "¡ESTA!")}


def _tsx_cuaderno(seg, carpeta, duration_f):
    from PIL import Image
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    todas = _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])
    props = _cuaderno_props(seg)
    if todas:
        foto = next((f for f in todas if f.name == seg.get("foto")), todas[seg["segment_id"] % len(todas)])
        Image.open(foto).convert("RGB").save(public / "retrato.jpg", quality=92)
        props["foto"] = "retrato.jpg"
    tpl = _plantilla("cuaderno_15.tsx")
    return (tpl + "\n\nconst PROPS: Cuaderno15Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Cuaderno15 {...PROPS} />;\n")


def _tsx_plano(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    m = _re.search(r"\b(mansión|residencia|propiedad|casa|apartamento|penthouse|finca|hacienda)\b", covers, _re.I)
    tipo = m.group(1).lower() if m else "propiedad"
    bajada = covers[m.start():].split(".")[0].strip(" ,") if m else ""
    if m:  # con el artículo que la precede: "Una residencia en ..."
        art = _re.search(r"\b(una|un|la|el|su)\s+$", covers[:m.start()], _re.I)
        if art:
            bajada = art.group(1) + " " + bajada
    props = dict(titulo=seg.get("propiedad_location") or tipo, tipo=tipo.upper(), bajada=__import__("textwrap").shorten(",".join(bajada.split(" que ")[0].split(",")[:2]), 48, placeholder="…"),
                 propietario=_nombre_personaje(carpeta),
                 forma="edificio" if tipo in ("apartamento", "penthouse") else "casa")
    props["foto"] = _foto(seg, carpeta)
    props.update(seg.get("plano", {}))
    tpl = _plantilla("plano_14.tsx")
    return (tpl + "\n\nconst PROPS: Plano14Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Plano14 {...PROPS} />;\n")


def _tsx_postits(seg, carpeta, duration_f):
    from PIL import Image
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    fotos = []
    for sub in ("fotos_protagonista", "imagenes"):
        for f in _aptas(carpeta, sorted((carpeta / sub).glob("*"))):
            if len(fotos) == 5 or f.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".avif"):
                continue
            name = f"postit_{len(fotos) + 1}.jpg"
            try:
                Image.open(f).convert("RGB").save(public / name, quality=92)
            except Exception:
                continue
            fotos.append(name)
    if not fotos:
        raise SystemExit(f"SIN FOTOS en {carpeta}/fotos_protagonista/: no se renderiza el post-it")
    nombre = _nombre_personaje(carpeta)
    # nota clave: lo último que se oye (tras ":" si lo hay), máx. 36 caracteres
    covers = seg.get("covers_text", "")
    trozo = _idea_completa(covers, 40) if covers.strip() else nombre     # sin frases cortadas
    props = dict(nombre=nombre, fotos=fotos, frase=trozo,
                 clave=max(trozo.split(), key=len).strip("«»\"'"))
    props.update(seg.get("postits", {}))
    tpl = _plantilla("postits_22.tsx")
    return (tpl + "\n\nconst PROPS: Postits22Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Postits22 {...PROPS} />;\n")


def _nombre_personaje(carpeta):
    """Nombre completo de la ficha (metadata «personaje»); si no hay, el de la carpeta sin sufijos (_v2, _integrado)."""
    meta = Path(carpeta) / "metadata.json"
    if meta.exists():
        completo = (json.loads(meta.read_text(encoding="utf-8")).get("personaje") or "").strip()
        if " " in completo:
            return completo
    return _re.sub(r"(_v\d+|_integrado|_arco\d+|_c\d{4}\w*)+$", "", carpeta.name).replace("_", " ").title()


def _aptas(carpeta, fotos):
    """Si el video trae fotos_buenas.json (fotos revisadas: cara entera y centrada, no se corta al recortar), usa solo esas."""
    f = Path(carpeta) / "fotos_buenas.json"
    if not f.exists():
        return fotos
    try:
        ok = set(json.loads(f.read_text()))
    except Exception:
        return fotos
    buenas = [x for x in fotos if x.name in ok] or fotos
    enc = Path(carpeta) / "fotos_encuadradas"      # copia con la cara centrada (encuadrar_fotos.py)
    return [(enc / (x.name + ".jpg")) if (enc / (x.name + ".jpg")).exists() else x for x in buenas]


def _fotos(carpeta):
    return _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
            if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])


def _foto(seg, carpeta):
    """Foto del segmento (la elegida, o una por turno) copiada a public/retrato.jpg."""
    from PIL import Image
    todas = _fotos(carpeta)
    foto = next((f for f in todas if f.name == seg.get("foto")), todas[seg["segment_id"] % len(todas)])
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    Image.open(foto).convert("RGB").save(public / "retrato.jpg", quality=92)
    return "retrato.jpg"


def _cinetica_texto(seg):
    """(claves que golpean, renglones) del plano de tipografía cinética."""
    covers = seg.get("covers_text", "")
    frase = _idea_completa(covers, 80)
    # frase redactada al elegir el plano (planos_elegidos.json) manda sobre el recorte
    frase = seg.get("frase") or frase
    palabras = frase.split()[:14]
    vacias = {"una","uno","unos","unas","que","como","para","pero","porque","donde","cuando","desde","hasta","sobre","entre","este","esta","estos","ese","esa","los","las","del","con","por","sin","más","muy","ser","fue","era","son","hay","sus","les","nos"}
    claves = [w.strip("¿?¡!,.;:\"“”") for w in palabras]
    claves = [w for w in claves if len(w) > 3 and w.lower() not in vacias]
    if len(claves) > 4:
        claves = claves[:3] + claves[-1:]
    lineas, actual = [], ""
    for w in palabras:
        if actual and len(actual + " " + w) > 22:
            lineas.append(actual); actual = w
        else:
            actual = (actual + " " + w).strip()
    lineas.append(actual)
    return claves or palabras[:3], lineas[:4]


def golpes_cinetica(seg):
    """Segundos (desde que entra el plano) en que aparece cada palabra, renglón y el remate."""
    claves, lineas = _cinetica_texto(seg)
    d = min(300, max(150, int(seg.get("duration", 6.0) * 30)))
    fin = round(d * 0.48)
    cuadros = [round(i * fin / len(claves)) for i in range(len(claves))] + [fin + k * 7 for k in range(len(lineas))] + [round(d * 0.78)]
    return [c / 30 for c in cuadros]


def _tsx_cinetica(seg, carpeta, duration_f):
    claves, lineas = _cinetica_texto(seg)
    props = dict(titulo=_nombre_personaje(carpeta), claves=claves, lineas=lineas)
    props["foto"] = _foto(seg, carpeta)
    props.update(seg.get("cinetica", {}))
    tpl = _plantilla("tipografia_10.tsx")
    return (tpl + "\n\nconst PROPS: Tipografia10Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Tipografia10 {...PROPS} />;\n")


def _tsx_manga(seg, carpeta, duration_f):
    from PIL import Image
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    todas = _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])
    todas.sort(key=lambda f: f.stat().st_size, reverse=True)   # las de más detalle primero
    fotos = []
    for f in todas[:4]:
        name = f"manga_{len(fotos) + 1}.jpg"
        Image.open(f).convert("RGB").save(public / name, quality=92)
        fotos.append(name)
    nombre = _nombre_personaje(carpeta)
    covers = seg.get("covers_text", "").strip()
    cartela = _idea_completa(covers, 90)
    cifra = _re.search(r"\d+ años", covers)
    unico = _re.search(r"ningún otro|único|nadie", covers, _re.I)
    props = dict(titulo=nombre, fotos=fotos, cartela=cartela[0].upper() + cartela[1:] if cartela else nombre,
                 dialogo="¡Nadie más!" if unico else "", grito="¡ÚNICO!" if unico else f"¡{cifra.group(0).upper()}!" if cifra else "")
    props.update(seg.get("manga", {}))
    tpl = _plantilla("manga_23.tsx")
    return (tpl + "\n\nconst PROPS: Manga23Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Manga23 {...PROPS} />;\n")


def _tsx_acuarela(seg, carpeta, duration_f):
    from PIL import Image
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    todas = _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])
    Image.open(todas[seg["segment_id"] % len(todas)]).convert("RGB").save(public / "motivo.jpg", quality=92)
    covers = seg.get("covers_text", "").strip()
    frases = [f.strip(" ,;:") for f in _re.split(r"(?<=[.!?])\s+", covers) if f.strip()]
    completas = [f for f in frases if f[:1].isupper() or f[:1] == "¿"] or frases
    frase = _re.sub(r"^(pero|y|sin embargo)[ ,]+", "", completas[-1].rstrip("."), flags=_re.I)
    frase = __import__("textwrap").shorten(frase, 80, placeholder="…")
    props = dict(foto="motivo.jpg", frase=frase[0].upper() + frase[1:],
                 pregunta=bool(_re.search(r"pregunta|\?|misterio|nadie sabe", covers, _re.I)))
    props.update(seg.get("acuarela", {}))
    tpl = _plantilla("acuarela_16.tsx")
    return (tpl + "\n\nconst PROPS: Acuarela16Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Acuarela16 {...PROPS} />;\n")


def _tsx_diorama(seg, carpeta, duration_f):
    from PIL import Image
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    todas = _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])
    Image.open(todas[seg["segment_id"] % len(todas)]).convert("RGB").save(public / "recorte.jpg", quality=92)
    nombre = _nombre_personaje(carpeta)
    covers = seg.get("covers_text", "")
    dato = _re.search(r"\d+(?:[.,]\d+)? [a-záéíóúñ]+(?: de [a-záéíóúñ]+)?", covers)
    preguntas = [q.split(" que lo ")[0].strip(" ?,.") for q in _re.findall(r"¿[^¿?]+\??", covers)]
    if preguntas:
        frase = __import__("textwrap").shorten(preguntas[-1], 55, placeholder="…") + "?"
    else:
        frase = _idea_completa(covers, 80)
    titulo = dato.group() if dato else nombre
    props = dict(foto="recorte.jpg", titulo=titulo[0].upper() + titulo[1:],
                 etiqueta=nombre if dato else "La historia", frase=frase)
    props.update(seg.get("diorama", {}))
    tpl = _plantilla("diorama_21.tsx")
    return (tpl + "\n\nconst PROPS: Diorama21Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Diorama21 {...PROPS} />;\n")


def _tsx_topografico(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    nombre = _nombre_personaje(carpeta)
    # etapas: trozos cortos de una enumeración ("contrato por contrato, estadio por estadio")
    etapas = []
    for t in _re.split(r"[,;:.]", covers):
        m = _re.match(r"\s*(\w+) (?:por|a|tras) \1\b", t, _re.I)
        if m:
            etapas.append(m.group(1).capitalize())
    if len(etapas) < 2:
        etapas = [t.strip().capitalize() for t in _re.split(r"[,;:.]", covers) if 1 <= len(t.split()) <= 3 and len(t.strip()) <= 18]
    m = _re.search(r"(el|la) (más|mejor|único|única)(?: (?!(?:de|del|en|que|y|a)\b)\w+)?", covers, _re.I)
    props = dict(titulo=nombre, subtitulo="El recorrido", campamentos=etapas[:4],
                 cumbre=m.group(0) if m else "La cima")
    props["foto"] = _foto(seg, carpeta)
    props.update(seg.get("topografico", {}))
    tpl = _plantilla("topografico_08.tsx")
    return (tpl + "\n\nconst PROPS: Topografico08Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Topografico08 {...PROPS} />;\n")


def _titulo_corto(covers, ancho=26):
    """Título corto en mayúsculas para planos de una sola idea: nombres propios si los hay, si no las palabras clave."""
    f = _idea_completa(_sin_cola(covers), 90)
    pal = _re.findall(r"[\wÁÉÍÓÚÑáéíóúñ'’-]+", f)
    prop = []
    for i, w in enumerate(pal):
        if w[:1].isupper() and (i > 0 or len(pal) == 1):
            if prop and prop[-1][0] == i - 1:
                prop[-1] = (i, prop[-1][1] + " " + w)
            else:
                prop.append((i, w))
    for _i, t in sorted(prop, key=lambda x: -len(x[1])):
        if 4 <= len(t) <= ancho:
            return t.upper()
    claves = [w for w in pal if len(w) > 3 and w.lower() not in _STOP_TITULO]
    t = ""
    for w in claves:
        if len((t + " " + w).strip()) > ancho:
            break
        t = (t + " " + w).strip()
    return (t or f[:ancho]).upper()


_STOP_TITULO = {"para", "pero", "como", "cuando", "donde", "porque", "entre", "sobre", "desde", "hasta", "había", "tenía", "estaba",
                "este", "esta", "esos", "esas", "todo", "toda", "todos", "todas", "ellos", "ellas", "aunque", "mientras", "después", "antes"}


def _dato_pie(seg, carpeta):
    """Datillo al pie: el primer año o cifra que se dice, con el nombre del personaje."""
    m = _re.search(r"\b(?:19|20)\d\d\b|\d[\d.,]*\s*(?:millones|millón|%|mil)", seg.get("covers_text", ""))
    nombre = _nombre_personaje(carpeta).upper()
    return f"{nombre} · {m.group(0).upper()}" if m else nombre


def _tsx_mapa(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    origen = seg.get("traslado_origen") or "Origen"
    destino = seg.get("traslado_destino") or _nombre_personaje(carpeta).split()[-1]
    props = dict(origen=origen, destino=destino, titulo=f"{origen} → {destino}", rio="RÍO DEL RECORRIDO", paradas=[])
    props.update(seg.get("mapa", {}))
    tpl = _plantilla("mapa_07.tsx")
    return (tpl + "\n\nconst PROPS: Mapa07Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Mapa07 {...PROPS} />;\n")


def _tsx_editorial(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    f = _idea_completa(_sin_cola(covers), 52)
    props = dict(volanta=f"{_nombre_personaje(carpeta).upper()} · ANÁLISIS", titular=f.rstrip(".") if len(f.split()) >= 2 else f + " ahora",
                 esperas="lo que esperabas", real="lo que pasó", franja="EL PUNTO DE QUIEBRE", remate="acá empieza")
    props.update(seg.get("editorial", {}))
    tpl = _plantilla("editorial_09.tsx")
    return (tpl + "\n\nconst PROPS: Editorial09Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Editorial09 {...PROPS} />;\n")


def _tsx_flujo(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    m = _re.search(r"(factor[ií]a|semillero|cantera|academia|industria|sistema|generaci[óo]n|red|escuela|talento|f[áa]brica)", covers, _re.I)
    palabra = (m.group(1) if m else _titulo_corto(covers, 12).split()[0]).upper().replace("Í", "I").replace("Ó", "O").replace("Á", "A")[:12]
    props = dict(palabra=palabra, rotulo=_nombre_personaje(carpeta).upper())
    props.update(seg.get("flujo", {}))
    tpl = _plantilla("flujo_11.tsx")
    return (tpl + "\n\nconst PROPS: Flujo11Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Flujo11 {...PROPS} />;\n")


def _tsx_sombras(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    efecto = "fuego" if _re.search(r"fuego|llama|incendi|quem|ardi|pasi[óo]n|furia|rabia", covers, _re.I) else "magia"
    props = dict(titulo=_titulo_corto(covers, 20), efecto=efecto)
    props.update(seg.get("sombras", {}))
    tpl = _plantilla("sombras_19.tsx")
    return (tpl + "\n\nconst PROPS: Sombras19Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Sombras19 {...PROPS} />;\n")


def _tsx_hilos(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "")
    forma = ("circulo", "estrella", "rombo")[zlib.crc32(f"{carpeta.name}{seg.get('segment_id', 0)}".encode()) % 3]
    props = dict(titulo=_titulo_corto(covers, 22), dato=_dato_pie(seg, carpeta), forma=forma)
    props.update(seg.get("hilos", {}))
    tpl = _plantilla("hilos_12.tsx")
    return (tpl + "\n\nconst PROPS: Hilos12Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Hilos12 {...PROPS} />;\n")


CTA = r"suscr[íi]b|dale (un )?like|\bcampanita\b|comp[áa]rtelo|d[ée]jame? (un )?comentario"


def _sin_cola(covers):
    """Quita la cola de la frase anterior cuando el segmento arranca a mitad de oración."""
    c = covers.strip()
    partes = _re.split(r"(?<=[.!?])\s+", c, maxsplit=1)
    if c[:1].islower() and len(partes) == 2 and len(partes[1].split()) >= 3:
        c = partes[1]
    if c[:1].islower():                                  # "demás, Era delgado..."
        c = _re.sub(r"^\w+[,.]\s+(?=[A-ZÁÉÍÓÚ¿])", "", c)
    partes = _re.split(r"(?<=[.!?])\s+", c, maxsplit=1)
    if len(partes) == 2 and _re.match(r"\w+,\s+[a-záéíóúñ]", partes[0]):     # "Vizquel, trabajaba..."
        c = partes[1]
    c = _re.sub(r",\s*(?:y|pero|porque|que|aunque)(\s+\w+)?,?$", "", c)          # cola de la frase siguiente
    return _re.sub(r"^(¿?)(?:y|pero)\s+(\w)", lambda m: m[1] + m[2].upper(), c, flags=_re.I)


def _idea_completa(covers, ancho):
    """La oración más larga, recortada en un límite natural: nunca termina en "..." ni en palabra colgando."""
    f = max(_re.split(r"(?<=[.!?])\s+", _sin_cola(covers)), key=len).strip(" .,;:")
    if f[:1].islower():                      # arranca a mitad de oración: sin el conector suelto
        f = _re.sub(r"^(de|del|que|y)\s+", "", f)
    while len(f) > ancho:
        cortes = [m.start() for m in _re.finditer(r"[,;:]| y que | pero | porque | aunque | y | que ", f) if m.start() >= 20]
        if not cortes:
            f = f[:ancho].rsplit(" ", 1)[0]
            break
        signos = [c for c in cortes if c <= ancho and f[c] in ",;:"]   # primero la puntuación
        f = f[:max(signos or [c for c in cortes if c <= ancho] or cortes[:1])]
    f = _re.sub(r"(\s+(en|de|del|a|al|con|por|para|y|que|el|la|los|las|un|una|su|sus))+$", "", f.strip(" ,;:"), flags=_re.I)
    return f[:1].upper() + f[1:]


def _frases_cortas(covers):
    """(título corto, resto) sacados de lo que se oye, sin dejar artículos o preposiciones colgando."""
    def limpia(t, ancho):
        t = t.strip(" ,.;:¿?¡!\"“”")
        t = _re.sub(r"^(pero|y|sin embargo)[ ,]+", "", t, flags=_re.I)
        corto = __import__("textwrap").shorten(t, ancho, placeholder="…")
        base = _re.sub(r"(\s+(en|de|del|a|al|con|por|para|y|que|el|la|los|las|un|una|su|sus))+(?=…|$)", "", corto, flags=_re.I)
        return base[:1].upper() + base[1:]
    covers = _sin_cola(covers)
    partes = [p for p in _re.split(r"[.:;,?!]+", covers) if len(p.split()) >= 3] or [covers]
    cabe = [p for p in partes if len(p.strip()) <= 34]
    titulo = max(cabe, key=len) if cabe else partes[0]
    inicio = [covers[:m.start()] for m in _re.finditer(r"[,;:]", covers) if 10 <= m.start() <= 34]
    if not cabe and inicio:          # ningún trozo cabe: el arranque de la oración hasta una coma
        titulo = inicio[-1]
    resto = _re.sub(r"\s+", " ", covers.replace(titulo, " ")).strip(" ,.;:")
    resto = _re.sub(r"([.:;,?!])(?:\s*[,.;:])+", r"\1", resto)          # sin ". ," donde estaba el título
    resto = _re.sub(r"([.?!] )(\w)", lambda m: m[1] + m[2].upper(), resto)
    resto = _re.sub(r"[,;]?\s*\b(?:y|pero)\b\s*(?=[,.;]|$)", "", resto, flags=_re.I).strip(" ,.;:")   # "pero" huérfano
    if len(resto) > 90:
        resto = _idea_completa(resto, 90)
    if not resto and len(titulo) > 34:   # una sola oración larga: que el título y la bajada no se repitan
        corte = max(titulo.rfind(c, 12, 39) for c in (" que ", " en ", " junto ", " para "))
        if corte < 0:
            corte = titulo.rfind(" ", 12, 35)
        if corte > 0:
            titulo, resto = titulo[:corte].strip(), titulo[corte + 1:].strip()
    return limpia(titulo, 34), limpia(_re.sub(r"\s+", " ", resto) or titulo, 90)


def _tsx_con_foto(seg, carpeta, duration_f):
    """Vitral #17, Origami #20 y Cine negro #35: todos llevan la foto del personaje."""
    from PIL import Image
    aid = seg["atlas_id"]
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    todas = _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])
    foto = next((f for f in todas if f.name == seg.get("foto")), todas[seg["segment_id"] % len(todas)])
    img = Image.open(foto).convert("RGB")
    if aid == "#27":     # el grabado posteriza hacia el negro: se aclara antes (niveles + gamma)
        from PIL import ImageOps, ImageStat
        import math
        img = ImageOps.autocontrast(img, cutoff=1)
        media = ImageStat.Stat(img.convert("L")).mean[0] / 255
        g = min(1.0, max(0.4, math.log(0.62) / math.log(min(max(media, 0.05), 0.95))))   # media de gris -> 0,62
        img = img.point(lambda v: round(255 * (v / 255) ** g))
    img.save(public / "retrato.jpg", quality=92)
    nombre = _nombre_personaje(carpeta)
    covers = seg.get("covers_text", "")
    titulo, resto = _frases_cortas(covers)
    if aid == "#17":
        tpl, comp, props = "vitral_17.tsx", "Vitral17", dict(titulo=titulo, bajada=resto if len(resto.split()) >= 3 else nombre)
    elif aid == "#29":
        tpl, comp, props = "ukiyo_29.tsx", "Ukiyo29", dict(titulo=titulo, bajada=resto if len(resto.split()) >= 3 else nombre)
    elif aid == "#30":
        palabras = titulo.split()
        medio = max(1, len(palabras) // 2)
        cifra = _re.search(r"\b(19|20)\d\d\b", covers)
        tpl, comp, props = "deco_30.tsx", "Deco30", dict(
            izquierda=" ".join(palabras[:medio]), derecha=" ".join(palabras[medio:]) or nombre,
            placa=cifra.group(0) if cifra else nombre.split()[-1].upper(),
            bajada=nombre if cifra else nombre.split()[0])
    elif aid == "#34":
        tpl, comp, props = "neon_34.tsx", "Neon34", dict(titulo=titulo, nombre=nombre,
                                                        vertical=nombre.split()[-1].upper()[:8])
    elif aid in ("#01", "#03", "#13"):
        largas = sorted((w.strip(" ,.;:¿?¡!\"“”") for w in covers.split()), key=len, reverse=True)
        clave = max((w.strip("…") for w in titulo.split()), key=len)
        frase = resto if len(resto.split()) >= 3 else nombre
        if aid == "#01":
            tpl, comp, props = "ciencia_01.tsx", "Ciencia01", dict(titulo=titulo, clave=clave, dato=frase)
        elif aid == "#03":
            import zlib      # los círculos no caen en el mismo sitio en otro video ni en el siguiente plano
            tpl, comp, props = "brillo_03.tsx", "Brillo03", dict(titulo=titulo, clave=clave, final=nombre.split()[-1],
                                                                 forma=(zlib.crc32(carpeta.name.encode()) + seg.get("segment_id", 0)) % 8,
                                                                 tags=[w.upper()[:12] for w in list(dict.fromkeys(largas))[:3]])
            if _re.search(CTA, covers, _re.I):     # llamado a la acción: las acciones, no palabras sueltas
                props.update(titulo="Dale like y suscríbete", clave="suscríbete", tags=["DALE LIKE", "SUSCRÍBETE", "CAMPANITA"])
        else:
            tpl, comp, props = "pizarron_13.tsx", "Pizarron13", dict(titulo=titulo, ejemplo=frase, formula=nombre)
    elif aid in ("#05", "#27", "#28"):
        import textwrap
        frase = _re.sub(r"(\s*,)+", ",", resto if len(resto.split()) >= 3 else nombre)
        if aid == "#05":
            tpl, comp, props = "lowpoly_05.tsx", "LowPoly05", dict(titulo=titulo, bajada=frase)
        elif aid == "#27":
            tpl, comp, props = "linograbado_27.tsx", "Lino27", dict(titulo=titulo, firma=nombre,
                                                                bajada=textwrap.shorten(frase, 60, placeholder="…"))
        else:
            cifra = _re.search(r"\d+", covers)
            tpl, comp, props = "bauhaus_28.tsx", "Bauhaus28", dict(titulo=titulo, datos=frase,
                                                                  numero=cifra.group(0) if cifra else nombre.split()[-1])
    elif aid in ("#31", "#32", "#33"):
        frase = _re.sub(r"(\s*,)+", ",", resto if len(resto.split()) >= 3 else nombre)
        apellido = nombre.split()[-1]
        if aid == "#31":
            cifra = _re.search(r"\b(19|20)\d\d\b", covers)
            tpl, comp, props = "psico_31.tsx", "Psico31", dict(titulo=titulo, bajada=frase,
                                                              centro=cifra.group(0) if cifra else apellido)
        elif aid == "#32":
            tpl, comp, props = "carta_32.tsx", "Carta32", dict(titulo=titulo, bajada=frase, estrella=apellido)
        else:
            tpl, comp, props = "agujero_33.tsx", "Agujero33", dict(titulo=titulo, remate=apellido, etiqueta=nombre)
    elif aid in ("#36", "#37", "#40", "#42"):
        import textwrap
        frase = _re.sub(r"(\s*,)+", ",", resto if len(resto.split()) >= 3 else nombre)
        apellido = nombre.split()[-1].upper()
        anio = _re.search(r"\b(19|20)\d\d\b", covers)
        if aid == "#36":
            tpl, comp, props = "termica_36.tsx", "Termica36", dict(titulo=titulo, alerta=f"DETECTADO: {apellido}",
                                                                  clave=max((w.strip("…") for w in titulo.split()), key=len))
        elif aid == "#37":
            tpl, comp, props = "synth_37.tsx", "Synth37", dict(titulo=titulo, bajada=anio.group(0) if anio else nombre)
        elif aid == "#40":
            tpl, comp, props = "terminal_40.tsx", "Terminal40", dict(
                titulo=titulo, lineas=textwrap.wrap(frase, 38)[:3], final=f"ARCHIVO {anio.group(0) if anio else apellido}")
        else:
            tpl, comp, props = "arcade_42.tsx", "Arcade42", dict(titulo=titulo, jugador=nombre.upper(),
                                                                final=anio.group(0) if anio else apellido)
    elif aid == "#20":
        tpl, comp, props = "origami_20.tsx", "Origami20", dict(titulo=titulo, bajada=nombre, palabra=nombre.upper())
    else:
        dudoso = _re.search(r"\?|nadie sabe|acus|investig|denunci|misterio|silencio", covers, _re.I)
        tpl, comp, props = "noir_35.tsx", "Noir35", dict(titulo=titulo, remate=nombre,
                                                          sello="Sin resolver" if dudoso else "Expediente")
    props["foto"] = "retrato.jpg"
    props.update(seg.get({"#36": "termica", "#37": "synth", "#40": "terminal", "#42": "arcade", "#31": "psico", "#32": "carta", "#33": "agujero", "#05": "lowpoly", "#27": "lino", "#28": "bauhaus", "#01": "ciencia", "#03": "brillo", "#13": "pizarron", "#17": "vitral", "#20": "origami", "#29": "ukiyo", "#30": "deco", "#34": "neon",
                          "#35": "noir"}[aid], {}))
    return (_plantilla(tpl) + f"\n\nconst PROPS = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            f"export const MetroComp: React.FC = () => <{comp} {{...PROPS}} />;\n")


def _video_plano(seg, carpeta, segundos):
    """Fondo en video: clips de YT que no estén en el relleno, unidos hasta cubrir el plano."""
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    meta_p = carpeta / "metadata.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    registro = carpeta / "05-montaje" / "clips_en_planos.json"   # armar_relleno.py no los repite
    usados = json.loads(registro.read_text()) if registro.exists() else {}
    fuera = set(meta.get("clips_order", [])) | set(meta.get("deleted_yt_clips", {})) | set(meta.get("rejected_yt_clips", {}))
    fuera |= {n for k, v in usados.items() if k != str(seg["segment_id"]) for n in v}
    clips = [f for f in sorted((carpeta / "clips").glob("*.mp4")) if not f.name.startswith("foto_") and f.name not in fuera]
    import armar_relleno
    if not armar_relleno.es_de_riqueza(carpeta):      # sin carros, relojes ni yates detrás del plano: solo tomas en que se comprobó que sale gente; si no hay, su foto
        import tramos_protagonista as tp
        def gente(c):
            mirado, desde, largo = tp.origen(c)
            return bool(mirado) and all(any(abs(t - x) <= tp.PASO for x in mirado.get("segundos", [])) for t in range(int(desde), int(desde + largo) + 1)) and tp.sale(mirado, desde, desde + largo) is not False
        clips = [c for c in clips if gente(c)]
    if not clips:
        return _foto(seg, carpeta)
    elegidos, total, i = [], 0.0, seg["segment_id"] % len(clips)
    while total < segundos + 0.5 and len(elegidos) < len(clips):
        c = clips[(i + len(elegidos)) % len(clips)]
        total += float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                "-of", "csv=p=0", str(c)]))
        elegidos.append(c)
    lista = public / "lista.txt"
    lista.write_text("".join(f"file '{c.resolve()}'\n" for c in elegidos))
    import clip_texto      # en espejo solo si en ninguno se lee una letra
    espejo = "hflip," if all(clip_texto.puede_voltear(c) for c in elegidos) else ""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-an",
                    "-vf", espejo + "scale=1320:742:force_original_aspect_ratio=increase,crop=1280:720,eq=saturation=1.06:brightness=0.02,fps=30",
                    "-c:v", "libx264", "-crf", "20", str(public / "fondo.mp4")], check=True)
    usados[str(seg["segment_id"])] = [c.name for c in elegidos]
    registro.parent.mkdir(exist_ok=True)
    registro.write_text(json.dumps(usados, indent=1))
    return "fondo.mp4"


def forma_cifra(carpeta, seg):
    """Forma de la cifra gigante: se turnan en orden, sin repetir la anterior. Billetes y cheque solo con dinero."""
    from agregar_planos import unidad
    tl = carpeta / "05-montaje" / "timeline.json"
    todos = json.loads(tl.read_text())["visual_timeline"] if tl.exists() else []
    cifras = sorted((x for x in todos if x.get("atlas_id") == "V02"), key=lambda x: x["start_seconds"])
    if seg["segment_id"] not in [x["segment_id"] for x in cifras]:
        cifras = [seg]
    k, antes = zlib.crc32(carpeta.name.encode()), None
    for x in cifras:
        formas = (0, 1, 2, 3, 4, 5) if _re.search(r"\$|PESOS|EUROS", unidad(x.get("covers_text", ""))) else (0, 1, 2, 4)
        forma = formas[k % len(formas)]
        if forma == antes:
            k += 1
            forma = formas[k % len(formas)]
        if x["segment_id"] == seg["segment_id"]:
            return forma
        antes, k = forma, k + 1


def _tsx_vidrush(seg, carpeta, duration_f):
    from PIL import Image
    from agregar_planos import ANIO, CIFRA, gigante, unidad
    covers = seg.get("covers_text", "")
    aid = seg["atlas_id"]
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    nombre = _nombre_personaje(carpeta)
    partes = nombre.upper().split()
    anio = _re.search(ANIO, covers)
    video = _video_plano(seg, carpeta, duration_f / 30)
    if aid == "V02":
        comp, props = "Anio", dict(anio=seg.get("frase") or gigante(covers), unidad=unidad(covers), forma=forma_cifra(carpeta, seg))
    elif aid == "V03":
        cifra = _re.search(CIFRA, covers, _re.I)
        texto = seg.get("frase") or (cifra.group(0) if cifra else _frases_cortas(covers)[0])
        comp, props = "Etiqueta", dict(texto=texto.strip(" .,;").upper(), color=("#8b3df0", "#2563eb", "#e8590c")[seg["segment_id"] % 3])
    else:
        fotos = _fotos(carpeta)
        for k, destino in enumerate(("a.jpg", "b.jpg")):
            im = Image.open(fotos[(seg["segment_id"] + k) % len(fotos)]).convert("RGB")
            im.save(public / destino, quality=92)
        idea = seg.get("frase") or _frases_cortas(covers)[0]
        idea = _re.sub(r"(\s+(en|de|del|a|al|con|por|para|y|que|el|la|los|las|un|una|su|sus|desde|hasta))+$", "", __import__("textwrap").shorten(idea, 24, placeholder=""), flags=_re.I).upper()
        comp, props = "Collage", dict(
            izq=dict(foto="a.jpg", arriba=partes[0], grande=partes[-1], abajo=anio.group(0) if anio else ""),
            der=dict(foto="b.jpg", arriba=partes[-1], grande=partes[0], abajo=idea))
    props["video"] = video
    return (_plantilla("vidrush.tsx") + "\n\nconst PROPS = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            f"export const MetroComp: React.FC = () => <{comp} {{...PROPS}} />;\n")


def _tsx_sumie(seg, carpeta, duration_f):
    covers = seg.get("covers_text", "").strip(" ,.;")
    nombre = _nombre_personaje(carpeta)
    antes, sep, despues = covers.partition(":")
    anuncio = _re.search(r"(el|la) [\w]+ que nadie \w+", antes, _re.I)
    titulo = anuncio.group(0) if anuncio else nombre
    frase = (despues if sep else covers).strip(" ,.;")
    frase = __import__("textwrap").shorten(frase, 90, placeholder="…")
    props = dict(titulo=titulo, frase=frase[0].upper() + frase[1:],
                 sello="".join(p[0] for p in nombre.split()[:3]), foto="retrato.jpg")
    from PIL import Image
    public = carpeta / "_trabajo" / f"seg{seg['segment_id']:02d}" / "remotion" / "public"
    todas = _aptas(carpeta, [f for sub in ("fotos_protagonista", "imagenes") for f in sorted((carpeta / sub).glob("*"))
             if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".avif")])
    Image.open(todas[seg["segment_id"] % len(todas)]).convert("RGB").save(public / "retrato.jpg", quality=92)
    props.update(seg.get("sumie", {}))
    tpl = _plantilla("sumie_18.tsx")
    return (tpl + "\n\nconst PROPS: Sumie18Props = " + json.dumps(props, ensure_ascii=False) + ";\n"
            f"export const FPS = 30;\nexport const DURACION_F = {duration_f};\n"
            "export const MetroComp: React.FC = () => <Sumie18 {...PROPS} />;\n")


def sin_oir(titular, texto):
    """Palabras del titular que no se oyen dentro del segmento (se adelantarían o serían inventadas)."""
    import unicodedata
    plano = lambda t: [w for w in _re.findall(r"[a-z]{4,}", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())]
    oidas = {w[:5] for w in plano(texto)}
    return [w for w in plano(titular) if w[:5] not in oidas]


def _huella_plano(seg, carpeta):
    """Qué dice y cómo se ve este plano. El nombre del clip solo lleva el segundo de inicio: sin esto, al rehacer el timeline
    un clip viejo con el mismo segundo y duración parecida se reusaba aunque mostrara OTRO texto."""
    import hashlib
    base = json.dumps([seg.get("covers_text", ""), seg.get("atlas_id", ""), seg.get("atlas_style", ""), seg.get("plano_tipo", ""),
                       seg.get("ia_prompt", ""), *([seg["variante"]] if seg.get("variante") else []), *(["paginas_v2"] if seg.get("atlas_id") == "#26" else []), *([seg["texto_grande"], seg.get("vuelta", 0)] if seg.get("texto_grande") else [])], ensure_ascii=False)
    look = __import__("estilos").look(carpeta)      # si cambia el estilo copiado, el plano se dibuja de nuevo
    base += json.dumps(look, sort_keys=True) if look else ""
    return hashlib.sha1(base.encode()).hexdigest()[:16]


def render_segment(seg, carpeta, key):
    ok, seg_id, info = _render_segment(seg, carpeta, key)
    if ok:
        try:
            (carpeta / "03-imagenes" / f"plano_animado_{seg_id:02d}.huella").write_text(_huella_plano(seg, carpeta))
        except Exception:
            pass
    return ok, seg_id, info


def _render_segment(seg, carpeta, key):
    seg_id    = seg["segment_id"]
    atlas_id  = seg.get("atlas_id", "")
    duration  = seg.get("duration", 6.0)
    img_dir   = carpeta / "03-imagenes"
    out_mp4   = img_dir / f"plano_animado_{seg_id:02d}.mp4"
    seg_dir   = carpeta / "_trabajo" / f"seg{seg_id:02d}" / "remotion"

    _hf = out_mp4.with_suffix(".huella")
    if out_mp4.exists() and not (_hf.exists() and _hf.read_text().strip() == _huella_plano(seg, carpeta)):
        print(f"  ↻ SEG {seg_id}: el clip guardado no es de este texto/estilo → se renderiza de nuevo", flush=True)
        _bk = carpeta / "_backup_planos"; _bk.mkdir(exist_ok=True)
        out_mp4.rename(_bk / f"{out_mp4.stem}_{int(__import__('time').time())}.mp4")
    if out_mp4.exists():
        # el caché solo vale si el clip dura lo que el hueco: si el plano se alargó en el timeline, se vuelve a renderizar
        try:
            _d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                "-of", "csv=p=0", str(out_mp4)]))
        except Exception:
            _d = None
        if _d is None or _d >= float(duration) - 0.15:
            return True, seg_id, "cached"
        print(f"  ↻ SEG {seg_id}: el clip dura {_d:.1f}s y el hueco {float(duration):.1f}s → se renderiza de nuevo", flush=True)

    if atlas_id == "V07":   # recorrido continuo: plantilla y datos propios (tramo_continuo.py)
        import tramo_continuo
        ok, error = tramo_continuo.render(seg, carpeta, out_mp4)
        return (True, seg_id, "recorrido continuo") if ok else (False, seg_id, f"render_error {error}")

    seg_dir.mkdir(parents=True, exist_ok=True)
    (seg_dir / "public").mkdir(exist_ok=True)

    import plano_piezas, temas_video        # foto + frase: diseño propio de este video
    if temas_video.aplica(seg, carpeta, plano_piezas.PIELES):
        solo = seg.get("texto_grande")
        foto = None if solo else _pick_foto(seg, carpeta, seg_dir / "public")[0]
        if foto or solo:
            __import__("estilos").fotos_en_gris(seg_dir / "public", carpeta)
            piel, reparto = temas_video.piel_y_reparto(seg, carpeta)
            ok, info = plano_piezas.render(seg, carpeta, out_mp4, None if solo else seg_dir / "public" / foto,
                                           solo or temas_video.titular(seg, carpeta, sin_oir) or _frases_cortas(seg.get("covers_text", ""))[0], piel=piel, reparto=reparto)
            if ok:
                return True, seg_id, info
            print(f"  [SEG {seg_id:02d}] ⚠ diseño propio falló, va la plantilla de siempre: {info}")

    # 1. Generar imagen de fondo si aplica
    bg_filename = None
    if atlas_id in STYLES_NEED_BG or seg.get("plano_tipo") in PLANO_TIPOS_NEED_BG:
        bg_prompt = build_bg_prompt(seg)
        if bg_prompt:
            bg_filename = f"bg_seg{seg_id:02d}.jpg"
            bg_path     = seg_dir / "public" / bg_filename
            if not bg_path.exists():
                ok = _generate_bg_image(bg_prompt, bg_path, key)
                if not ok:
                    print(f"  [SEG {seg_id:02d}] ⚠ imagen fondo fallida — continúa sin fondo")
                    bg_filename = None

    # 1b. Foto real del protagonista si el estilo la exige
    foto_filename = None
    if atlas_id in STYLES_NEED_PHOTO:
        foto_filename, pos = _pick_foto(seg, carpeta, seg_dir / "public")
        seg["_pos_foto"] = pos
        if not foto_filename:
            # Respaldo: foto de prensa generada con AI33 (escena, sin nombrar a la persona real)
            foto_filename = f"foto_seg{seg_id:02d}.jpg"
            fp = seg_dir / "public" / foto_filename
            prompt = (f"Fotografía de prensa documental en blanco y negro, de época, que ilustra esta noticia: "
                      f"{seg.get('covers_text','')[:160]}. Plano medio, grano de película, alto contraste, "
                      "estilo fotoperiodismo clásico. Sin texto ni logos.")
            if fp.exists() or _generate_bg_image(prompt, fp, key):
                seg["_pos_foto"] = "50% 20%"
            else:
                return True, seg_id, "SIN FOTO y AI33 falló → no se renderiza, queda libre para clip YT"

    # Titular: corto y redactado con lo que se oye en ESTE segmento; nunca una frase fija
    if atlas_id == "#26":
        titular = seg.get("periodico", {}).get("titular", "").strip()
        if not titular or len(titular) > 32:
            return False, seg_id, f"FALTA TITULAR (máx. 32 caracteres) para: {seg.get('covers_text','')}"
        adelantadas = sin_oir(titular, seg.get("covers_text", ""))
        if adelantadas:
            return False, seg_id, f"TITULAR con palabras que no se oyen en el segmento ({', '.join(adelantadas)}): {seg.get('covers_text','')}"

    # Sin plantilla propia no se renderiza: nada de caer en tipografía cinética
    if seg.get("plano_tipo") != "pregunta" and atlas_id not in ("V01", "V02", "V03", "V04", "V05", "V06", "#36", "#37", "#40", "#42", "#01", "#03", "#05", "#27", "#28", "#31", "#32", "#33", "#36", "#37", "#40", "#42", "#07", "#08", "#09", "#10", "#11", "#12", "#13", "#14", "#15", "#16", "#17", "#18", "#19", "#20", "#21", "#22", "#23", "#26", "#29", "#30", "#34", "#35"):
        return False, seg_id, f"FALTA PLANTILLA {atlas_id} ({seg.get('atlas_style')})"

    if not _fotos(carpeta):
        return False, seg_id, f"FALTAN FOTOS: poné fotos del personaje en {carpeta}/fotos_protagonista/"

    # 2. Generar TSX
    _TURNO.k = _turno(seg, carpeta)
    tsx = build_tsx(seg, bg_filename, foto_filename, carpeta)
    from variar import capa, en_espejo, entrada, plano_fuerte, variar, version        # cada video, sus colores y su textura
    giro, camara = version(seg.get("variante") or carpeta.name)
    if atlas_id == "V04":      # mapa de aspecto real: sus colores (agua azul, pin rojo) no se giran
        giro = 0
    import estilos as _est
    con_estilo = _est.look(carpeta) is not None
    if con_estilo and atlas_id != "V04":      # el estilo copiado manda: sus colores en lugar del giro propio del video
        tsx = _est.pintar(tsx, carpeta)
        giro = 0
    import random as _az   # colores y textura fijos por video; la cámara y la entrada se sortean en cada plano
    from variar import CAMARAS, ENTRADAS
    tsx = variar(tsx, giro, _az.randrange(len(CAMARAS)), gris=seg.get("atlas_id") == "#26", lado=_az.randrange(len(ENTRADAS)), fuerte=plano_fuerte(carpeta, seg_id),
                 revelado=(_TURNO.k + int(_SEMILLA, 16)) % 5 if atlas_id in ("#26", "#10") else None,
                 textura=None if atlas_id == "V04" else 0 if con_estilo else capa(seg.get("variante") or carpeta.name),
                 espejo=en_espejo(seg.get("variante") or carpeta.name, seg_id, atlas_id))
    (seg_dir / "Composition.tsx").write_text(tsx)
    _est.fotos_en_gris(seg_dir / "public", carpeta)

    # 3. index.tsx
    (seg_dir / "index.tsx").write_text(f'''import {{registerRoot}} from "remotion";
import {{MetroComp, FPS, DURACION_F}} from "./Composition";
import {{Composition}} from "remotion";
export const RemotionRoot=()=>(<Composition id="Composition" component={{MetroComp}} durationInFrames={{DURACION_F}} fps={{FPS}} width={{1920}} height={{1080}}/>);
registerRoot(RemotionRoot);
''')

    # 3b. Symlink node_modules desde seg02 si no existe
    nm = seg_dir / "node_modules"
    if not nm.exists():
        base_nm = TEMPLATES_DIR / "_base" / "node_modules"
        base_pkg = TEMPLATES_DIR / "_base" / "package.json"
        if base_nm.exists():
            nm.symlink_to(base_nm)
        if base_pkg.exists() and not (seg_dir / "package.json").exists():
            import shutil as _sh
            _sh.copy2(str(base_pkg), str(seg_dir / "package.json"))

    # 4. Render (un plano lento se reintenta con más tiempo; nunca tumba a los demás)
    for limite in (600, 1200):
        try:
            result = subprocess.run(
                ["npx", "remotion", "render", "index.tsx", "Composition",
                 str(out_mp4), "--overwrite", "--scale=0.6666666666666666", "--bundle-cache=false", "--timeout=120000"],
                cwd=str(seg_dir),
                capture_output=True, text=True, timeout=limite
            )
            break
        except subprocess.TimeoutExpired:
            print(f"  [SEG {seg_id:02d}] ⏱ pasó de {limite // 60} min")
    else:
        return False, seg_id, "render_timeout"
    if result.returncode != 0:
        lento = "sin avanzar" in result.stderr or "el navegador no abrió" in result.stderr      # el aviso de versiones de Remotion tapaba la causa de verdad
        causa = [l.strip() for l in result.stderr.splitlines() if _re.search(r"error|failed|cannot|exception", l, _re.I) and not _re.search(r"Type errors|Failed renders|hooks not", l)]
        print(f"  [SEG {seg_id:02d}] ✗ " + ("no avanzaba (Mac muy cargado)" if lento else " | ".join(causa[-3:])[:400] or result.stderr[-400:]))
        return False, seg_id, "render_error (lento)" if lento else "render_error"

    size_kb = out_mp4.stat().st_size // 1024
    return True, seg_id, f"{size_kb}KB"


def _generate_bg_image(prompt, out_path, key):
    """Genera imagen con AI33 Pro v3 y la guarda en out_path."""
    try:
        body = json.dumps({"prompt": prompt, "resolution": "2K", "aspect_ratio": "16:9", "generations_count": 1}).encode()
        req  = urllib.request.Request("https://api.ai33.pro/v3/image", data=body,
               headers={"xi-api-key": key, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            resp = json.loads(r.read())
        if not resp.get("success"):
            return False
        task_id = resp["task_id"]

        # Poll
        for _ in range(30):
            time.sleep(4)
            req2 = urllib.request.Request(f"https://api.ai33.pro/v3/task/{task_id}",
                   headers={"xi-api-key": key})
            with urllib.request.urlopen(req2, timeout=30) as r:
                poll = json.loads(r.read())
            status = poll.get("data", {}).get("status", "")
            if status == "done":
                images = poll["data"]["metadata"].get("result_images", [])
                if not images: return False
                img_url = images[0]["imageUrl"]
                subprocess.run(["curl", "-s", "-L", "-o", str(out_path), img_url], check=True)
                # Convertir webp → jpg si es necesario
                if str(out_path).endswith(".jpg") and out_path.read_bytes()[:4] == b'RIFF':
                    tmp = str(out_path).replace(".jpg", ".webp")
                    out_path.rename(tmp)
                    subprocess.run(["python3", "-c",
                        f"from PIL import Image; Image.open('{tmp}').save('{out_path}','JPEG',quality=92)"],
                        check=True)
                return True
            if status == "error":
                return False
        return False
    except Exception as e:
        print(f"    AI33 error: {e}")
        return False


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("carpeta", help="Carpeta del personaje (ej. riqueza/omar_vizquel)")
    parser.add_argument("--seg",     type=int, default=None, help="Solo el segmento N")
    parser.add_argument("--workers", type=int, default=3,    help="Renders en paralelo (default:3)")
    args = parser.parse_args()

    carpeta = Path("/Users/anyelocuesta/Downloads/Canales") / args.carpeta
    tl_path = carpeta / "05-montaje" / "timeline.json"
    key_path = Path.home() / ".ai33_key"

    if not tl_path.exists():
        sys.exit(f"[ERROR] No existe {tl_path}")
    if not key_path.exists():
        sys.exit("[ERROR] No se encontró ~/.ai33_key")

    key = key_path.read_text().strip()
    tl  = json.load(open(tl_path))

    segs = [s for s in tl["visual_timeline"] if s.get("type") == "plano_animado" and "ficha" not in s]  # las fichas: fichas_datos.py
    if args.seg:
        segs = [s for s in segs if s["segment_id"] == args.seg]

    print(f"\n{'='*60}")
    print(f"  generar_clips_remotion — {carpeta.name}")
    print(f"  Segmentos: {len(segs)} | Workers: {args.workers}")
    print(f"{'='*60}\n")

    if any(s.get("atlas_id") in ("#36", "#37", "#40", "#42", "#01", "#03", "#05", "#27", "#28", "#31", "#32", "#33", "#13", "#16", "#17", "#18", "#20", "#21", "#22", "#23", "#26", "#29", "#30", "#34", "#35") for s in segs) and not asegurar_fotos(carpeta):
        print(f"⚠ SIN FOTOS del personaje (ni en la carpeta, ni en Downloads/Varios/personajes, ni en Brave): los planos que las usan fallan, los demás se hacen igual. Pon fotos en {carpeta}/fotos_protagonista/")

    ok_count, fallidos = 0, []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = {ex.submit(render_segment, s, carpeta, key): s for s in segs}
        for fut in as_completed(futures):
            ok, seg_id, info = fut.result()
            status = "✓" if ok else "✗"
            print(f"  {status} SEG {seg_id:02d}  {info}")
            if ok: ok_count += 1
            else: fallidos.append(futures[fut])

    for s in fallidos:          # segunda pasada, de uno en uno (Mac cargado o dormido)
        ok, seg_id, info = render_segment(s, carpeta, key)
        print(f"  {'✓' if ok else '✗'} SEG {seg_id:02d} (reintento) {info}")
        if ok: ok_count += 1

    print(f"\n{'='*60}")
    print(f"  Listos: {ok_count}/{len(segs)}")
    print(f"{'='*60}\n")
    if len(segs) - ok_count > len(segs) / 3:      # uno suelto no detiene el video; si faltan muchos, algo anda mal y el paso no puede salir en verde
        sys.exit(f"✗ Faltan {len(segs) - ok_count} de {len(segs)} planos animados")

if __name__ == "__main__":
    main()

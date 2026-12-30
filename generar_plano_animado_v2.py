#!/usr/bin/env python3
"""
generar_plano_animado_v2.py — Genera clips Remotion para segmentos plano_animado.

Fondo: negro cuadriculado (HyperFrames style).
Si covers_text empieza con "CIUDAD, AÑO" → animación de ubicación desde arriba.
Beats: recorrido con palabras acumuladas en puntos.

Uso:
  python3 generar_plano_animado_v2.py <carpeta_personaje>  [--seg seg06,seg07]
"""

import sys, json, re, pathlib, subprocess, shutil, textwrap

CANALES = pathlib.Path(__file__).parent
RIQUEZA = CANALES / "riqueza"

VERDE = "\033[92m"; ROJO = "\033[91m"; RESET = "\033[0m"; BOLD = "\033[1m"

LOCATION_RE = re.compile(
    r'^([A-ZÁÉÍÓÚÑÜ][a-zA-ZáéíóúñüÁÉÍÓÚÑÜ\s\-]+),?\s+(\d{4})\b', re.UNICODE
)

def detect_location(covers_text: str):
    """Retorna (ciudad, año) si covers_text empieza con 'Ciudad, YYYY'."""
    m = LOCATION_RE.match((covers_text or "").strip())
    if m:
        return m.group(1).strip(), m.group(2)
    return None, None

# Detecta traslados geográficos en covers_text: "nació en X", "se fue a Y", etc.
# Captura pares origen→destino cuando hay dos ciudades mencionadas
TRASLADO_RE = re.compile(
    r'(?:naci[oó] en|era de|viv[ií]a en)\s+([A-ZÁÉÍÓÚÑÜ][a-zA-ZáéíóúñüÁÉÍÓÚÑÜ\s\-]+?)(?:\s*[,\.;]|\s+(?:y|pero|hasta|y\s+luego|se\s+fue|se\s+mud[oó]|viaj[oó]|lleg[oó]))',
    re.UNICODE | re.IGNORECASE
)
DESTINO_RE = re.compile(
    r'(?:se\s+fue\s+a|se\s+mud[oó]\s+a|viaj[oó]\s+a|lleg[oó]\s+a|se\s+instal[oó]\s+en|termin[oó]\s+en|fue\s+a\s+vivir\s+a)\s+([A-ZÁÉÍÓÚÑÜ][a-zA-ZáéíóúñüÁÉÍÓÚÑÜ\s\-]+?)(?:\s*[,\.;]|$)',
    re.UNICODE | re.IGNORECASE
)

def detect_traslado(covers_text: str):
    """Detecta origen y destino de traslado geográfico en covers_text.
    Retorna (origen, destino) o (None, None).
    Ejemplos:
      "nació en Caracas, se fue a Miami" → ("Caracas", "Miami")
      "era de Bogotá. Viajó a Nueva York" → ("Bogotá", "Nueva York")
    """
    text = (covers_text or "").strip()
    origen_m = TRASLADO_RE.search(text)
    destino_m = DESTINO_RE.search(text)
    if origen_m and destino_m:
        return origen_m.group(1).strip().title(), destino_m.group(1).strip().title()
    return None, None


def _render_remotion(seg_dir_r: pathlib.Path, seg_id, carpeta: pathlib.Path):
    """Instala deps y renderiza un clip Remotion. Retorna Path del mp4 o None."""
    pkg = seg_dir_r / "package.json"
    if not pkg.exists():
        return None
    out_dir = carpeta / "03-imagenes"
    out_dir.mkdir(exist_ok=True)
    out_mp4 = out_dir / f"plano_animado_{seg_id:02d}.mp4"
    # Instalar solo si no existe node_modules
    nm = seg_dir_r / "node_modules"
    if not nm.exists():
        r = subprocess.run(["npm", "install", "--silent"], cwd=seg_dir_r, capture_output=True)
        if r.returncode != 0:
            print(f"  ⚠ npm install falló: {r.stderr.decode()[:200]}")
            return None
    r = subprocess.run([
        "npx", "remotion", "render", "index.tsx", "Composition",
        str(out_mp4.resolve()), "--overwrite"
    ], cwd=seg_dir_r, capture_output=True, timeout=120)
    if r.returncode != 0:
        print(f"  ⚠ remotion render falló: {r.stderr.decode()[:300]}")
        return None
    return out_mp4


def build_stat_src(seg_id, duration: float, display: str, label: str = "") -> dict:
    """Genera Remotion tsx para contador/cifra grande en pantalla."""
    fps = 30
    frames = int(duration * fps)
    tsx = f"""import {{AbsoluteFill, interpolate, Easing, useCurrentFrame}} from "remotion";

export const FPS = {fps};
export const DURACION_F = {frames};

export function StatComp() {{
  const frame = useCurrentFrame();
  const appear = interpolate(frame, [0, 20], [0, 1], {{
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const scale = interpolate(frame, [0, 20], [0.6, 1], {{
    easing: Easing.out(Easing.back(1.5)),
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const exit = interpolate(frame, [DURACION_F - 15, DURACION_F], [1, 0], {{
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const op = appear * exit;

  return (
    <AbsoluteFill style={{{{background: "#050505", alignItems: "center", justifyContent: "center"}}}}>
      <div style={{{{
        opacity: op,
        transform: `scale(${{scale}})`,
        textAlign: "center",
        fontFamily: "'Arial Black', 'Impact', sans-serif",
      }}}}>
        <div style={{{{
          fontSize: 180,
          fontWeight: 900,
          color: "#C9A84C",
          lineHeight: 1,
          textShadow: "0 0 60px rgba(201,168,76,0.5)",
          letterSpacing: "-4px",
        }}}}>{display}</div>
        <div style={{{{
          fontSize: 36,
          color: "rgba(255,255,255,0.6)",
          marginTop: 20,
          letterSpacing: "6px",
          textTransform: "uppercase",
        }}}}>{{{json.dumps(label, ensure_ascii=False)}}}</div>
      </div>
    </AbsoluteFill>
  );
}}
"""
    root_tsx = """import {registerRoot} from "remotion";
import {StatComp, FPS, DURACION_F} from "./Composition";
import {Composition} from "remotion";

export const RemotionRoot = () => (
  <Composition id="Composition" component={StatComp}
    durationInFrames={DURACION_F} fps={FPS} width={1920} height={1080} />
);
registerRoot(RemotionRoot);
"""
    pkg = """{
  "name": "stat-anim",
  "version": "1.0.0",
  "scripts": {"build": "remotion render"},
  "dependencies": {"remotion": "4.0.548", "react": "18.2.0", "react-dom": "18.2.0"},
  "devDependencies": {"@remotion/cli": "4.0.548", "typescript": "5.4.5"}
}"""
    tsconfig = """{"compilerOptions":{"jsx":"react","module":"commonjs","target":"es6","strict":false}}"""
    return {
        "Composition.tsx": tsx,
        "index.tsx": root_tsx,
        "package.json": pkg,
        "tsconfig.json": tsconfig,
    }


def build_lista_src(seg_id, duration: float, items: list) -> dict:
    """Genera Remotion tsx para lista de propiedades apareciendo una por una."""
    fps = 30
    frames = int(duration * fps)
    n = max(len(items), 1)
    items_json = json.dumps(items, ensure_ascii=False)
    tsx = f"""import {{AbsoluteFill, interpolate, Easing, useCurrentFrame}} from "remotion";

export const FPS = {fps};
export const DURACION_F = {frames};
const ITEMS: string[] = {items_json};
const N = ITEMS.length;

function Item({{text, delay}}: {{text: string; delay: number}}) {{
  const frame = useCurrentFrame();
  const op = interpolate(frame, [delay, delay + 15], [0, 1], {{
    easing: Easing.out(Easing.cubic),
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const tx = interpolate(frame, [delay, delay + 15], [-40, 0], {{
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  return (
    <div style={{{{
      opacity: op,
      transform: `translateX(${{tx}}px)`,
      display: "flex", alignItems: "center", gap: 20,
      marginBottom: 28,
    }}}}>
      <div style={{{{
        width: 12, height: 12, borderRadius: "50%",
        background: "#C9A84C", flexShrink: 0,
      }}}}/>
      <span style={{{{
        fontSize: 80, fontWeight: 700,
        color: "#FFFFFF", fontFamily: "'Arial', sans-serif",
        textShadow: "0 2px 20px rgba(0,0,0,0.8)",
      }}}}>{{text}}</span>
    </div>
  );
}}

export function ListaComp() {{
  const perItem = Math.floor(DURACION_F / (N + 1));
  return (
    <AbsoluteFill style={{{{
      background: "linear-gradient(135deg, #050505 0%, #0A0A0A 100%)",
      padding: "80px 120px",
      justifyContent: "center",
    }}}}>
      <div style={{{{
        fontSize: 48, color: "#C9A84C", letterSpacing: "4px",
        textTransform: "uppercase", marginBottom: 56, fontWeight: 700,
      }}}}>Propiedades</div>
      {{ITEMS.map((item, i) => (
        <Item key={{i}} text={{item}} delay={{perItem * i}} />
      ))}}
    </AbsoluteFill>
  );
}}
"""
    root_tsx = """import {registerRoot} from "remotion";
import {ListaComp, FPS, DURACION_F} from "./Composition";
import {Composition} from "remotion";
export const RemotionRoot = () => (
  <Composition id="Composition" component={ListaComp}
    durationInFrames={DURACION_F} fps={FPS} width={1920} height={1080} />
);
registerRoot(RemotionRoot);
"""
    pkg = """{
  "name": "lista-anim",
  "version": "1.0.0",
  "dependencies": {"remotion": "4.0.548", "react": "18.2.0", "react-dom": "18.2.0"},
  "devDependencies": {"@remotion/cli": "4.0.548", "typescript": "5.4.5"}
}"""
    tsconfig = """{"compilerOptions":{"jsx":"react","module":"commonjs","target":"es6","strict":false}}"""
    return {
        "Composition.tsx": tsx,
        "index.tsx": root_tsx,
        "package.json": pkg,
        "tsconfig.json": tsconfig,
    }


def build_traslado_src(seg_id, duration: float, origen: str, destino: str) -> dict:
    """Genera Remotion tsx para traslado A → B con flecha animada."""
    fps = 30
    frames = int(duration * fps)
    tsx = f"""import {{AbsoluteFill, interpolate, Easing, useCurrentFrame}} from "remotion";

export const FPS = {fps};
export const DURACION_F = {frames};
const ORIGEN = "{origen}";
const DESTINO = "{destino}";

export function TrasladoComp() {{
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [15, DURACION_F - 15], [0, 1], {{
    easing: Easing.inOut(Easing.cubic),
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const exitOp = interpolate(frame, [DURACION_F - 15, DURACION_F], [1, 0], {{
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const origenOp = interpolate(frame, [0, 20], [0, 1], {{
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});
  const destinoOp = interpolate(frame, [DURACION_F * 0.5, DURACION_F * 0.7], [0, 1], {{
    extrapolateLeft: "clamp", extrapolateRight: "clamp"
  }});

  // Línea SVG que crece de izquierda a derecha
  const lineW = `${{progress * 60}}%`;

  return (
    <AbsoluteFill style={{{{
      background: "#050505",
      alignItems: "center",
      justifyContent: "center",
      opacity: exitOp,
    }}}}>
      <div style={{{{
        display: "flex", alignItems: "center",
        gap: 0, width: "80%",
        position: "relative",
      }}}}>
        {{/* Origen */}}
        <div style={{{{opacity: origenOp, textAlign: "center", minWidth: 320}}}}>
          <div style={{{{
            fontSize: 108, fontWeight: 900, color: "#FFFFFF",
            fontFamily: "'Arial Black', sans-serif",
            textShadow: "0 0 40px rgba(255,255,255,0.3)",
          }}}}>{origen}</div>
          <div style={{{{
            width: 16, height: 16, borderRadius: "50%",
            background: "#C9A84C", margin: "16px auto 0",
          }}}}/>
        </div>

        {{/* Línea + flecha */}}
        <div style={{{{
          flex: 1, height: 4, background: "rgba(201,168,76,0.2)",
          position: "relative", margin: "0 20px",
        }}}}>
          <div style={{{{
            position: "absolute", left: 0, top: 0,
            width: lineW, height: "100%",
            background: "#C9A84C",
            transition: "none",
          }}}}/>
          {{/* Punta de flecha */}}
          <div style={{{{
            position: "absolute",
            left: `calc(${{progress * 60}}% - 10px)`,
            top: "50%",
            transform: "translateY(-50%)",
            width: 0, height: 0,
            borderTop: "10px solid transparent",
            borderBottom: "10px solid transparent",
            borderLeft: "18px solid #C9A84C",
          }}}}/>
        </div>

        {{/* Destino */}}
        <div style={{{{opacity: destinoOp, textAlign: "center", minWidth: 280}}}}>
          <div style={{{{
            width: 16, height: 16, borderRadius: "50%",
            background: "#C9A84C", margin: "0 auto 16px",
          }}}}/>
          <div style={{{{
            fontSize: 108, fontWeight: 900, color: "#C9A84C",
            fontFamily: "'Arial Black', sans-serif",
            textShadow: "0 0 40px rgba(201,168,76,0.6)",
          }}}}>{destino}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
}}
"""
    root_tsx = """import {registerRoot} from "remotion";
import {TrasladoComp, FPS, DURACION_F} from "./Composition";
import {Composition} from "remotion";
export const RemotionRoot = () => (
  <Composition id="Composition" component={TrasladoComp}
    durationInFrames={DURACION_F} fps={FPS} width={1920} height={1080} />
);
registerRoot(RemotionRoot);
"""
    pkg = """{
  "name": "traslado-anim",
  "version": "1.0.0",
  "dependencies": {"remotion": "4.0.548", "react": "18.2.0", "react-dom": "18.2.0"},
  "devDependencies": {"@remotion/cli": "4.0.548", "typescript": "5.4.5"}
}"""
    tsconfig = """{"compilerOptions":{"jsx":"react","module":"commonjs","target":"es6","strict":false}}"""
    return {
        "Composition.tsx": tsx,
        "index.tsx": root_tsx,
        "package.json": pkg,
        "tsconfig.json": tsconfig,
    }


def build_remotion_src(seg_id: str, duration: float, beats: list,
                       ciudad: str, anio: str, anim_style: str = "") -> dict:
    """Genera los archivos .tsx y t.json para un segmento."""
    fps = 30
    fin = duration

    # t.json
    t_data = {b["label"].lower(): b["t_in"] for b in (beats or [])}
    t_data["fin"] = fin
    if ciudad:
        t_data["_ciudad"] = ciudad
        t_data["_anio"] = anio or ""

    # Camera.tsx — zoom pulse por beat + base pull-back
    beats_frames = [str(round(b["t_in"] * fps)) for b in (beats or [])]
    beats_arr = "[" + ",".join(beats_frames) + "]"
    camera_tsx = textwrap.dedent(f"""\
        import {{ interpolate, Easing }} from "remotion";
        import T from "./t.json";

        export const FPS = {fps};
        export const DURACION = (T as any).fin as number;

        const BEATS: number[] = {beats_arr};

        export function kenBurns(frame: number): {{ scale: number; tx: number; ty: number }} {{
          // Base: pull-back suave durante todo el clip
          const baseScale = interpolate(frame, [0, DURACION*FPS], [1.10, 1.0],
            {{extrapolateLeft:"clamp", extrapolateRight:"clamp"}});
          const baseTx = interpolate(frame, [0, DURACION*FPS], [-8, 8],
            {{extrapolateLeft:"clamp", extrapolateRight:"clamp"}});
          const baseTy = interpolate(frame, [0, DURACION*FPS], [5, -5],
            {{extrapolateLeft:"clamp", extrapolateRight:"clamp"}});

          // Pulse de zoom en cada beat
          let pulse = 0;
          for (const bf of BEATS) {{
            const p = interpolate(frame, [bf, bf+6, bf+28], [0, 0.07, 0],
              {{extrapolateLeft:"clamp", extrapolateRight:"clamp",
                easing: Easing.out(Easing.cubic)}});
            pulse += p;
          }}

          return {{ scale: baseScale + pulse, tx: baseTx, ty: baseTy }};
        }}
    """)

    # ── Composition para animation_style == "location" ──────────────────────
    if anim_style == "location":
        ciudad_up = (ciudad or "LUGAR").upper()
        pais_up   = ""  # puede enriquecerse después
        comp_tsx = textwrap.dedent(f"""\
        import React from "react";
        import {{ AbsoluteFill, useCurrentFrame, interpolate, Easing, staticFile, Img }} from "remotion";

        const FPS_L = {fps};
        const DUR_L = {fin};
        const CIUDAD = "{ciudad_up}";

        export const SegComp: React.FC = () => {{
          const frame = useCurrentFrame();
          const mapScale = interpolate(frame, [0, DUR_L*FPS_L*0.7], [0.28, 5.2],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.inOut(Easing.cubic)}});
          const mapTx = interpolate(frame, [30, DUR_L*FPS_L*0.7], [0, 15],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.inOut(Easing.cubic)}});
          const mapTy = interpolate(frame, [30, DUR_L*FPS_L*0.7], [0, 25],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.inOut(Easing.cubic)}});
          const hlOp = interpolate(frame, [DUR_L*FPS_L*0.55, DUR_L*FPS_L*0.7], [0,1],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const outlineOp = interpolate(frame % 90, [0,20,60,90], [0.6,1.0,0.8,0.6],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const dotR = interpolate(frame % 60, [0,30,60], [8,16,8],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const ciudadOp = interpolate(frame, [DUR_L*FPS_L*0.65, DUR_L*FPS_L*0.8], [0,1],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const ciudadSc = interpolate(frame, [DUR_L*FPS_L*0.65, DUR_L*FPS_L*0.8], [0,1],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.back)}});
          const exitOp = interpolate(frame, [DUR_L*FPS_L*0.9, DUR_L*FPS_L], [1,0],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const vig = interpolate(frame, [0,DUR_L*FPS_L*0.4], [55,80],
            {{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          return (
            <AbsoluteFill style={{{{background:"#000008",overflow:"hidden"}}}}>
              <div style={{{{
                position:"absolute",inset:0,
                transformOrigin:"50% 50%",
                transform:`scale(${{mapScale}}) translate(${{mapTx}}px,${{mapTy}}px)`,
                opacity:exitOp,
              }}}}>
                <Img src={{staticFile("mapa.jpg")}} style={{{{width:"100%",height:"100%",objectFit:"cover"}}}}/>
              </div>
              <svg width={{1920}} height={{1080}} viewBox="0 0 1920 1080"
                style={{{{position:"absolute",inset:0,opacity:hlOp*exitOp}}}}>
                <defs>
                  <filter id="yg"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
                </defs>
                <ellipse cx={{960}} cy={{500}} rx={{320}} ry={{110}} fill="rgba(255,210,0,0.08)"
                  transform="rotate(-18 960 500)"/>
                <ellipse cx={{960}} cy={{500}} rx={{320}} ry={{110}} fill="none"
                  stroke={{`rgba(255,205,0,${{outlineOp}})`}} strokeWidth={{5}}
                  filter="url(#yg)" transform="rotate(-18 960 500)"/>
                <circle cx={{960}} cy={{500}} r={{dotR*2.5}} fill="rgba(255,210,0,0.2)"/>
                <circle cx={{960}} cy={{500}} r={{dotR}} fill="rgba(255,210,0,0.9)"
                  stroke="rgba(255,255,255,0.9)" strokeWidth={{2}} filter="url(#yg)"/>
                <circle cx={{960}} cy={{500}} r={{4}} fill="#ffffff"/>
              </svg>
              <div style={{{{
                position:"absolute",left:"50%",top:580,
                transform:`translateX(-50%) scale(${{ciudadSc}})`,
                transformOrigin:"center top",
                opacity:ciudadOp*exitOp,whiteSpace:"nowrap",
              }}}}>
                <span style={{{{
                  fontSize:118,fontFamily:"'Arial Black','Impact',sans-serif",
                  fontWeight:900,color:"#ffffff",letterSpacing:"0.08em",
                  textShadow:"0 0 60px rgba(255,200,0,0.8),0 4px 30px rgba(0,0,0,1)",
                }}}}>{{CIUDAD}}</span>
              </div>
              <div style={{{{
                position:"absolute",inset:0,pointerEvents:"none",
                background:`radial-gradient(ellipse ${{vig}}% 60% at 50% 50%, transparent 20%, rgba(0,0,10,0.95) 100%)`,
              }}}}/>
            </AbsoluteFill>
          );
        }};
        """)
        return {
            "t.json":          json.dumps(t_data, indent=2, ensure_ascii=False),
            "Camera.tsx":      camera_tsx,
            "Composition.tsx": comp_tsx,
            "Root.tsx":        textwrap.dedent(f"""\
                import React from "react";
                import {{ Composition }} from "remotion";
                import {{ SegComp }} from "./Composition";
                export const RemotionRoot: React.FC = () => (
                  <Composition id="SegComp" component={{SegComp}}
                    durationInFrames={{Math.round({fin} * {fps})}} fps={{{fps}}}
                    width={{1920}} height={{1080}}/>
                );
                """),
            "index.ts":        'import { registerRoot } from "remotion";\nimport { RemotionRoot } from "./Root";\nregisterRoot(RemotionRoot);\n',
        }

    # Composition.tsx
    has_location = bool(ciudad)
    beats_list = json.dumps(beats or [])

    comp_tsx = textwrap.dedent(f"""\
        import React from "react";
        import {{ AbsoluteFill, useCurrentFrame, interpolate, Easing }} from "remotion";
        import {{ FPS, kenBurns }} from "./Camera";
        import T from "./t.json";

        const BEATS: Array<{{label:string; t_in:number}}> = {beats_list};
        const N = BEATS.length;

        const POSITIONS = [
          {{ x: 480,  y: 300 }},
          {{ x: 960,  y: 540 }},
          {{ x: 1440, y: 300 }},
          {{ x: 480,  y: 700 }},
          {{ x: 1440, y: 700 }},
        ].slice(0, N);

        // ── Fondo cuadriculado ──────────────────────────────────────────────
        const GridBg: React.FC = () => (
          <div style={{{{
            position: "absolute", inset: 0,
            backgroundColor: "#0D0D0D",
            backgroundImage: [
              "linear-gradient(rgba(42,42,42,0.75) 1px, transparent 1px)",
              "linear-gradient(90deg, rgba(42,42,42,0.75) 1px, transparent 1px)",
            ].join(","),
            backgroundSize: "60px 60px",
          }}}}/>
        );

        {"" if not has_location else '''
        // ── Animación ubicación ─────────────────────────────────────────────
        const LocationAnim: React.FC<{{frame:number}}> = ({{frame}}) => {
          const CIUDAD = (T as any)._ciudad as string || "";
          const ANIO   = (T as any)._anio   as string || "";
          // Entra en 0-40f, se queda hasta 90f, sale 90-120f
          const enterY  = interpolate(frame, [0,40],  [-200,0],  {extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.cubic)});
          const opacity = interpolate(frame, [0,20,90,120], [0,1,1,0], {extrapolateLeft:"clamp",extrapolateRight:"clamp"});
          if (opacity <= 0) return null;
          return (
            <div style={{
              position:"absolute", left:0, right:0,
              top: 300 + enterY,
              opacity,
              display:"flex", flexDirection:"column", alignItems:"center", gap:8,
            }}>
              {/* Cruz de coordenadas */}
              <svg width={80} height={80} viewBox="0 0 80 80" style={{marginBottom:8}}>
                <line x1={40} y1={0}  x2={40} y2={80} stroke="#e74c3c" strokeWidth={2} strokeDasharray="6 4"/>
                <line x1={0}  y1={40} x2={80} y2={40} stroke="#e74c3c" strokeWidth={2} strokeDasharray="6 4"/>
                <circle cx={40} cy={40} r={8} fill="none" stroke="#e74c3c" strokeWidth={2}/>
                <circle cx={40} cy={40} r={3} fill="#e74c3c"/>
              </svg>
              <span style={{
                fontSize:96, fontFamily:"'Arial Black',Impact,sans-serif",
                fontWeight:900, color:"#ffffff",
                textShadow:"0 0 30px rgba(231,76,60,0.9)",
                letterSpacing:"0.08em", textTransform:"uppercase",
              }}>{CIUDAD}</span>
              {ANIO && (
                <span style={{
                  fontSize:52, fontFamily:"'Courier New',monospace",
                  color:"#e74c3c", fontWeight:700, letterSpacing:"0.2em",
                }}>{ANIO}</span>
              )}
            </div>
          );
        };
        '''}

        // ── Frame de salida: 20f después del último beat ───────────────────
        const LAST_BEAT_F = N > 0 ? Math.round(BEATS[N-1].t_in * FPS) : 0;
        const EXIT_START  = LAST_BEAT_F + 20;  // empieza salida
        const EXIT_END    = EXIT_START + 18;    // todo fuera

        // ── Nodo del recorrido ──────────────────────────────────────────────
        const NodeLabel: React.FC<{{idx:number;label:string;anclaF:number;frame:number}}> = ({{idx,label,anclaF,frame}}) => {{
          const {{ x, y }} = POSITIONS[idx];
          const enterOp = interpolate(frame,[anclaF,anclaF+15],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const exitOp  = interpolate(frame,[EXIT_START,EXIT_END],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          const op = enterOp * exitOp;
          const slideY = interpolate(frame,[anclaF,anclaF+20],[30,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.out(Easing.back)}});
          const slideYOut = interpolate(frame,[EXIT_START,EXIT_END],[0,-40],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.in(Easing.quad)}});
          if (op <= 0.01) return null;
          return (
            <div style={{{{
              position:"absolute", left:x, top:y+slideY+slideYOut,
              transform:"translate(-50%,-50%)", opacity:op,
              background:"rgba(0,0,0,0.85)", padding:"12px 28px",
              borderRadius:12, border:"2px solid #e74c3c", whiteSpace:"nowrap",
            }}}}>
              <span style={{{{
                fontSize:76, fontFamily:"'Arial Black',Impact,sans-serif",
                fontWeight:900, color:"#ffffff", letterSpacing:"0.06em",
                textShadow:"0 0 18px rgba(231,76,60,0.7)",
              }}}}>{{label}}</span>
            </div>
          );
        }};

        // ── Líneas de conexión ──────────────────────────────────────────────
        const ConnLines: React.FC<{{frame:number}}> = ({{frame}}) => {{
          const exitOp = interpolate(frame,[EXIT_START,EXIT_END],[1,0],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
          return (
          <svg width={{1920}} height={{1080}} viewBox="0 0 1920 1080"
            style={{{{position:"absolute",inset:0,opacity:exitOp}}}}>
            {{BEATS.slice(1).map((_,i) => {{
              const anclaF = Math.round(BEATS[i+1].t_in * FPS);
              const p1 = POSITIONS[i], p2 = POSITIONS[i+1];
              if (!p1||!p2) return null;
              const prog = interpolate(frame,[anclaF,anclaF+25],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp",easing:Easing.inOut(Easing.quad)}});
              const op   = interpolate(frame,[anclaF,anclaF+10],[0,1],{{extrapolateLeft:"clamp",extrapolateRight:"clamp"}});
              if (op<=0) return null;
              const ex=p1.x+(p2.x-p1.x)*prog, ey=p1.y+(p2.y-p1.y)*prog;
              return (
                <g key={{i}} opacity={{op}}>
                  <line x1={{p1.x}} y1={{p1.y}} x2={{ex}} y2={{ey}}
                    stroke="#aaaaaa" strokeWidth={{2}} strokeDasharray="12 6"/>
                  {{prog>0.2 && <circle cx={{ex}} cy={{ey}} r={{7}} fill="#e74c3c"/>}}
                </g>
              );
            }})}}
          </svg>
          );
        }};

        // ── Composición principal ───────────────────────────────────────────
        export const SegComp: React.FC = () => {{
          const frame = useCurrentFrame();
          const kb = kenBurns(frame);
          const camTransform = `scale(${{kb.scale.toFixed(4)}}) translate(${{kb.tx.toFixed(2)}}px, ${{kb.ty.toFixed(2)}}px)`;
          return (
            <AbsoluteFill style={{{{overflow:"hidden"}}}}>
              <div style={{{{position:"absolute",inset:0,transformOrigin:"center center",transform:camTransform,willChange:"transform"}}}}>
              <GridBg/>
              {"<LocationAnim frame={frame}/>" if has_location else ""}
              {{N > 0 && (
                <>
                  <ConnLines frame={{frame}}/>
                  {{BEATS.map((b,i) => (
                    <NodeLabel key={{b.label}} idx={{i}} label={{b.label.toUpperCase()}}
                      anclaF={{Math.round(b.t_in*FPS)}} frame={{frame}}/>
                  ))}}
                </>
              )}}
              </div>{{/* end camera */}}
              {{/* Viñeta */}}
              <div style={{{{
                position:"absolute",inset:0,pointerEvents:"none",
                background:"radial-gradient(ellipse 90% 80% at 50% 50%, transparent 50%, rgba(0,0,0,0.6) 100%)",
              }}}}/>
            </AbsoluteFill>
          );
        }};
    """)

    # Root.tsx
    root_tsx = textwrap.dedent(f"""\
        import React from "react";
        import {{ Composition }} from "remotion";
        import {{ SegComp }} from "./Composition";
        import {{ DURACION, FPS }} from "./Camera";

        export const RemotionRoot: React.FC = () => (
          <Composition
            id="SegComp"
            component={{SegComp}}
            durationInFrames={{Math.round(DURACION * FPS)}}
            fps={{FPS}}
            width={{1920}}
            height={{1080}}
          />
        );
    """)

    # index.ts
    index_ts = 'import { registerRoot } from "remotion";\nimport { RemotionRoot } from "./Root";\nregisterRoot(RemotionRoot);\n'

    return {
        "t.json":          json.dumps(t_data, indent=2, ensure_ascii=False),
        "Camera.tsx":      camera_tsx,
        "Composition.tsx": comp_tsx,
        "Root.tsx":        root_tsx,
        "index.ts":        index_ts,
    }


def setup_remotion_dir(seg_dir: pathlib.Path, files: dict):
    """Inicializa directorio remotion con package.json + node_modules si no existe."""
    rem_dir = seg_dir / "remotion"
    src_dir = rem_dir / "src"
    src_dir.mkdir(parents=True, exist_ok=True)

    # Escribir archivos src
    for fname, content in files.items():
        (src_dir / fname).write_text(content, encoding="utf-8")

    # package.json si no existe
    pkg = rem_dir / "package.json"
    if not pkg.exists():
        pkg.write_text(json.dumps({
            "name": seg_dir.name,
            "version": "1.0.0",
            "dependencies": {"remotion": "4.0.548", "react": "18.3.1", "react-dom": "18.3.1"},
            "devDependencies": {"@remotion/bundler": "4.0.548", "@remotion/renderer": "4.0.548",
                                "@remotion/cli": "4.0.548", "typescript": "5.4.5"},
        }, indent=2))

    # npm install si no hay node_modules
    nm = rem_dir / "node_modules"
    if not nm.exists():
        print(f"  npm install en {rem_dir.name}...", end=" ", flush=True)
        r = subprocess.run(["npm", "install", "--legacy-peer-deps"],
                           cwd=str(rem_dir), capture_output=True, text=True)
        if r.returncode != 0:
            print(f"{ROJO}✗{RESET}\n{r.stderr[-300:]}")
            return False
        subprocess.run(["npm", "approve-scripts", "esbuild"],
                       cwd=str(rem_dir), capture_output=True)
        print(f"{VERDE}✓{RESET}")

    return True


def render_seg(seg_dir: pathlib.Path, duration: float) -> bool:
    rem_dir = seg_dir / "remotion"
    out_mp4 = rem_dir / "out" / f"{seg_dir.name}.mp4"
    out_mp4.parent.mkdir(exist_ok=True)

    r = subprocess.run([
        "./node_modules/.bin/remotion",
        "render", "src/index.ts", "SegComp", str(out_mp4),
        "--muted", "--video-bitrate=14M", "--timeout=90000",
    ], cwd=str(rem_dir), capture_output=True, text=True)

    if r.returncode != 0 or not out_mp4.exists():
        print(f"{ROJO}✗ render falló:\n{r.stderr[-600:]}{RESET}")
        return False
    return True


def mezclar_sfx(seg_dir: pathlib.Path, duration: float) -> bool:
    zumbidos = sorted((CANALES / "assets" / "sfx" / "zumbidos").glob("*.mp3")) or [CANALES / "assets" / "sfx" / "sfx_whoosh.mp3"]
    sfx = zumbidos[sum(seg_dir.name.encode()) % len(zumbidos)]
    mp4_in  = seg_dir / "remotion" / "out" / f"{seg_dir.name}.mp4"
    mp4_out = seg_dir / f"{seg_dir.name}.mp4"
    r = subprocess.run([
        "ffmpeg", "-y", "-i", str(mp4_in), "-i", str(sfx),
        "-filter_complex", "[1:a]volume=0.22[sfx];[sfx]apad[sfxp]",
        "-map", "0:v", "-map", "[sfxp]",
        "-t", str(duration), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
        str(mp4_out),
    ], capture_output=True, text=True)
    return r.returncode == 0


def main():
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)

    carpeta = pathlib.Path(sys.argv[1])
    if not carpeta.exists():
        sys.exit(f"{ROJO}✗ No existe: {carpeta}{RESET}")

    # Filtro de segmentos opcionales
    solo_segs = set()
    if "--seg" in sys.argv:
        idx = sys.argv.index("--seg")
        solo_segs = set(sys.argv[idx+1].split(","))

    tl_path = carpeta / "05-montaje" / "timeline.json"
    tl = json.loads(tl_path.read_text())

    segments = [s for s in tl["visual_timeline"]
                if s.get("type") == "plano_animado"]

    print(f"\n{BOLD}Plano Animado V2 — {carpeta.name} ({len(segments)} segs){RESET}\n")

    clip_paths = {}
    for s in segments:
        seg_id    = s["segment_id"]
        seg_dir_name = f"seg{int(seg_id):02d}"
        if solo_segs and seg_id not in solo_segs and seg_dir_name not in solo_segs:
            continue

        duration  = s["end_seconds"] - s["start_seconds"]
        beats     = s.get("animation_beats") or []
        covers    = s.get("covers_text", "")
        anim_style = s.get("animation_style", "")
        plano_tipo = s.get("plano_tipo", "")

        # location: usar ciudad del campo location_name o detectar desde covers_text
        if anim_style == "location":
            ciudad = s.get("location_name", "").replace("_", " ").title()
            anio   = ""
        else:
            ciudad, anio = detect_location(covers)

        # Auto-detectar traslado desde covers_text si plano_tipo no está seteado
        if not plano_tipo:
            t_origen, t_destino = detect_traslado(covers)
            if t_origen and t_destino:
                plano_tipo = "traslado"
                s["traslado_origen"] = t_origen
                s["traslado_destino"] = t_destino
                print(f"  🔍 traslado auto-detectado: {t_origen} → {t_destino}")

        loc_str = f" 📍{ciudad} {anio}" if ciudad else ""
        tipo_str = f" [{plano_tipo.upper()}]" if plano_tipo else ""
        print(f"── {seg_id} ({duration:.1f}s) beats={len(beats)}{loc_str}{tipo_str}")

        seg_dir = carpeta / "_trabajo" / f"seg{int(seg_id):02d}"
        seg_dir.mkdir(parents=True, exist_ok=True)

        # ── STAT: número grande animado ──────────────────────────────────────
        if plano_tipo == "stat":
            stat_display = s.get("stat_display", "$?")
            stat_label = s.get("stat_label")
            if stat_label is None:  # sin rótulo explícito: solo "fortuna" si el texto habla de eso
                habla_fortuna = re.search(r"fortuna|patrimonio", covers, re.IGNORECASE)
                stat_label = "fortuna estimada" if habla_fortuna else ""
            files = build_stat_src(seg_id, duration, stat_display, stat_label)
            seg_dir_r = seg_dir / "remotion"
            seg_dir_r.mkdir(exist_ok=True)
            for fname, content in files.items():
                (seg_dir_r / fname).write_text(content, encoding="utf-8")
            clip_path = _render_remotion(seg_dir_r, seg_id, carpeta)
            if clip_path:
                clip_paths[seg_id] = clip_path
                print(f"  ✅ stat clip: {clip_path.name}")
            else:
                print(f"  ⚠ stat: render falló seg {seg_id}")
            continue

        # ── LISTA: propiedades una por una ──────────────────────────────────
        if plano_tipo == "lista":
            lista_items = s.get("lista_items", [])
            files = build_lista_src(seg_id, duration, lista_items)
            seg_dir_r = seg_dir / "remotion"
            seg_dir_r.mkdir(exist_ok=True)
            for fname, content in files.items():
                (seg_dir_r / fname).write_text(content, encoding="utf-8")
            clip_path = _render_remotion(seg_dir_r, seg_id, carpeta)
            if clip_path:
                clip_paths[seg_id] = clip_path
                print(f"  ✅ lista clip: {clip_path.name}")
            else:
                print(f"  ⚠ lista: render falló seg {seg_id}")
            continue

        # ── TRASLADO: mapa con flecha A → B ─────────────────────────────────
        if plano_tipo == "traslado":
            origen  = s.get("traslado_origen", "")
            destino = s.get("traslado_destino", "")
            files = build_traslado_src(seg_id, duration, origen, destino)
            seg_dir_r = seg_dir / "remotion"
            seg_dir_r.mkdir(exist_ok=True)
            for fname, content in files.items():
                (seg_dir_r / fname).write_text(content, encoding="utf-8")
            clip_path = _render_remotion(seg_dir_r, seg_id, carpeta)
            if clip_path:
                clip_paths[seg_id] = clip_path
                print(f"  ✅ traslado clip: {clip_path.name}")
            else:
                print(f"  ⚠ traslado: render falló seg {seg_id}")
            continue

        files = build_remotion_src(seg_id, duration, beats, ciudad, anio, anim_style)

        # Para location: preparar mapa ANTES de setup_remotion_dir
        # (el setup crea public/, el mapa debe estar ahí antes del render)
        if anim_style == "location":
            city_key = ciudad.lower().replace(" ", "_")
            # Buscar mapa en carpeta/mapas/<ciudad>.jpg o carpeta/../mapas/<ciudad>.jpg
            mapa_src = None
            for candidate in [
                carpeta / "mapas" / f"{city_key}.jpg",
                carpeta / "mapas" / f"{ciudad.lower()}.jpg",
                CANALES / "assets" / "mapas" / f"{city_key}.jpg",
            ]:
                if candidate.exists():
                    mapa_src = candidate
                    break
            pub_dir = seg_dir / "remotion" / "public"
            pub_dir.mkdir(parents=True, exist_ok=True)
            if mapa_src:
                shutil.copy(str(mapa_src), str(pub_dir / "mapa.jpg"))
                print(f"  🗺  mapa copiado: {mapa_src.name}")
            else:
                # Generar mapa con ai33pro
                print(f"  🗺  generando mapa {ciudad} con ai33pro...", end=" ", flush=True)
                ai33_key = pathlib.Path.home() / ".ai33_key"
                if ai33_key.exists():
                    import urllib.request, time as _time
                    key = ai33_key.read_text().strip()
                    prompt = f"photorealistic satellite imagery aerial view of {ciudad} from directly above, Google Earth satellite style, city visible from high altitude, dense urban grid, highways, realistic satellite texture, overhead top-down perspective, cinematic wide angle"
                    req = urllib.request.Request(
                        "https://api.ai33.pro/v3/image",
                        data=json.dumps({"prompt": prompt}).encode(),
                        headers={"xi-api-key": key, "Content-Type": "application/json"},
                        method="POST"
                    )
                    resp = json.loads(urllib.request.urlopen(req).read())
                    task_id = resp.get("task_id")
                    img_url = None
                    for _ in range(20):
                        _time.sleep(4)
                        req2 = urllib.request.Request(
                            f"https://api.ai33.pro/v3/task/{task_id}",
                            headers={"xi-api-key": key}
                        )
                        d = json.loads(urllib.request.urlopen(req2).read())
                        if d["data"]["status"] == "done":
                            img_url = d["data"]["metadata"]["result_images"][0]["imageUrl"]
                            break
                    if img_url:
                        req3 = urllib.request.Request(img_url, headers={"xi-api-key": key})
                        webp_bytes = urllib.request.urlopen(req3).read()
                        webp_tmp = pub_dir / "mapa_tmp.webp"
                        webp_tmp.write_bytes(webp_bytes)
                        subprocess.run(["ffmpeg","-y","-i",str(webp_tmp),"-update","1",
                                        str(pub_dir/"mapa.jpg")], capture_output=True)
                        webp_tmp.unlink(missing_ok=True)
                        # guardar en carpeta/mapas/ para reutilizar
                        (carpeta/"mapas").mkdir(exist_ok=True)
                        shutil.copy(str(pub_dir/"mapa.jpg"), str(carpeta/"mapas"/f"{city_key}.jpg"))
                        print(f"{VERDE}✓{RESET}")
                    else:
                        print(f"{ROJO}✗ no se pudo generar mapa{RESET}")
                else:
                    print(f"{ROJO}✗ sin clave ai33pro{RESET}")

        if not setup_remotion_dir(seg_dir, files):
            print(f"  {ROJO}✗ setup falló{RESET}")
            continue

        print(f"  🎬 renderizando...", end=" ", flush=True)
        if not render_seg(seg_dir, duration):
            continue

        if not mezclar_sfx(seg_dir, duration):
            print(f"  {ROJO}✗ sfx falló{RESET}")
            continue

        mp4_out = seg_dir / f"{seg_dir.name}.mp4"
        size_mb = mp4_out.stat().st_size / 1024 / 1024
        print(f"{VERDE}✓ {seg_id}.mp4 ({size_mb:.1f} MB){RESET}")
        clip_paths[seg_id] = str(mp4_out)

    # Actualizar clip_path en timeline.json
    if clip_paths:
        for s in tl["visual_timeline"]:
            if s["segment_id"] in clip_paths:
                s["clip_path"] = clip_paths[s["segment_id"]]
        tl_path.write_text(json.dumps(tl, indent=2, ensure_ascii=False, default=str))
        print(f"\n{VERDE}✓ timeline.json actualizado ({len(clip_paths)} clip_path){RESET}")

    print()


if __name__ == "__main__":
    main()

import React, {useMemo} from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadCinzel} from "@remotion/google-fonts/CinzelDecorative";

const cinzel = loadCinzel("normal", {weights: ["700", "900"], subsets: ["latin"]}).fontFamily;

export type Sombras19Props = {
  titulo: string;        // letras recortadas en negro
  efecto: "fuego" | "magia";  // celofán translúcido de color a los 3 s
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const NEGRO = "#0b0705";

// golpe seco: acelera hacia el destino, impacta y vibra un instante; termina en 0
const golpe = (frame: number, inicio: number, dist: number, dur = 8, amp = 14) => {
  const p = interpolate(frame, [inicio, inicio + dur], [1, 0], {...clamp, easing: Easing.in(Easing.cubic)});
  const d = frame - inicio - dur;
  const sh = d > 0 ? Math.sin(d * 1.7) * Math.exp(-d * 0.38) * amp * Math.sign(dist) : 0;
  return dist * p + sh;
};

// figura principal: un hombre de pie con capa y sombrero (silueta calada), todo con formas SVG
const Figura: React.FC<{t: number; ondula: number}> = ({t, ondula}) => {
  const brazo = Math.sin(t * 5.2) * 9;
  const capa = Math.sin(t * 4.1) * 14;
  return (
    <g>
      {/* capa que ondula */}
      <path d={`M-70,-210 C-150,-80 ${-170 + capa},90 ${-130 + capa * 1.4},250 L${130 + capa * 1.1},250 C${170 + capa},90 150,-80 70,-210 Z`} fill={NEGRO} />
      {/* cuerpo */}
      <path d={`M-55,-215 L55,-215 L72,60 L${-72},60 Z`} fill={NEGRO} />
      {/* piernas */}
      <path d={`M-62,50 L-12,50 L-22,250 L-70,250 Z M12,50 L62,50 L70,250 L22,250 Z`} fill={NEGRO} />
      {/* brazos que se mueven */}
      <path d={`M-52,-200 L-120,-110 L${-150 + brazo},-30 L${-132 + brazo},-18 L-96,-98 L-40,-170 Z`} fill={NEGRO} />
      <path d={`M52,-200 L120,-120 L${156 - brazo},-60 L${140 - brazo},-46 L98,-108 L40,-175 Z`} fill={NEGRO} />
      {/* cabeza y sombrero */}
      <ellipse cx={0} cy={-262} rx={42} ry={50} fill={NEGRO} />
      <path d="M-92,-286 L92,-286 L60,-300 C52,-372 -52,-372 -60,-300 Z" fill={NEGRO} />
      {/* bastón */}
      <rect x={150 - brazo} y={-60} width={9} height={320} rx={4} fill={NEGRO} transform={`rotate(${brazo * 0.25} ${150 - brazo} 250)`} />
    </g>
  );
};

export const Sombras19: React.FC<Sombras19Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;

  const llama = 0.94 + Math.sin(t * 9.1) * 0.035 + Math.sin(t * 17.3 + 1) * 0.025;

  // secuencia: cada bloque entra solo, bien separado, desde un borde distinto
  const S_COLINA1 = 6;   // desde abajo
  const S_COLINA2 = 24;  // desde la derecha
  const S_FIGURA = 42;   // desde la izquierda
  const S_CHICA = 62;    // desde arriba
  const S_VARILLAS = 80; // desde abajo
  const S_TITULO = 100;  // palabra por palabra, cayendo

  const vis = (s: number) => (frame >= s ? 1 : 0);

  const colina1Y = golpe(frame, S_COLINA1, 400, 8, 10);
  const colina2X = golpe(frame, S_COLINA2, 2000, 8, 12);
  const figX = golpe(frame, S_FIGURA, -1500, 9, 18);
  const chicaY = golpe(frame, S_CHICA, -900, 8, 14);
  const varY = golpe(frame, S_VARILLAS, 600, 8, 10);

  const escala = 0.92;
  const blur = 1;
  const celofan = interpolate(frame, [90, 104, 150], [0, 0.34, 0.26], clamp);
  const polvo = useMemo(() => Array.from({length: 46}, (_, i) => ({x: random(`px${i}`) * 1920, y: random(`py${i}`) * 1080, r: 1 + random(`pr${i}`) * 2.6, v: 8 + random(`pv${i}`) * 22, f: random(`pf${i}`) * 6.28})), []);
  const color = P.efecto === "fuego" ? ["#ff7a18", "#ffb347", "#d1280c"] : ["#7a5cff", "#58e1ff", "#d94bff"];

  // título: palabras que caen una a una, ajustado para respetar margen del 5 %
  const palabras = P.titulo.split(/\s+/).filter(Boolean);
  const maxLen = Math.max(1, ...palabras.map((w) => w.length));
  const anchoUtil = 1920 * 0.9;
  const fs = Math.min(92, Math.floor((anchoUtil / maxLen - 6) / 0.85));

  return (
    <AbsoluteFill style={{background: "#050302"}}>
      <svg width={1920} height={1080} style={{position: "absolute", top: 0, left: 0}}>
        <defs>
          <radialGradient id="pantalla" cx="0.5" cy="0.46" r="0.78">
            <stop offset="0" stopColor="#ffd98a" stopOpacity={llama} />
            <stop offset="0.35" stopColor="#f0a23c" stopOpacity={llama * 0.95} />
            <stop offset="0.75" stopColor="#7a3a0c" />
            <stop offset="1" stopColor="#120804" />
          </radialGradient>
          <filter id="fibras" x="0" y="0" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency="0.012 0.35" numOctaves="3" seed="4" />
            <feColorMatrix type="matrix" values="0 0 0 0 0.3  0 0 0 0 0.16  0 0 0 0 0.05  0 0 0 1.1 -0.25" />
          </filter>
          <filter id="blurFigura"><feGaussianBlur stdDeviation={blur} /></filter>
          <filter id="blurCelofan"><feGaussianBlur stdDeviation={26} /></filter>
          <radialGradient id="celofanG" cx="0.45" cy="0.5" r="0.6">
            <stop offset="0" stopColor={color[1]} stopOpacity="0.95" /><stop offset="0.5" stopColor={color[0]} stopOpacity="0.75" /><stop offset="1" stopColor={color[2]} stopOpacity="0" />
          </radialGradient>
          <mask id="calados">
            <rect x={-300} y={-400} width={600} height={720} fill="#fff" />
            <ellipse cx={-14} cy={-268} rx={7} ry={5} fill="#000" />
            {Array.from({length: 9}, (_, i) => <path key={i} d={`M-30,${-170 + i * 22} q30,-14 60,0`} stroke="#000" strokeWidth={5} fill="none" />)}
          </mask>
          <radialGradient id="vineta" cx="0.5" cy="0.5" r="0.75"><stop offset="0.5" stopColor="rgba(0,0,0,0)" /><stop offset="1" stopColor="rgba(0,0,0,.7)" /></radialGradient>
        </defs>
        <rect width={1920} height={1080} fill="url(#pantalla)" />
        <rect width={1920} height={1080} filter="url(#fibras)" style={{mixBlendMode: "multiply"}} opacity={0.7} />
        {/* polvo flotando */}
        {polvo.map((p, i) => (
          <circle key={i} cx={(p.x + Math.sin(t * 0.8 + p.f) * 30) % 1920} cy={((p.y - t * p.v) % 1080 + 1080) % 1080} r={p.r} fill="#ffe9b8" opacity={0.35} />
        ))}
        {/* colinas recortadas, primer plano */}
        <g transform={`translate(0 ${colina1Y})`} opacity={vis(S_COLINA1)}>
          <path d="M0,1080 L0,930 C220,860 380,900 560,880 C760,850 900,930 1140,890 C1380,850 1580,910 1920,860 L1920,1080 Z" fill={NEGRO} />
        </g>
        <g transform={`translate(${colina2X} 0)`} opacity={vis(S_COLINA2)}>
          <path d="M0,1080 L0,985 C300,940 560,995 880,960 C1200,925 1500,985 1920,945 L1920,1080 Z" fill="#000" />
        </g>
        {/* varillas desde la figura hasta el borde inferior */}
        <g transform={`translate(0 ${varY})`} opacity={vis(S_VARILLAS)}>
          <rect x={955} y={640} width={7} height={440} fill={NEGRO} />
          <rect x={1112} y={560} width={5} height={520} fill={NEGRO} />
        </g>
        {/* figura principal */}
        <g transform={`translate(${960 + figX} 590) scale(${escala})`} opacity={vis(S_FIGURA)}>
          <g filter="url(#blurFigura)" mask="url(#calados)">
            <Figura t={t} ondula={Math.sin(t * 3)} />
          </g>
        </g>
        {/* segunda figura chica, más lejos */}
        <g transform={`translate(1480 ${700 + chicaY}) scale(${0.42 * escala})`} opacity={vis(S_CHICA) * 0.9}>
          <g filter="url(#blurFigura)"><Figura t={t + 1.3} ondula={0} /></g>
        </g>
        {/* celofán de color a los 3 s */}
        <rect width={1920} height={1080} fill="url(#celofanG)" opacity={celofan} style={{mixBlendMode: "screen"}} filter="url(#blurCelofan)" />
        <rect width={1920} height={1080} fill="url(#vineta)" />
      </svg>
      {/* título como letras recortadas en negro, palabra por palabra */}
      <div style={{position: "absolute", left: "5%", right: "5%", top: 58, display: "flex", flexWrap: "wrap", justifyContent: "center", columnGap: "0.32em",
                   textAlign: "center", fontFamily: cinzel, fontWeight: 900, fontSize: fs, lineHeight: 1.1, color: "#0b0705", letterSpacing: 6,
                   textShadow: "0 0 18px rgba(255,200,110,.55)"}}>
        {palabras.map((w, i) => {
          const s = S_TITULO + i * 9;
          const y = golpe(frame, s, -320, 7, 12);
          return (
            <span key={i} style={{display: "inline-block", opacity: vis(s), transform: `translateY(${y}px)`}}>
              {w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

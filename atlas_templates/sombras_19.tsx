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
  const {fps, width} = useVideoConfig();
  const t = frame / fps;

  const llama = 0.94 + Math.sin(t * 9.1) * 0.035 + Math.sin(t * 17.3 + 1) * 0.025;
  // efecto clave: la figura llega desde lejos (escala 1.35, blur 16) hasta quedar nítida (0.92, blur 1)
  const acerca = interpolate(frame, [4, 78], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const escala = interpolate(acerca, [0, 1], [1.35, 0.92]);
  const blur = interpolate(acerca, [0, 1], [16, 1]);
  const opac = interpolate(frame, [0, 14], [0, 1], clamp);
  const celofan = interpolate(frame, [90, 104, 150], [0, 0.34, 0.26], clamp);
  const tit = spring({frame: frame - 96, fps, config: {damping: 13, stiffness: 110}});
  const polvo = useMemo(() => Array.from({length: 46}, (_, i) => ({x: random(`px${i}`) * 1920, y: random(`py${i}`) * 1080, r: 1 + random(`pr${i}`) * 2.6, v: 8 + random(`pv${i}`) * 22, f: random(`pf${i}`) * 6.28})), []);
  const color = P.efecto === "fuego" ? ["#ff7a18", "#ffb347", "#d1280c"] : ["#7a5cff", "#58e1ff", "#d94bff"];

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
        <path d="M0,1080 L0,930 C220,860 380,900 560,880 C760,850 900,930 1140,890 C1380,850 1580,910 1920,860 L1920,1080 Z" fill={NEGRO} />
        <path d="M0,1080 L0,985 C300,940 560,995 880,960 C1200,925 1500,985 1920,945 L1920,1080 Z" fill="#000" />
        {/* varillas desde la figura hasta el borde inferior */}
        <g opacity={opac}>
          <rect x={955} y={640} width={7} height={440} fill={NEGRO} />
          <rect x={1112} y={560} width={5} height={520} fill={NEGRO} />
        </g>
        {/* figura principal */}
        <g transform={`translate(960 590) scale(${escala})`} opacity={opac}>
          <g filter="url(#blurFigura)" mask="url(#calados)">
            <Figura t={t} ondula={Math.sin(t * 3)} />
          </g>
        </g>
        {/* segunda figura chica, más lejos */}
        <g transform={`translate(1480 700) scale(${0.42 * escala})`} opacity={opac * 0.9}>
          <g filter="url(#blurFigura)"><Figura t={t + 1.3} ondula={0} /></g>
        </g>
        {/* celofán de color a los 3 s */}
        <rect width={1920} height={1080} fill="url(#celofanG)" opacity={celofan} style={{mixBlendMode: "screen"}} filter="url(#blurCelofan)" />
        <rect width={1920} height={1080} fill="url(#vineta)" />
      </svg>
      {/* título como letras recortadas en negro */}
      <div style={{position: "absolute", left: 0, right: 0, top: 58, textAlign: "center", fontFamily: cinzel, fontWeight: 900, fontSize: 92, color: "#0b0705", letterSpacing: 6,
                   opacity: Math.min(1, Math.max(0, tit)), transform: `translateY(${(1 - Math.min(1, Math.max(0, tit))) * -40}px) scale(${0.9 + 0.1 * Math.min(1, Math.max(0, tit))})`,
                   textShadow: "0 0 18px rgba(255,200,110,.55)"}}>
        {P.titulo}
      </div>
    </AbsoluteFill>
  );
};

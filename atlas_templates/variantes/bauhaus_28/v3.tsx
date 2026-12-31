import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Jost";

const jost = loadFont("normal", {weights: ["400", "700"], subsets: ["latin"]}).fontFamily;
export type Bauhaus28Props = {titulo: string; numero: string; datos: string; foto: string};
const CREMA = "#efe5cf", ROJO = "#d4342a", AZUL = "#1d4f9e", AMA = "#f1b80a", NEGRO = "#161514";

export const Bauhaus28: React.FC<Bauhaus28Props> = (P) => {
  const frame = useCurrentFrame();
  const {durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  // revelado 0 -> 1, sin movimiento de los elementos
  const rv = (a: number, dur = 18) => interpolate(frame, [a * k, a * k + dur * k], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.65, 0, 0.2, 1)});

  const sweep = rv(0, 30) * 3100;
  const diag = rv(4, 26);
  const banda = rv(40, 30) * 3100;
  const disco = rv(6, 26);
  const foto = rv(10, 30);
  const cuad = rv(24, 22);
  const tri = rv(32, 22);
  const barra = rv(44, 20);
  const puntos = rv(52, 30);
  const reloj = rv(60, 20);
  const tit = rv(16, 24);
  const num = rv(60, 26);
  const dat = rv(96, 20);

  return (
    <AbsoluteFill style={{background: CREMA, overflow: "hidden"}}>
      <AbsoluteFill style={{transform: "scale(1.03)"}}>
        <svg width={1920} height={1080}>
          <defs>
            <clipPath id="b28-sweep"><polygon points={`0,0 ${sweep},0 ${sweep - 1080},1080 0,1080`} /></clipPath>
            <clipPath id="b28-banda"><polygon points={`0,0 ${banda},0 ${banda - 1080},1080 0,1080`} /></clipPath>
            <clipPath id="b28-disco"><circle cx={1390} cy={440} r={disco * 345} /></clipPath>
            <clipPath id="b28-cuad"><rect x={1470} y={990 - cuad * 290} width={300} height={cuad * 290} /></clipPath>
            <clipPath id="b28-tri"><rect x={780} y={770} width={tri * 250} height={260} /></clipPath>
            <clipPath id="b28-barra"><rect x={110} y={550} width={barra * 340} height={54} /></clipPath>
            <clipPath id="b28-puntos"><rect x={110} y={990} width={puntos * 650} height={40} /></clipPath>
            <clipPath id="b28-reloj"><circle cx={1760} cy={140} r={reloj * 80} /></clipPath>
          </defs>
          <g clipPath="url(#b28-sweep)">
            {Array.from({length: 13}).map((_, i) => <path key={i} d={`M${120 + i * 140} 0V1080`} stroke={NEGRO} strokeWidth={1} opacity={0.18} />)}
          </g>
          <path d={`M0 1080 L${1920 * diag} ${1080 - 1080 * diag}`} stroke={NEGRO} strokeWidth={2} opacity={0.5} />
          <g clipPath="url(#b28-banda)">
            <g transform="translate(720 0)"><path d="M-100 1080 L1920 -60 L1920 40 L80 1080Z" fill={NEGRO} /><path d="M80 1080 L1920 40 L1920 110 L200 1080Z" fill={ROJO} /></g>
          </g>
          <g clipPath="url(#b28-disco)"><circle cx={1390} cy={440} r={340} fill={ROJO} /></g>
          <g clipPath="url(#b28-cuad)">
            <g transform="translate(1620 850) rotate(180)"><rect x={-140} y={-140} width={280} height={280} rx={140} fill={AZUL} /></g>
          </g>
          <g clipPath="url(#b28-tri)">
            <g transform="translate(880 900) rotate(90)"><path d="M0 -130 L120 90 L-120 90Z" fill={AMA} /></g>
          </g>
          <g clipPath="url(#b28-barra)"><rect x={120} y={560} width={320} height={34} fill={NEGRO} /></g>
          <g clipPath="url(#b28-puntos)">
            {Array.from({length: 10}).map((_, i) => <circle key={i} cx={140 + i * 60} cy={1010} r={14} fill={NEGRO} stroke={NEGRO} strokeWidth={3} />)}
          </g>
          <g clipPath="url(#b28-reloj)">
            <g transform={`translate(1760 140) rotate(${frame * 4})`}><circle r={70} fill="none" stroke={NEGRO} strokeWidth={6} /><path d="M0 0V-62" stroke={ROJO} strokeWidth={9} /></g>
          </g>
        </svg>
        {/* retrato recortado en círculo sobre el disco rojo */}
        <div style={{position: "absolute", left: 1140, top: 190, width: 500, height: 500, borderRadius: "50%", clipPath: `circle(${foto * 72}% at 50% 50%)`, backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "grayscale(1) contrast(1.2)"}} />
        <div style={{position: "absolute", left: 120, top: 120, width: 800, clipPath: "inset(-5% -5% -8% -5%)"}}>
          <div style={{transform: `translateY(${(1 - tit) * 125}%)`, fontFamily: jost, fontWeight: 700, fontSize: P.titulo.length > 22 ? 86 : 112, lineHeight: 1.02, color: NEGRO, textTransform: "lowercase"}}>{P.titulo}</div>
        </div>
        <div style={{position: "absolute", left: 120, top: 620, clipPath: "inset(-10% -5% -12% -5%)"}}>
          <div style={{transform: `translateY(${(1 - num) * 125}%)`, fontFamily: jost, fontWeight: 700, fontSize: P.numero.length > 6 ? 150 : 250, color: ROJO, textTransform: "lowercase", lineHeight: 1}}>{P.numero}</div>
        </div>
        <div style={{position: "absolute", left: 122, top: 325, width: 620, fontFamily: jost, fontSize: 32, letterSpacing: 10, textTransform: "lowercase", color: NEGRO, clipPath: `inset(-5% ${(1 - dat) * 100}% -5% 0)`}}>{P.datos}</div>
      </AbsoluteFill>
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", opacity: 0.18}}><filter id="f"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves={2} seed={2} /><feColorMatrix type="saturate" values="0" /></filter><rect width={1920} height={1080} filter="url(#f)" /></svg>
    </AbsoluteFill>
  );
};

import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/Jost";

const jost = loadFont("normal", {weights: ["400", "700"], subsets: ["latin"]}).fontFamily;
export type Bauhaus28Props = {titulo: string; numero: string; datos: string; foto: string};
const CREMA = "#efe5cf", ROJO = "#d4342a", AZUL = "#1d4f9e", AMA = "#f1b80a", NEGRO = "#161514";

export const Bauhaus28: React.FC<Bauhaus28Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const seq = (a: number, desde: number, hasta: number, dur = 16) => interpolate(frame, [a * k, a * k + dur], [desde, hasta], {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.bezier(0.75, 0, 0.08, 1)});
  const golpe = [20, 30, 40, 80].some((a) => frame >= a * k + 16 && frame < a * k + 20) ? 3 : 0;
  const tit = spring({frame: frame - 26, fps, config: {damping: 16}});
  const banda = seq(96, 0, 1);

  return (
    <AbsoluteFill style={{background: CREMA, overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `translate(${golpe}px, ${-golpe}px) scale(${interpolate(frame, [0, D], [1, 1.03])})`}}>
        <svg width={1920} height={1080}>
          {Array.from({length: 13}).map((_, i) => <path key={i} d={`M${120 + i * 140} 0V${seq(i * 1.5, 0, 1080, 14)}`} stroke={NEGRO} strokeWidth={1} opacity={0.18} />)}
          <path d="M0 1080 L1920 0" stroke={NEGRO} strokeWidth={2} opacity={0.5} />
          <g transform={`translate(${seq(96, 2900, 720)} 0)`}><path d="M-100 1080 L1920 -60 L1920 40 L80 1080Z" fill={NEGRO} opacity={banda} /><path d="M80 1080 L1920 40 L1920 110 L200 1080Z" fill={ROJO} opacity={banda} /></g>
          <circle cx={seq(8, -400, 1390)} cy={440} r={340} fill={ROJO} />
          <g transform={`translate(${seq(18, 2300, 1620)} 850) rotate(${seq(48, 0, 90) + seq(100, 0, 90)})`}><rect x={-140} y={-140} width={280} height={280} rx={seq(80, 0, 140)} fill={AZUL} /></g>
          <g transform={`translate(880 ${seq(28, 1400, 900)}) rotate(${seq(60, 0, 90)})`}><path d="M0 -130 L120 90 L-120 90Z" fill={AMA} /></g>
          <rect x={120} y={seq(36, -80, 560)} width={seq(80, 700, 320)} height={34} fill={NEGRO} />
          {Array.from({length: 10}).map((_, i) => <circle key={i} cx={140 + i * 60} cy={1010} r={14} fill={frame > 40 + i * 6 ? NEGRO : "none"} stroke={NEGRO} strokeWidth={3} />)}
          <g transform={`translate(1760 140) rotate(${frame * 4})`}><circle r={70} fill="none" stroke={NEGRO} strokeWidth={6} /><path d="M0 0V-62" stroke={ROJO} strokeWidth={9} /></g>
        </svg>
        {/* retrato recortado en círculo sobre el disco rojo */}
        <div style={{position: "absolute", left: seq(8, -650, 1140), top: 190, width: 500, height: 500, borderRadius: "50%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "grayscale(1) contrast(1.2)"}} />
        <div style={{position: "absolute", left: 120, top: 120, width: 800, transform: `translateX(${(1 - tit) * -1100}px)`, fontFamily: jost, fontWeight: 700, fontSize: P.titulo.length > 22 ? 86 : 112, lineHeight: 1.02, color: NEGRO, textTransform: "lowercase"}}>{P.titulo}</div>
        <div style={{position: "absolute", left: 120, top: 620, fontFamily: jost, fontWeight: 700, fontSize: P.numero.length > 6 ? 150 : 250, color: ROJO, textTransform: "lowercase", transform: `translateY(${seq(80, 600, 0)}px)`, lineHeight: 1}}>{P.numero}</div>
        <div style={{position: "absolute", left: 122, top: 325, width: 620, fontFamily: jost, fontSize: 32, letterSpacing: 10, textTransform: "lowercase", color: NEGRO, opacity: seq(96, 0, 1)}}>{P.datos}</div>
      </AbsoluteFill>
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", opacity: 0.18}}><filter id="f"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves={2} seed={2} /><feColorMatrix type="saturate" values="0" /></filter><rect width={1920} height={1080} filter="url(#f)" /></svg>
    </AbsoluteFill>
  );
};

import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/JosefinSans";

const josefin = loadFont("normal", {weights: ["600"], subsets: ["latin"]}).fontFamily;
loadFont("italic", {weights: ["300"], subsets: ["latin"]});
export type Ukiyo29Props = {titulo: string; bajada: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const TINTA = "#1b2033";

export const Ukiyo29: React.FC<Ukiyo29Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const cae = spring({frame: frame - 8, fps, config: {damping: 13}});
  const sello = spring({frame: frame - 30, fps, config: {damping: 9, stiffness: 190}});
  const sol = interpolate(frame, [20, 110 * k], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const foto = spring({frame: frame - 48, fps, config: {damping: 16}});
  const push = interpolate(frame, [0, D], [1, 1.07]);

  const ola = (y: number, v: number, c: string, i0: number) => (
    <g transform={`translate(${Math.sin(frame / (18 + i0 * 4) + i0) * 40 - 60} ${Math.sin(frame / 14 + i0) * 10})`}>
      {Array.from({length: 8}).map((_, i) => { const x = i * 290 + i0 * 130 - 100; return (
        <g key={i} transform={`translate(${x} ${y})`}>
          <path d="M0 120 C40 30 130 -20 200 10 C240 28 240 70 205 72 C230 40 180 30 160 60 C200 90 260 110 300 120 V300 H0 Z" fill={c} />
          <path d="M20 118 C70 55 120 30 170 32 M50 125 C90 80 130 62 165 66" stroke="#7fb3c8" strokeWidth={6} fill="none" />
          <path d="M70 34 q20 -26 44 -22 q-10 10 -2 16 q16 -24 44 -18 q-12 12 0 18 q24 -20 48 2 q-18 0 -12 14 q14 0 16 16 q-12 -12 -26 -8 q4 -20 -30 -22 q-40 -4 -82 4 z" fill="#f4ecd8" />
          {Array.from({length: 6}).map((__, j) => <circle key={j} cx={150 + random(`g${i}-${j}`) * 130} cy={-30 + random(`h${i0}-${j}`) * 50 + Math.sin(frame / 6 + j) * 6} r={3 + random(`r${j}`) * 4} fill="#f4ecd8" />)}
        </g>); })}
    </g>
  );

  return (
    <AbsoluteFill style={{background: "linear-gradient(#1d3461 0%,#3d6a95 14%,#f1e4c6 46%,#f3c6a0 68%,#f1e4c6)", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${push})`}}>
        <svg width={1920} height={1080}>
          <circle cx={700} cy={interpolate(sol, [0, 1], [760, 250])} r={135} fill="#d3402b" />
          {/* montaña */}
          <path d="M120 800 Q500 620 690 340 L760 342 Q960 640 1340 800 Z" fill="#33507a" stroke={TINTA} strokeWidth={6} />
          <path d="M583 480 Q640 412 690 340 L760 342 Q805 412 865 482 l-42 -18 -20 44 -40 -36 -38 52 -34 -50 -40 38 -24 -46 z" fill="#f6efdd" stroke={TINTA} strokeWidth={4} />
          <path d="M520 640 Q600 540 640 500 M900 640 Q830 560 800 500 M720 560 Q730 640 700 720" stroke={TINTA} strokeWidth={3} fill="none" opacity={0.6} />
          <path d="M120 800 Q500 620 690 340 L760 342 Q960 640 1340 800 Z" fill="#c4553a" opacity={0.3 * sol} style={{mixBlendMode: "multiply"}} />
          {/* nubes en bandas */}
          {[[180, 0.9, "#f6efdd"], [520, 1.5, "#f0d5b4"], [640, 0.6, "#f6efdd"]].map(([y, v, c], i) => (
            <g key={i} fill={c as string} transform={`translate(${frame * (v as number) - 100} 0)`}>
              <rect x={i * 260} y={y as number} width={520} height={34} rx={17} /><rect x={i * 260 + 140} y={(y as number) + 28} width={620} height={30} rx={15} /><rect x={i * 260 + 980} y={(y as number) - 10} width={380} height={28} rx={14} /></g>))}
          <rect y={790} width={1920} height={290} fill="#1f4470" />
          {Array.from({length: 9}).map((_, i) => <path key={i} d={`M${700 - 120 + i * 9} ${806 + i * 24}h${240 - i * 18}`} stroke="#d3402b" strokeWidth={7} opacity={0.6 * sol} />)}
          {ola(840, 1, "#2a5688", 0)}{ola(930, 1.4, "#17355c", 1)}
          {/* rama de pino */}
          <path d="M1920 60 Q1700 90 1560 180 M1700 112 Q1660 200 1600 250" stroke="#3a2b20" strokeWidth={18} fill="none" strokeLinecap="round" />
          {[[1560, 180], [1650, 135], [1780, 92], [1600, 250], [1870, 80]].map(([x, y], i) => <g key={i} stroke="#23452f" strokeWidth={5}>{Array.from({length: 17}).map((_, j) => <path key={j} d={`M${x} ${y}l${Math.cos(Math.PI + (j / 16) * Math.PI) * 78} ${Math.sin(Math.PI + (j / 16) * Math.PI) * 58 + Math.sin(frame / 20 + i) * 4}`} />)}</g>)}
          {/* grullas en V */}
          {[0, 1, 2, 3, 4].map((i) => { const p = interpolate(frame, [92 * k, D], [0, 1], clamp), x = -200 + p * 1500 - Math.abs(i - 2) * 90, y = 330 - p * 90 + (i - 2) * 55, a = Math.sin(frame / 3 + i) * 26; return <path key={i} d={`M${x - 45} ${y - a} Q${x - 18} ${y - 8} ${x} ${y} Q${x + 18} ${y - 8} ${x + 45} ${y - a} M${x - 26} ${y + 4}L${x + 34} ${y - 6}`} stroke={TINTA} strokeWidth={6} fill="none" opacity={p > 0 ? 1 : 0} />; })}
        </svg>
        {/* retrato como estampa */}
        <div style={{position: "absolute", left: 1330, top: 330, width: 440, height: 560, transform: `translateY(${(1 - foto) * 900}px) rotate(2deg)`, background: "#f1e4c6", border: `6px solid ${TINTA}`, padding: 16, boxSizing: "border-box", boxShadow: "0 20px 40px #0005"}}>
          <div style={{width: "100%", height: "100%", border: `3px solid ${TINTA}`, backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "sepia(.45) saturate(1.3) contrast(1.15)"}} />
        </div>
        <div style={{position: "absolute", left: 70, top: 60, width: 520, transform: `translateY(${(1 - cae) * -500}px)`, background: "#efc95c", border: `5px solid ${TINTA}`, padding: "30px 34px", fontFamily: josefin, color: TINTA}}>
          <div style={{fontWeight: 600, fontSize: P.titulo.length > 22 ? 50 : 62, letterSpacing: 6, textTransform: "uppercase", lineHeight: 1.2}}>{P.titulo}</div>
          <div style={{marginTop: 14, fontStyle: "italic", fontWeight: 300, fontSize: 36, lineHeight: 1.3}}>{P.bajada}</div>
        </div>
        <svg width={110} height={110} style={{position: "absolute", left: 610, top: 80, transform: `scale(${sello > 0.01 ? 2 - sello : 0}) rotate(-6deg)`}}>
          <rect width={110} height={110} rx={10} fill="#b3271c" /><path d="M24 28h62M55 28v58M30 54q25 12 50 0M28 86l18-20M84 86l-18-20" stroke="#f1e4c6" strokeWidth={8} fill="none" />
        </svg>
      </AbsoluteFill>
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", opacity: 0.28}}>
        <filter id="veta"><feTurbulence type="fractalNoise" baseFrequency="0.004 0.2" numOctaves={3} seed={3} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width={1920} height={1080} filter="url(#veta)" />
      </svg>
    </AbsoluteFill>
  );
};

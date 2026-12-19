import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadAnton} from "@remotion/google-fonts/Anton";
import {loadFont as loadCaveat} from "@remotion/google-fonts/Caveat";

const anton = loadAnton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const caveat = loadCaveat("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Lino27Props = {titulo: string; bajada: string; firma: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const ROJO = "#c8361f", PAPEL = "#efe5ce", W = 1400, H = 820;

export const Lino27: React.FC<Lino27Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const cinta = spring({frame: frame - 2, fps, config: {damping: 14}});
  const negro = interpolate(frame, [12 * k, 36 * k], [0, 1], clamp);
  const rojo = interpolate(frame, [38 * k, 58 * k], [0, 1], clamp);
  const baja = spring({frame: frame - 60 * k, fps, config: {damping: 18}});
  const gira = interpolate(frame, [80 * k, 112 * k], [180, 0], {...clamp, easing: Easing.inOut(Easing.cubic)});
  // gubiada: lente afilada en las puntas
  const gubia = (x: number, y: number, l: number, g: number, ang: number, c: string, key: string) => <path key={key} d={`M0 0 Q${l / 2} ${-g} ${l} 0 Q${l / 2} ${g} 0 0Z`} fill={c} transform={`translate(${x} ${y}) rotate(${ang})`} />;

  const estampa = (
    <svg width={W} height={H} style={{display: "block"}}>
      <defs><filter id="tinta" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves={3} result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale={9} /></filter>
        <filter id="tinte"><feColorMatrix type="saturate" values="0" /><feComponentTransfer><feFuncR type="discrete" tableValues="0.08 0.08 0.35 0.75 0.94" /><feFuncG type="discrete" tableValues="0.07 0.07 0.31 0.68 0.9" /><feFuncB type="discrete" tableValues="0.06 0.06 0.27 0.56 0.81" /></feComponentTransfer></filter></defs>
      <rect width={W} height={H} fill={PAPEL} />
      <g filter="url(#tinta)">
        <rect x={40} y={40} width={W - 80} height={H - 80} fill="#141210" />
        <circle cx={1010} cy={330} r={300} fill={ROJO} />
        {Array.from({length: 44}).map((_, i) => gubia(1010, 330, 330 + random("l" + i) * 200, 9, (i / 44) * 360, PAPEL, "s" + i))}
        {Array.from({length: 130}).map((_, i) => gubia(60 + (i % 10) * 76 + random("a" + i) * 30, 500 + Math.floor(i / 10) * 22 + Math.sin(i) * 8, 56, 6, Math.sin(i * 0.7) * 12, PAPEL, "o" + i))}
        <rect x={720} y={90} width={580} height={650} fill={PAPEL} />
      </g>
      <image href={staticFile(P.foto)} x={742} y={112} width={536} height={606} preserveAspectRatio="xMidYMin slice" filter="url(#tinte)" />
      <text x={90} y={170} fontFamily={anton} fontSize={P.titulo.length > 20 ? 58 : 84} letterSpacing={4} fill={PAPEL}>{P.titulo.toUpperCase().split(" ").reduce((l: string[], w) => { const u = l[l.length - 1]; if (u !== undefined && (u + " " + w).length <= 16) l[l.length - 1] = u + " " + w; else l.push(w); return l; }, []).map((l, i) => <tspan key={i} x={90} dy={i ? "1.15em" : 0}>{l}</tspan>)}</text>
      <rect x={90} y={430} width={580} height={56} fill={ROJO} />
      <text x={380} y={468} textAnchor="middle" fontFamily={anton} fontSize={30} letterSpacing={3} fill={PAPEL}>{P.firma.toUpperCase()}</text>
    </svg>
  );
  const rodillo = (t: number, c: string) => t > 0 && t < 1 && <div style={{position: "absolute", left: t * (W + 160) - 160, top: -30, width: 130, height: H + 60, borderRadius: 60, background: `linear-gradient(90deg, ${c}, #777 45%, ${c})`, boxShadow: "0 20px 40px #000a"}} />;

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #4a3526, #1c130d)", overflow: "hidden"}}>
      <div style={{position: "absolute", left: 260, top: 180, width: W, height: H, perspective: 2400}}>
        {/* taco de linóleo: imagen espejada */}
        <div style={{position: "absolute", inset: 0, background: "#8a6f5c", transform: "scaleX(-1)", boxShadow: "0 30px 60px #000c"}}>
          <div style={{position: "absolute", inset: 0, clipPath: `inset(0 0 0 ${100 - negro * 100}%)`, opacity: 0.9}}>{estampa}</div>
        </div>
        {rodillo(negro, "#111")}{rodillo(rojo, ROJO)}
        {/* la hoja baja y se da vuelta */}
        <div style={{position: "absolute", inset: 0, transformStyle: "preserve-3d", transform: `translateY(${(1 - baja) * -1100}px) translateZ(${Math.sin((gira / 180) * Math.PI) * 220}px) rotateY(${gira}deg)`}}>
          <div style={{position: "absolute", inset: 0, backfaceVisibility: "hidden"}}>{estampa}</div>
          <div style={{position: "absolute", inset: 0, backfaceVisibility: "hidden", transform: "rotateY(180deg)", background: PAPEL}}><div style={{opacity: 0.14, transform: "scaleX(-1)"}}>{estampa}</div></div>
        </div>
      </div>
      <div style={{position: "absolute", left: 90, top: 40, transform: `translateX(${(1 - cinta) * -1400}px) rotate(-2deg)`, background: PAPEL, padding: "10px 40px", fontFamily: caveat, fontSize: 52, color: "#2a2118"}}>{P.bajada}</div>
      <div style={{position: "absolute", right: 90, top: 1020, fontFamily: caveat, fontSize: 40, color: PAPEL}}>3/20</div>
    </AbsoluteFill>
  );
};

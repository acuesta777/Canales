import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/Orbitron";

const orbitron = loadFont("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Arcade42Props = {titulo: string; jugador: string; final: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const NAVE: [number, number] = [960, 900];
const ROCAS = [[330, 520, 80, 30], [1600, 470, 90, 48], [620, 640, 60, 66], [1420, 720, 70, 84]];

export const Arcade42: React.FC<Arcade42Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const sp = (d: number) => spring({frame: frame - d, fps, config: {damping: 20, stiffness: 120}, overshootClamping: true});
  // Orden invertido: primero foto, luego remate (ambos enormes al centro y retroceden), luego títulos, al final fondo y marcos.
  const fotoE = sp(0);
  const finalE = sp(14);
  const fondo = interpolate(frame, [58, 80], [0, 1], clamp);
  const hudOp = interpolate(frame, [62, 74], [0, 1], clamp);
  const tLen = P.titulo.length;
  const tVis = Math.floor(interpolate(frame, [34, 68], [0, tLen], clamp));
  const jLen = P.jugador.length;
  const jVis = Math.floor(interpolate(frame, [50, 76], [0, jLen], clamp));
  const tSize = Math.min(P.titulo.length > 26 ? 58 : 76, 1728 / (Math.max(tLen, 1) * 0.85));
  const fSize = Math.min(68, 1728 / (Math.max(P.final.length, 1) * 0.85));
  const boom = interpolate(frame, [100 * k, 124 * k], [0, 1], clamp);
  const sacude = boom > 0 && boom < 1 ? (random("s" + frame) - 0.5) * 24 : 0;
  const blanco = ROCAS.find((r) => frame < r[3] * k + 10) ?? [960, 200];
  const angulo = (Math.atan2(blanco[1] - NAVE[1], blanco[0] - NAVE[0]) * 180) / Math.PI + 90;
  const puntos = ROCAS.filter((r) => frame >= r[3] * k + 10).length * 250 + Math.round(boom * 9000);
  const roca = (r: number, s: string) => Array.from({length: 11}).map((_, i) => { const a = (i / 11) * 6.283, q = r * (0.7 + random(s + i) * 0.5); return `${Math.cos(a) * q},${Math.sin(a) * q}`; }).join(" ");
  const juego = (f: number) => (
    <g>
      {ROCAS.map(([x, y, r, t], i) => { const hit = t * k + 10, p = f - hit, cx = x + Math.sin(f / 30 + i) * 40, cy = y + Math.cos(f / 36 + i) * 20; return (
        <g key={i}>
          {p < 0 && <polygon points={roca(r, "r" + i)} transform={`translate(${cx} ${cy}) rotate(${f * (i % 2 ? 1.4 : -1.1)})`} />}
          {p >= 0 && p < 18 && Array.from({length: 14}).map((_, j) => { const a = (j / 14) * 6.283, d = p * 9; return <path key={j} d={`M${cx + Math.cos(a) * d} ${cy + Math.sin(a) * d}l${Math.cos(a) * 26} ${Math.sin(a) * 26}`} />; })}
          {f >= t * k && p < 0 && (() => { const q = (f - t * k) / 10, bx = NAVE[0] + (cx - NAVE[0]) * q, by = NAVE[1] + (cy - NAVE[1]) * q; return <path d={`M${bx} ${by}l${(cx - NAVE[0]) * 0.04} ${(cy - NAVE[1]) * 0.04}`} stroke="#ffe36b" strokeWidth={8} />; })()}
        </g>); })}
    </g>
  );

  return (
    <AbsoluteFill style={{background: "#03050d", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `translate(${sacude}px, ${-sacude}px)`, opacity: 0.94 + random("p" + frame) * 0.06}}>
        <svg width={1920} height={1080} style={{opacity: fondo}}>
          <defs><filter id="bloom" filterUnits="userSpaceOnUse" x={0} y={0} width={1920} height={1080}><feGaussianBlur in="SourceGraphic" stdDeviation={2.5} result="a" /><feGaussianBlur in="SourceGraphic" stdDeviation={10} result="b" /><feGaussianBlur in="SourceGraphic" stdDeviation={26} result="c" /><feMerge><feMergeNode in="c" /><feMergeNode in="b" /><feMergeNode in="a" /><feMergeNode in="SourceGraphic" /></feMerge></filter></defs>
          {Array.from({length: 130}).map((_, i) => <circle key={i} cx={random("x" + i) * 1920} cy={random("y" + i) * 1080} r={1.6} fill="#8fb8ff" opacity={0.6} />)}
          <g filter="url(#bloom)" fill="none" stroke="#9fe8ff" strokeWidth={3}>
            {[5, 3, 2, 1].map((d) => <g key={d} opacity={0.35 / d}>{juego(frame - d)}</g>)}
            {juego(frame)}
            <path d="M0 -46L32 34L0 18L-32 34Z" transform={`translate(${NAVE}) rotate(${angulo})`} />
            {/* el personaje, en el marco del monitor */}
            <circle cx={960} cy={480} r={215} /><circle cx={960} cy={480} r={235} strokeDasharray="26 18" transform={`rotate(${frame} 960 480)`} />
            {boom > 0 && <g stroke="#ffe36b">{Array.from({length: 64}).map((_, i) => { const a = (i / 64) * 6.283, d = 240 + boom * (500 + random("b" + i) * 500); return <path key={i} d={`M${960 + Math.cos(a) * d} ${480 + Math.sin(a) * d}l${Math.cos(a) * 50} ${Math.sin(a) * 50}`} opacity={1 - boom} />; })}<circle cx={960} cy={480} r={240 + boom * 700} opacity={1 - boom} /></g>}
          </g>
        </svg>
        <div style={{position: "absolute", left: 760, top: 280, width: 400, height: 400, borderRadius: "50%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "grayscale(1) sepia(1) hue-rotate(150deg) saturate(2.2)", transform: `scale(${1 + (1 - fotoE) * 1.6})`}} />
        <div style={{position: "absolute", left: 0, right: 0, top: 60, boxSizing: "border-box", padding: "0 96px", textAlign: "center", fontFamily: orbitron, fontSize: tSize, textTransform: "uppercase", color: "transparent", WebkitTextStroke: "2.5px #9fe8ff", filter: "drop-shadow(0 0 12px #3fc8ff)"}}>
          <span>{P.titulo.slice(0, tVis)}</span><span style={{opacity: 0}}>{P.titulo.slice(tVis)}</span>
        </div>
        <div style={{position: "absolute", left: 80, top: 980, fontFamily: orbitron, fontSize: 36, color: "#9fe8ff", textShadow: "0 0 12px #3fc8ff"}}>
          <span>{P.jugador.slice(0, jVis)}</span><span style={{opacity: 0}}>{P.jugador.slice(jVis)}</span>
        </div>
        <div style={{position: "absolute", right: 80, top: 980, fontFamily: orbitron, fontSize: 40, color: "#9fe8ff", textShadow: "0 0 12px #3fc8ff", opacity: hudOp}}>{String(puntos).padStart(6, "0")}</div>
        <div style={{position: "absolute", left: 0, right: 0, top: 750, boxSizing: "border-box", padding: "0 96px", textAlign: "center", fontFamily: orbitron, fontSize: fSize, color: "#ffe36b", textShadow: "0 0 18px #ffb300", transform: `translateY(${(1 - finalE) * -250}px) scale(${1 + (1 - finalE) * 2.2})`}}>{P.final}</div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "#fff", opacity: interpolate(frame, [100 * k, 101 * k, 106 * k], [0, 0.55, 0], clamp)}} />
    </AbsoluteFill>
  );
};

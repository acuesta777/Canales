import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadGrotesk} from "@remotion/google-fonts/SpaceGrotesk";
import {loadFont as loadMono} from "@remotion/google-fonts/SpaceMono";

const grotesk = loadGrotesk("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
const mono = loadMono("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Brillo03Props = {titulo: string; clave: string; tags: string[]; final: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
type Pt = [number, number];
const CABLES: Pt[][] = [[[260, 760], [420, 560], [480, 900], [660, 720]], [[660, 720], [840, 540], [900, 900], [1100, 700]], [[1100, 700], [1250, 540], [1280, 660], [1400, 560]]];
const bez = (c: Pt[], t: number): Pt => [0, 1].map((i) => (1 - t) ** 3 * c[0][i] + 3 * (1 - t) ** 2 * t * c[1][i] + 3 * (1 - t) * t * t * c[2][i] + t ** 3 * c[3][i]) as Pt;

export const Brillo03: React.FC<Brillo03Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  // Orden invertido: foto -> remate -> título -> cables/nodos -> fondo y marcos
  const u = interpolate(frame, [54, 80], [0, 3], clamp);
  const acerca = interpolate(frame, [112 * k, D], [1, 1.08], {...clamp, easing: Easing.in(Easing.poly(4))});
  const nodo = (i: number) => spring({frame: frame - 48 - i * 5, fps, config: {damping: 12}, durationInFrames: 22});
  const llegada = spring({frame: frame - 30, fps, config: {damping: 11}, durationInFrames: 30});
  const fotoP = spring({frame: frame - 10, fps, config: {damping: 14}, durationInFrames: 26});
  const fotoS = 1 + (1 - fotoP) * 1.9;
  const fotoX = (960 - 1610) * (1 - fotoP);
  const fotoY = (540 - 560) * (1 - fotoP);
  const sello = spring({frame: frame - 24, fps, config: {damping: 14}, durationInFrames: 26});
  const selloS = 1 + (1 - sello) * 1.2;
  const selloX = (960 - 1610) * (1 - sello);
  const selloY = (540 - 855) * (1 - sello);
  const selloOp = frame >= 22 ? 1 : 0;
  const fondo = interpolate(frame, [64, 80], [0, 1], clamp);
  const NODOS: Pt[] = [CABLES[0][0], CABLES[1][0], CABLES[2][0]];
  const paquete = (t: number): Pt => bez(CABLES[Math.min(2, Math.floor(t))], t >= 3 ? 1 : t % 1);
  const d = (c: Pt[]) => `M${c[0]} C${c[1]} ${c[2]} ${c[3]}`;

  const palabras = P.titulo.split(" ");
  const total = palabras.reduce((a, w) => a + w.length, 0);
  const escritas = Math.floor(interpolate(frame, [32, 62], [0, total], clamp));
  let acum = 0;

  return (
    <AbsoluteFill style={{background: "#02050f", overflow: "hidden"}}>
      <AbsoluteFill style={{opacity: fondo}}>
        <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #0d2150, #040a1e 75%)"}} />
        <AbsoluteFill style={{background: "radial-gradient(circle at 8% 95%, #00d8ff55, transparent 40%), radial-gradient(circle at 92% 8%, #8b4dff66, transparent 40%)"}} />
        <div style={{position: "absolute", left: -500, right: -500, top: 620, height: 900, perspective: 700}}>
          <div style={{width: "100%", height: "100%", transform: "rotateX(74deg)", transformOrigin: "50% 0", backgroundImage: "linear-gradient(#00d8ff55 2px, transparent 2px), linear-gradient(90deg, #00d8ff55 2px, transparent 2px)", backgroundSize: "110px 110px", backgroundPosition: `0 ${frame * 2}px`, WebkitMaskImage: "linear-gradient(transparent, #000 40%)"}} />
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{transform: `scale(${acerca})`, transformOrigin: "1600px 560px"}}>
        <svg width={1920} height={1080}>
          <defs><filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation={6} result="a" /><feGaussianBlur stdDeviation={18} result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="a" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
            <linearGradient id="cab" gradientUnits="userSpaceOnUse" x1={260} x2={1400}><stop offset="0" stopColor="#00d8ff" /><stop offset="1" stopColor="#8b4dff" /></linearGradient>
            <clipPath id="ret"><circle cx={1610} cy={560} r={210} /></clipPath></defs>
          <g opacity={fondo}>
            {Array.from({length: 80}).map((_, i) => <circle key={i} cx={random("x" + i) * 1920} cy={(random("y" + i) * 1080 - frame * (0.3 + (i % 3) * 0.5) + 2000) % 1080} r={1 + (i % 3)} fill="#8fe9ff" opacity={0.2 + (i % 3) * 0.15} />)}
          </g>
          <g filter="url(#glow)" fill="none" stroke="url(#cab)" strokeWidth={4}>
            {CABLES.map((c, i) => <g key={i}><path d={d(c)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - interpolate(frame, [44 + i * 6, 62 + i * 6], [0, 1], clamp)} /><path d={d(c)} strokeDasharray="4 22" strokeDashoffset={-frame * 3} opacity={interpolate(frame, [60, 74], [0, 0.8], clamp)} /></g>)}
            {NODOS.map(([x, y], i) => <g key={i} transform={`translate(${x} ${y}) scale(${nodo(i)})`}><circle r={46} fill="#071640" /><circle r={16} /><path d="M-30 -58h60M-18 -74h36" /></g>)}
            {[1, 2].map((i) => u >= i && <circle key={i} cx={NODOS[i][0]} cy={NODOS[i][1]} r={46 + (u - i) * 140} strokeWidth={3} opacity={Math.max(0, 1 - (u - i) * 1.6)} />)}
          </g>
          {u > 0 && u < 3 && <g filter="url(#glow)">{Array.from({length: 9}).map((_, i) => { const [x, y] = paquete(Math.max(0, u - i * 0.035)); return <circle key={i} cx={x} cy={y} r={18 - i * 1.8} fill="#fff" opacity={1 - i * 0.11} />; })}</g>}
          {/* destino: el personaje */}
          <g transform={`translate(${fotoX} ${fotoY}) translate(1610 560) scale(${fotoS}) translate(-1610 -560)`}>
            <image href={staticFile(P.foto)} x={1400} y={350} width={420} height={420} preserveAspectRatio="xMidYMin slice" clipPath="url(#ret)" />
            <circle cx={1610} cy={560} r={214} fill="none" stroke="#00d8ff" strokeWidth={6} filter="url(#glow)" />
          </g>
          {Array.from({length: 14}).map((_, i) => { const a = (i / 14) * 6.283, r = 240 + llegada * 90; return <path key={i} d={`M${1610 + Math.cos(a) * r} ${560 + Math.sin(a) * r} l${Math.cos(a) * 46} ${Math.sin(a) * 46}`} stroke="#8fe9ff" strokeWidth={6} opacity={frame > 30 ? Math.max(0, 1 - (frame - 30) / 26) : 0} />; })}
        </svg>
        <div style={{position: "absolute", left: 130, top: 110, width: 1180, fontFamily: grotesk, fontSize: P.titulo.length > 24 ? 84 : 110, lineHeight: 1.08, color: "#fff"}}>
          {palabras.map((w, i) => {
            const c = w.includes(P.clave);
            const ini = acum;
            acum += w.length;
            return (
              <span key={i} style={{display: "inline-block", marginRight: 24, color: c ? "#00e5ff" : "#fff", textShadow: c ? "0 0 24px #00d8ff" : "none"}}>
                {w.split("").map((ch, j) => <span key={j} style={{opacity: ini + j < escritas ? 1 : 0}}>{ch}</span>)}
              </span>
            );
          })}
        </div>
        {P.tags.slice(0, 3).map((t, i) => (
          <div key={i} style={{position: "absolute", left: NODOS[i][0] - 150, top: 860, width: 300, textAlign: "center", opacity: u >= i && frame > 54 ? 1 : 0, fontFamily: mono, fontSize: 30, color: "#bff6ff"}}>
            <span style={{border: "2px solid #00d8ff", borderRadius: 40, padding: "10px 24px", background: "#04102acc", whiteSpace: "nowrap"}}>0{i + 1} {t}</span>
          </div>))}
        <div style={{position: "absolute", left: 1410, top: 830, width: 400, textAlign: "center", opacity: selloOp, transform: `translate(${selloX}px, ${selloY}px) scale(${selloS})`, fontFamily: grotesk, fontSize: 44, color: "#00e5ff", textShadow: "0 0 20px #00d8ff"}}>{P.final} ✓✓</div>
      </AbsoluteFill>
      <AbsoluteFill style={{opacity: fondo, background: "repeating-linear-gradient(transparent 0 3px, #0004 3px 5px)"}} />
      <AbsoluteFill style={{opacity: fondo, background: "radial-gradient(ellipse at center, transparent 55%, #000b 100%)"}} />
    </AbsoluteFill>
  );
};

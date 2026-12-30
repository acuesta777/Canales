import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadGrotesk} from "@remotion/google-fonts/SpaceGrotesk";
import {loadFont as loadMono} from "@remotion/google-fonts/SpaceMono";

const grotesk = loadGrotesk("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
const mono = loadMono("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Brillo03Props = {titulo: string; clave: string; tags: string[]; final: string; foto: string; forma?: number};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
type Pt = [number, number];
// Disposiciones: dónde van los tres círculos, la foto y el título. Cada una además se puede ver en espejo.
const FORMAS: {n: Pt[]; d: Pt; t: [number, number, number]}[] = [
  {n: [[260, 760], [660, 720], [1100, 700]], d: [1610, 560], t: [130, 110, 1180]},
  {n: [[240, 430], [620, 570], [1020, 720]], d: [1580, 690], t: [130, 90, 1500]},
  {n: [[260, 250], [620, 500], [330, 800]], d: [1400, 660], t: [800, 100, 1000]},
  {n: [[280, 810], [620, 480], [1080, 420]], d: [1590, 710], t: [130, 100, 1400]},
];
const bez = (c: Pt[], t: number): Pt => [0, 1].map((i) => (1 - t) ** 3 * c[0][i] + 3 * (1 - t) ** 2 * t * c[1][i] + 3 * (1 - t) * t * t * c[2][i] + t ** 3 * c[3][i]) as Pt;

export const Brillo03: React.FC<Brillo03Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const u = interpolate(frame, [40 * k, 112 * k], [0, 3], clamp);
  const acerca = interpolate(frame, [112 * k, D], [1, 1.08], {...clamp, easing: Easing.in(Easing.poly(4))});
  const nodo = (i: number) => spring({frame: frame - 14 - i * 9, fps, config: {damping: 12}});
  const llegada = spring({frame: frame - 112 * k, fps, config: {damping: 11}});
  const forma = (P.forma ?? 0) % (FORMAS.length * 2), F = FORMAS[forma % FORMAS.length], espejo = forma >= FORMAS.length;
  const voltea = ([x, y]: Pt): Pt => [espejo ? 1920 - x : x, y];
  const NODOS = F.n.map(voltea);
  const [DX, DY] = voltea(F.d);
  const largo = Math.hypot(DX - NODOS[2][0], DY - NODOS[2][1]);
  const puntos: Pt[] = [...NODOS, [DX - ((DX - NODOS[2][0]) / largo) * 214, DY - ((DY - NODOS[2][1]) / largo) * 214]];
  const CABLES: Pt[][] = [0, 1, 2].map((i) => { const a = puntos[i], b = puntos[i + 1]; return [a, [a[0] + (b[0] - a[0]) * 0.4, a[1] - 150], [a[0] + (b[0] - a[0]) * 0.6, b[1] + 150], b]; });
  const paquete = (t: number): Pt => bez(CABLES[Math.min(2, Math.floor(t))], t >= 3 ? 1 : t % 1);
  const d = (c: Pt[]) => `M${c[0]} C${c[1]} ${c[2]} ${c[3]}`;

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #0d2150, #040a1e 75%)", overflow: "hidden"}}>
      <AbsoluteFill style={{background: "radial-gradient(circle at 8% 95%, #00d8ff55, transparent 40%), radial-gradient(circle at 92% 8%, #8b4dff66, transparent 40%)"}} />
      <div style={{position: "absolute", left: -500, right: -500, top: 620, height: 900, perspective: 700}}>
        <div style={{width: "100%", height: "100%", transform: "rotateX(74deg)", transformOrigin: "50% 0", backgroundImage: "linear-gradient(#00d8ff55 2px, transparent 2px), linear-gradient(90deg, #00d8ff55 2px, transparent 2px)", backgroundSize: "110px 110px", backgroundPosition: `0 ${frame * 2}px`, WebkitMaskImage: "linear-gradient(transparent, #000 40%)"}} />
      </div>
      <AbsoluteFill style={{transform: `scale(${acerca})`, transformOrigin: `${DX}px ${DY}px`}}>
        <svg width={1920} height={1080}>
          <defs><filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation={6} result="a" /><feGaussianBlur stdDeviation={18} result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="a" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
            <linearGradient id="cab" gradientUnits="userSpaceOnUse" x1={NODOS[0][0]} x2={DX}><stop offset="0" stopColor="#00d8ff" /><stop offset="1" stopColor="#8b4dff" /></linearGradient>
            <clipPath id="ret"><circle cx={DX} cy={DY} r={210} /></clipPath></defs>
          {Array.from({length: 80}).map((_, i) => <circle key={i} cx={random("x" + i) * 1920} cy={(random("y" + i) * 1080 - frame * (0.3 + (i % 3) * 0.5) + 2000) % 1080} r={1 + (i % 3)} fill="#8fe9ff" opacity={0.2 + (i % 3) * 0.15} />)}
          <g filter="url(#glow)" fill="none" stroke="url(#cab)" strokeWidth={4}>
            {CABLES.map((c, i) => <g key={i}><path d={d(c)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - interpolate(frame, [20 + i * 10, 44 + i * 10], [0, 1], clamp)} /><path d={d(c)} strokeDasharray="4 22" strokeDashoffset={-frame * 3} opacity={interpolate(frame, [40, 56], [0, 0.8], clamp)} /></g>)}
            {NODOS.map(([x, y], i) => <g key={i} transform={`translate(${x} ${y}) scale(${nodo(i)})`}><circle r={46} fill="#071640" /><circle r={16} /><path d="M-30 -58h60M-18 -74h36" /></g>)}
            {[1, 2].map((i) => u >= i && <circle key={i} cx={NODOS[i][0]} cy={NODOS[i][1]} r={46 + (u - i) * 140} strokeWidth={3} opacity={Math.max(0, 1 - (u - i) * 1.6)} />)}
          </g>
          {u > 0 && u < 3 && <g filter="url(#glow)">{Array.from({length: 9}).map((_, i) => { const [x, y] = paquete(Math.max(0, u - i * 0.035)); return <circle key={i} cx={x} cy={y} r={18 - i * 1.8} fill="#fff" opacity={1 - i * 0.11} />; })}</g>}
          {/* destino: el personaje */}
          <g transform={`translate(${DX} ${DY}) scale(${nodo(3)}) translate(${-DX} ${-DY})`}>
            <image href={staticFile(P.foto)} x={DX - 210} y={DY - 210} width={420} height={420} preserveAspectRatio="xMidYMin slice" clipPath="url(#ret)" />
            <circle cx={DX} cy={DY} r={214} fill="none" stroke="#00d8ff" strokeWidth={6} filter="url(#glow)" />
          </g>
          {Array.from({length: 14}).map((_, i) => { const a = (i / 14) * 6.283, r = 240 + llegada * 90; return <path key={i} d={`M${DX + Math.cos(a) * r} ${DY + Math.sin(a) * r} l${Math.cos(a) * 46} ${Math.sin(a) * 46}`} stroke="#8fe9ff" strokeWidth={6} opacity={frame > 112 * k ? Math.max(0, 1 - (frame - 112 * k) / 26) : 0} />; })}
        </svg>
        <div style={{position: "absolute", left: espejo ? 1920 - F.t[0] - F.t[2] : F.t[0], top: F.t[1], width: F.t[2], textAlign: espejo ? "right" : "left", fontFamily: grotesk, fontSize: P.titulo.length > 24 ? 84 : 110, lineHeight: 1.08, color: "#fff"}}>
          {P.titulo.split(" ").map((w, i) => { const s = spring({frame: frame - 6 - i * 5, fps, config: {damping: 16}}); const c = w.includes(P.clave); return <span key={i} style={{display: "inline-block", marginRight: 24, opacity: s, filter: `blur(${(1 - s) * 14}px)`, transform: `translateY(${(1 - s) * 40}px)`, color: c ? "#00e5ff" : "#fff", textShadow: c ? "0 0 24px #00d8ff" : "none"}}>{w}</span>; })}
        </div>
        {P.tags.slice(0, 3).map((t, i) => (
          <div key={i} style={{position: "absolute", left: NODOS[i][0] - 150, top: NODOS[i][1] + 100, width: 300, textAlign: "center", opacity: u >= i && frame > 40 * k ? 1 : 0, fontFamily: mono, fontSize: 30, color: "#bff6ff"}}>
            <span style={{border: "2px solid #00d8ff", borderRadius: 40, padding: "10px 24px", background: "#04102acc", whiteSpace: "nowrap"}}>0{i + 1} {t}</span>
          </div>))}
        <div style={{position: "absolute", left: DX - 200, top: DY + 250, width: 400, textAlign: "center", transform: `scale(${llegada})`, fontFamily: grotesk, fontSize: 44, color: "#00e5ff", textShadow: "0 0 20px #00d8ff"}}>{P.final} ✓✓</div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0004 3px 5px)"}} />
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000b 100%)"}} />
    </AbsoluteFill>
  );
};

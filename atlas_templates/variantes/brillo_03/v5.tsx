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
  const u = interpolate(frame, [40 * k, 112 * k], [0, 3], clamp);
  const acerca = interpolate(frame, [112 * k, D], [1, 1.08], {...clamp, easing: Easing.in(Easing.poly(4))});
  const nodo = (i: number) => spring({frame: frame - 14 - i * 9, fps, config: {damping: 12}});
  const llegada = spring({frame: frame - 112 * k, fps, config: {damping: 11}});
  const NODOS: Pt[] = [CABLES[0][0], CABLES[1][0], CABLES[2][0]];
  const paquete = (t: number): Pt => bez(CABLES[Math.min(2, Math.floor(t))], t >= 3 ? 1 : t % 1);
  const d = (c: Pt[]) => `M${c[0]} C${c[1]} ${c[2]} ${c[3]}`;

  // IMPRENTA: franjas horizontales impresas de arriba abajo, alternando izquierda/derecha
  const N = 8;
  const H = 1080 / N;
  const franjas = Array.from({length: N}).map((_, i) => {
    const p = interpolate(frame, [i * 3 * k, (i * 3 + 14) * k], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
    const w = 1920 * p;
    const x = i % 2 === 0 ? 0 : 1920 - w;
    return `M${x} ${i * H}h${w}v${H + 1}h${-w}Z`;
  }).join("");
  const impreso = frame >= (3 * (N - 1) + 14) * k;

  // foto: de gris claro a nítida
  const rev = interpolate(frame, [112 * k, 112 * k + 0.16 * D], [0, 1], {...clamp, easing: Easing.out(Easing.quad)});
  const g = 1 - rev;
  const fotoFiltro = g > 0 ? `grayscale(${g}) brightness(${1 + g * 0.9}) contrast(${1 - g * 0.7}) blur(${g * 6}px)` : "none";

  const tituloFs = P.titulo.length > 48 ? 64 : P.titulo.length > 24 ? 84 : 110;
  const finalFs = P.final.length > 16 ? 34 : 44;

  return (
    <AbsoluteFill style={{background: "#f2efe6", overflow: "hidden"}}>
    <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #0d2150, #040a1e 75%)", overflow: "hidden", clipPath: impreso ? undefined : `path("${franjas}")`}}>
      <AbsoluteFill style={{background: "radial-gradient(circle at 8% 95%, #00d8ff55, transparent 40%), radial-gradient(circle at 92% 8%, #8b4dff66, transparent 40%)"}} />
      <div style={{position: "absolute", left: -500, right: -500, top: 620, height: 900, perspective: 700}}>
        <div style={{width: "100%", height: "100%", transform: "rotateX(74deg)", transformOrigin: "50% 0", backgroundImage: "linear-gradient(#00d8ff55 2px, transparent 2px), linear-gradient(90deg, #00d8ff55 2px, transparent 2px)", backgroundSize: "110px 110px", backgroundPosition: `0 ${frame * 2}px`, WebkitMaskImage: "linear-gradient(transparent, #000 40%)"}} />
      </div>
      <AbsoluteFill style={{transform: `scale(${acerca})`, transformOrigin: "1600px 560px"}}>
        <svg width={1920} height={1080}>
          <defs><filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation={6} result="a" /><feGaussianBlur stdDeviation={18} result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="a" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
            <linearGradient id="cab" gradientUnits="userSpaceOnUse" x1={260} x2={1400}><stop offset="0" stopColor="#00d8ff" /><stop offset="1" stopColor="#8b4dff" /></linearGradient>
            <clipPath id="ret"><circle cx={1610} cy={560} r={210} /></clipPath></defs>
          {Array.from({length: 80}).map((_, i) => <circle key={i} cx={random("x" + i) * 1920} cy={(random("y" + i) * 1080 - frame * (0.3 + (i % 3) * 0.5) + 2000) % 1080} r={1 + (i % 3)} fill="#8fe9ff" opacity={0.2 + (i % 3) * 0.15} />)}
          <g filter="url(#glow)" fill="none" stroke="url(#cab)" strokeWidth={4}>
            {CABLES.map((c, i) => <g key={i}><path d={d(c)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - interpolate(frame, [20 + i * 10, 44 + i * 10], [0, 1], clamp)} /><path d={d(c)} strokeDasharray="4 22" strokeDashoffset={-frame * 3} opacity={interpolate(frame, [40, 56], [0, 0.8], clamp)} /></g>)}
            {NODOS.map(([x, y], i) => <g key={i} transform={`translate(${x} ${y}) scale(${nodo(i)})`}><circle r={46} fill="#071640" /><circle r={16} /><path d="M-30 -58h60M-18 -74h36" /></g>)}
            {[1, 2].map((i) => u >= i && <circle key={i} cx={NODOS[i][0]} cy={NODOS[i][1]} r={46 + (u - i) * 140} strokeWidth={3} opacity={Math.max(0, 1 - (u - i) * 1.6)} />)}
          </g>
          {u > 0 && u < 3 && <g filter="url(#glow)">{Array.from({length: 9}).map((_, i) => { const [x, y] = paquete(Math.max(0, u - i * 0.035)); return <circle key={i} cx={x} cy={y} r={18 - i * 1.8} fill="#fff" opacity={1 - i * 0.11} />; })}</g>}
          {/* destino: el personaje */}
          <g transform={`translate(1610 560) scale(${nodo(3)}) translate(-1610 -560)`}>
            <image href={staticFile(P.foto)} x={1400} y={350} width={420} height={420} preserveAspectRatio="xMidYMin slice" clipPath="url(#ret)" style={{filter: fotoFiltro}} />
            <circle cx={1610} cy={560} r={214} fill="none" stroke="#00d8ff" strokeWidth={6} filter="url(#glow)" />
          </g>
          {Array.from({length: 14}).map((_, i) => { const a = (i / 14) * 6.283, r = 240 + llegada * 90; return <path key={i} d={`M${1610 + Math.cos(a) * r} ${560 + Math.sin(a) * r} l${Math.cos(a) * 46} ${Math.sin(a) * 46}`} stroke="#8fe9ff" strokeWidth={6} opacity={frame > 112 * k ? Math.max(0, 1 - (frame - 112 * k) / 26) : 0} />; })}
        </svg>
        <div style={{position: "absolute", left: 130, top: 110, width: 1180, fontFamily: grotesk, fontSize: tituloFs, lineHeight: 1.08, color: "#fff"}}>
          {P.titulo.split(" ").map((w, i) => {
            const s = spring({frame: frame - 30 - i * 8, fps, config: {damping: 14, stiffness: 240, mass: 0.8}});
            const c = w.includes(P.clave);
            return <span key={i} style={{display: "inline-block", marginRight: 24, opacity: interpolate(s, [0, 0.25], [0, 1], clamp), transform: `scale(${1 + (1 - s) * 5}) rotate(${(1 - s) * -9}deg)`, transformOrigin: "50% 50%", color: c ? "#00e5ff" : "#fff", textShadow: c ? "0 0 24px #00d8ff" : "none"}}>{w}</span>;
          })}
        </div>
        {P.tags.slice(0, 3).map((t, i) => {
          const fs = Math.min(30, 248 / ((t.length + 3) * 0.6));
          return (
            <div key={i} style={{position: "absolute", left: NODOS[i][0] - 150, top: 860, width: 300, textAlign: "center", opacity: u >= i && frame > 40 * k ? 1 : 0, fontFamily: mono, fontSize: fs, color: "#bff6ff"}}>
              <span style={{border: "2px solid #00d8ff", borderRadius: 40, padding: "10px 24px", background: "#04102acc", whiteSpace: "nowrap"}}>0{i + 1} {t}</span>
            </div>);
        })}
        <div style={{position: "absolute", left: 1410, top: 830, width: 400, textAlign: "center", transform: `scale(${llegada})`, fontFamily: grotesk, fontSize: finalFs, color: "#00e5ff", textShadow: "0 0 20px #00d8ff"}}>{P.final} ✓✓</div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0004 3px 5px)"}} />
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000b 100%)"}} />
    </AbsoluteFill>
    </AbsoluteFill>
  );
};

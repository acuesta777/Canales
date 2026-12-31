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
  // El tiempo de la transmisión empieza después del pliegue
  const u = interpolate(frame, [60 * k, 112 * k], [0, 3], clamp);
  const acerca = interpolate(frame, [112 * k, D], [1, 1.08], {...clamp, easing: Easing.in(Easing.poly(4))});
  // giro sobre el propio eje, de abajo hacia arriba
  const rev = (d: number) => spring({frame: frame - d * k, fps, config: {damping: 14}});
  const nodo = (i: number) => (i === 3 ? rev(72) : rev(46 + i * 6));
  const llegada = spring({frame: frame - 112 * k, fps, config: {damping: 11}});
  const flipY = (s: number) => Math.max(0.001, Math.cos((1 - s) * Math.PI / 2));
  const NODOS: Pt[] = [CABLES[0][0], CABLES[1][0], CABLES[2][0]];
  const paquete = (t: number): Pt => bez(CABLES[Math.min(2, Math.floor(t))], t >= 3 ? 1 : t % 1);
  const d = (c: Pt[]) => `M${c[0]} C${c[1]} ${c[2]} ${c[3]}`;

  // Pliegue 3D por mitades
  const fL = interpolate(frame, [0, 34 * k], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const fR = interpolate(frame, [8 * k, 42 * k], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const plegando = frame < 42 * k;

  const escena = (
    <>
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
            {CABLES.map((c, i) => <g key={i}><path d={d(c)} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - interpolate(frame, [(52 + i * 14) * k, (76 + i * 14) * k], [0, 1], clamp)} /><path d={d(c)} strokeDasharray="4 22" strokeDashoffset={-frame * 3} opacity={interpolate(frame, [66 * k, 82 * k], [0, 0.8], clamp)} /></g>)}
            {NODOS.map(([x, y], i) => <g key={i} transform={`translate(${x} ${y}) scale(1 ${flipY(nodo(i))})`} opacity={interpolate(nodo(i), [0, 0.15], [0, 1], clamp)}><circle r={46} fill="#071640" /><circle r={16} /><path d="M-30 -58h60M-18 -74h36" /></g>)}
            {[1, 2].map((i) => u >= i && <circle key={i} cx={NODOS[i][0]} cy={NODOS[i][1]} r={46 + (u - i) * 140} strokeWidth={3} opacity={Math.max(0, 1 - (u - i) * 1.6)} />)}
          </g>
          {u > 0 && u < 3 && <g filter="url(#glow)">{Array.from({length: 9}).map((_, i) => { const [x, y] = paquete(Math.max(0, u - i * 0.035)); return <circle key={i} cx={x} cy={y} r={18 - i * 1.8} fill="#fff" opacity={1 - i * 0.11} />; })}</g>}
          {/* destino: el personaje */}
          <g opacity={interpolate(nodo(3), [0, 0.15], [0, 1], clamp)} transform={`translate(1610 560) scale(1 ${flipY(nodo(3))}) translate(-1610 -560)`}>
            <image href={staticFile(P.foto)} x={1400} y={350} width={420} height={420} preserveAspectRatio="xMidYMin slice" clipPath="url(#ret)" />
            <circle cx={1610} cy={560} r={214} fill="none" stroke="#00d8ff" strokeWidth={6} filter="url(#glow)" />
          </g>
          {Array.from({length: 14}).map((_, i) => { const a = (i / 14) * 6.283, r = 240 + llegada * 90; return <path key={i} d={`M${1610 + Math.cos(a) * r} ${560 + Math.sin(a) * r} l${Math.cos(a) * 46} ${Math.sin(a) * 46}`} stroke="#8fe9ff" strokeWidth={6} opacity={frame > 112 * k ? Math.max(0, 1 - (frame - 112 * k) / 26) : 0} />; })}
        </svg>
        <div style={{position: "absolute", left: 130, top: 110, width: 1180, fontFamily: grotesk, fontSize: P.titulo.length > 24 ? 84 : 110, lineHeight: 1.08, color: "#fff"}}>
          {P.titulo.split(" ").map((w, i) => { const s = rev(84 + i * 5); const c = w.includes(P.clave); return <span key={i} style={{display: "inline-block", marginRight: 24, opacity: interpolate(s, [0, 0.2], [0, 1], clamp), transform: `perspective(500px) rotateX(${(1 - s) * 90}deg)`, transformOrigin: "50% 50%", color: c ? "#00e5ff" : "#fff", textShadow: c ? "0 0 24px #00d8ff" : "none"}}>{w}</span>; })}
        </div>
        {P.tags.slice(0, 3).map((t, i) => { const s = rev(36 + i * 4); return (
          <div key={i} style={{position: "absolute", left: NODOS[i][0] - 150, top: 860, width: 300, textAlign: "center", opacity: interpolate(s, [0, 0.2], [0, 1], clamp), transform: `perspective(500px) rotateX(${(1 - s) * 90}deg)`, transformOrigin: "50% 50%", fontFamily: mono, fontSize: 30, color: "#bff6ff"}}>
            <span style={{border: "2px solid #00d8ff", borderRadius: 40, padding: "10px 24px", background: "#04102acc", whiteSpace: "nowrap"}}>0{i + 1} {t}</span>
          </div>); })}
        <div style={{position: "absolute", left: 1410, top: 830, width: 400, textAlign: "center", opacity: interpolate(llegada, [0, 0.2], [0, 1], clamp), transform: `perspective(500px) rotateX(${(1 - llegada) * 90}deg)`, transformOrigin: "50% 50%", fontFamily: grotesk, fontSize: 44, color: "#00e5ff", textShadow: "0 0 20px #00d8ff"}}>{P.final} ✓✓</div>
      </AbsoluteFill>
    </>
  );

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #0d2150, #040a1e 75%)", overflow: "hidden"}}>
      <AbsoluteFill style={{background: "radial-gradient(circle at 8% 95%, #00d8ff55, transparent 40%), radial-gradient(circle at 92% 8%, #8b4dff66, transparent 40%)"}} />
      {plegando ? (
        <AbsoluteFill style={{perspective: 1400, perspectiveOrigin: "50% 50%"}}>
          <AbsoluteFill style={{clipPath: "inset(0 50% 0 0)", transformOrigin: "0% 50%", transform: `rotateY(${-(1 - fL) * 100}deg) rotateX(${(1 - fL) * 18}deg)`, opacity: interpolate(fL, [0, 0.15], [0, 1], clamp)}}>{escena}</AbsoluteFill>
          <AbsoluteFill style={{clipPath: "inset(0 0 0 50%)", transformOrigin: "100% 50%", transform: `rotateY(${(1 - fR) * 100}deg) rotateX(${-(1 - fR) * 18}deg)`, opacity: interpolate(fR, [0, 0.15], [0, 1], clamp)}}>{escena}</AbsoluteFill>
        </AbsoluteFill>
      ) : (
        <AbsoluteFill>{escena}</AbsoluteFill>
      )}
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0004 3px 5px)"}} />
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000b 100%)"}} />
    </AbsoluteFill>
  );
};

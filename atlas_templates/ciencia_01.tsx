import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/Inter";

const inter = loadFont("normal", {weights: ["900"], subsets: ["latin"]}).fontFamily;
export type Ciencia01Props = {titulo: string; clave: string; dato: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Ciencia01: React.FC<Ciencia01Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const cam = interpolate(frame, [0, D], [0, 1], {easing: Easing.inOut(Easing.sin)});
  const obj = spring({frame: frame - 6, fps, config: {damping: 15, stiffness: 70}});
  const linea = interpolate(frame, [78, 98], [0, 1], clamp);
  const CX = 1320, CY = 580, R = 300;
  const particulas = (delante: boolean) => Array.from({length: 70}).map((_, i) => {
    const a = random("a" + i) * 6.283 + frame * (0.012 + random("v" + i) * 0.012), r = 420 + random("r" + i) * 130;
    if (Math.sin(a) > 0 !== delante) return null;
    return <circle key={i} cx={CX + Math.cos(a) * r} cy={CY + Math.sin(a) * r * 0.27 + (random("d" + i) - 0.5) * 26} r={3 + random("s" + i) * 7} fill={["#ffd27a", "#c7b8ff", "#8fd8ff"][i % 3]} opacity={delante ? 0.95 : 0.55} />;
  });

  return (
    <AbsoluteFill style={{background: "linear-gradient(160deg,#0a1030,#2b1560 70%,#4a1d70)", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${1 + cam * 0.09}) translateX(${-cam * 30}px)`}}>
        <svg width={1920} height={1080}>
          <defs><filter id="neb" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation={90} /></filter>
            <radialGradient id="luna" cx="35%" cy="30%" r="75%"><stop offset=".55" stopColor="#000" stopOpacity={0} /><stop offset="1" stopColor="#140a30" stopOpacity={0.75} /></radialGradient>
            <clipPath id="planeta"><circle cx={CX} cy={CY} r={R} /></clipPath></defs>
          <circle cx={420} cy={820} r={260} fill="#2f6bd8" opacity={0.45} filter="url(#neb)" /><circle cx={1600} cy={180} r={230} fill="#c2408f" opacity={0.35} filter="url(#neb)" />
          {[1, 2, 3].map((c) => <g key={c} transform={`translate(${-cam * c * 24} 0)`}>{Array.from({length: 60}).map((_, i) => <circle key={i} cx={random(`x${c}-${i}`) * 2000} cy={random(`y${c}-${i}`) * 1080} r={c * 0.8} fill="#fff" opacity={0.35 + 0.6 * Math.abs(Math.sin(frame / 16 + i * c))} />)}</g>)}
          {[[200, 170], [860, 940], [1780, 640]].map(([x, y], i) => { const t = 16 + Math.sin(frame / 8 + i) * 9; return <path key={i} d={`M${x - t} ${y}H${x + t}M${x} ${y - t}V${y + t}`} stroke="#fff" strokeWidth={3} />; })}
          <g transform={`translate(0 ${(1 - obj) * 500})`}>
            <g transform={`translate(${CX} ${CY}) scale(${0.55 + 0.45 * obj}) translate(${-CX} ${-CY})`}>
              {particulas(false)}
              <circle cx={CX} cy={CY} r={R + 26} fill="#8fd8ff" opacity={0.16} />
              <image href={staticFile(P.foto)} x={CX - R} y={CY - R} width={2 * R} height={2 * R} preserveAspectRatio="xMidYMin slice" clipPath="url(#planeta)" />
              <circle cx={CX} cy={CY} r={R} fill="url(#luna)" />
              <circle cx={CX} cy={CY} r={R - 4} fill="none" stroke="#bfe9ff" strokeWidth={8} opacity={0.7} />
              {particulas(true)}
            </g>
          </g>
          <circle cx={1080} cy={420} r={13} fill="#ffd27a" opacity={linea > 0 ? 1 : 0} />
          <path d="M1080 420 L930 740 H180" fill="none" stroke="#ffd27a" strokeWidth={4} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - linea} opacity={linea > 0 ? 1 : 0} />
        </svg>
        <div style={{position: "absolute", left: 130, top: 130, width: 800, fontFamily: inter, fontSize: P.titulo.length > 24 ? 84 : 108, lineHeight: 1.08, color: "#fff"}}>
          {P.titulo.split(" ").map((w, i) => { const s = spring({frame: frame - 14 - i * 5, fps, config: {damping: 14}}); return <span key={i} style={{display: "inline-block", marginRight: 26, opacity: s, transform: `translateY(${(1 - s) * 60}px)`, color: w.includes(P.clave) ? "#ffd27a" : "#fff"}}>{w}</span>; })}
        </div>
        <div style={{position: "absolute", left: 180, top: 770, width: 720, fontFamily: inter, fontSize: 42, lineHeight: 1.3, color: "#e8e4ff", opacity: interpolate(frame, [96, 110], [0, 1], clamp)}}>{P.dato}</div>
      </AbsoluteFill>
      <svg width={1920} height={1080} style={{position: "absolute", opacity: 0.1, mixBlendMode: "overlay"}}><filter id="g"><feTurbulence baseFrequency="0.9" seed={frame} /></filter><rect width={1920} height={1080} filter="url(#g)" /></svg>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000a 100%)"}} />
    </AbsoluteFill>
  );
};

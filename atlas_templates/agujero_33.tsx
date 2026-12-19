import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadSyne} from "@remotion/google-fonts/Syne";
import {loadFont as loadMono} from "@remotion/google-fonts/SpaceMono";

const syne = loadSyne("normal", {weights: ["800"], subsets: ["latin"]}).fontFamily;
const mono = loadMono("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Agujero33Props = {titulo: string; remate: string; etiqueta: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const CX = 1150, CY = 570, R = 190;

export const Agujero33: React.FC<Agujero33Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const nace = spring({frame: frame - 4, fps, config: {damping: 18, stiffness: 35}});
  const tit = spring({frame: frame - 10, fps, config: {damping: 16}});
  const zoom = interpolate(frame, [78 * k, 128 * k], [0, 1], {...clamp, easing: Easing.in(Easing.poly(4))});
  const fin = interpolate(frame, [112 * k, 132 * k], [0, 1], clamp);

  const disco = (delante: boolean) => (
    <g transform={`translate(${CX} ${CY}) rotate(-8)`} clipPath={`url(#${delante ? "abajo" : "arriba"})`} fill="none">
      {Array.from({length: 34}).map((_, i) => { const r = R * 1.25 + i * 11; return <ellipse key={i} rx={r} ry={r * 0.24} stroke="url(#fuego)" strokeWidth={9} strokeDasharray={`${60 + random("d" + i) * 200} ${20 + random("g" + i) * 70}`} strokeDashoffset={-frame * (26 - i * 0.6)} opacity={1 - i / 40} />; })}
    </g>
  );

  return (
    <AbsoluteFill style={{background: "#030206", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${1 + zoom * 7})`, transformOrigin: `${CX}px ${CY}px`, opacity: 1 - fin}}>
        <svg width={1920} height={1080}>
          <defs>
            <linearGradient id="fuego" gradientUnits="userSpaceOnUse" x1={-620} x2={620} y1={0} y2={0}><stop offset="0" stopColor="#ffb14a" /><stop offset=".25" stopColor="#fff4d6" /><stop offset=".6" stopColor="#ff8a1f" /><stop offset="1" stopColor="#7a1206" /></linearGradient>
            <clipPath id="arriba"><rect x={-900} y={-500} width={1800} height={500} /></clipPath><clipPath id="abajo"><rect x={-900} y={0} width={1800} height={500} /></clipPath>
            <clipPath id="sombra"><circle cx={CX} cy={CY} r={R} /></clipPath>
            <radialGradient id="neb"><stop offset="0" stopColor="#4a2a7a" stopOpacity={0.35} /><stop offset="1" stopColor="#4a2a7a" stopOpacity={0} /></radialGradient>
            <radialGradient id="borde"><stop offset=".45" stopColor="#000" stopOpacity={0} /><stop offset="1" stopColor="#000" /></radialGradient>
            <filter id="bloom" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation={14} result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
          </defs>
          <ellipse cx={300} cy={850} rx={700} ry={400} fill="url(#neb)" />
          {Array.from({length: 320}).map((_, i) => { const x = random("x" + i) * 1920 - CX, y = random("y" + i) * 1080 - CY, r = Math.hypot(x, y), r2 = (r + Math.sqrt(r * r + 4 * (R * 1.3) ** 2)) / 2, a = Math.atan2(y, x), t = Math.min(10, (R * R) / (r + 40) / 6); return <ellipse key={i} cx={CX + Math.cos(a) * r2} cy={CY + Math.sin(a) * r2} rx={(random("s" + i) * 1.6 + 0.5) * (1 + zoom * 8)} ry={random("s" + i) * 1.6 + 0.5 + t * 0.4} transform={`rotate(${(a * 180) / Math.PI} ${CX + Math.cos(a) * r2} ${CY + Math.sin(a) * r2})`} fill="#e8ecff" opacity={0.3 + random("o" + i) * 0.6} />; })}
          <g transform={`translate(${CX} ${CY}) scale(${nace}) translate(${-CX} ${-CY})`}>
            <g filter="url(#bloom)">{disco(false)}
              {[0, 1, 2, 3].map((i) => <ellipse key={i} cx={CX} cy={CY - i * 5} rx={R + 16 + i * 9} ry={R + 12 + i * 12} fill="none" stroke="#ff9a2e" strokeWidth={7} opacity={0.8 - i * 0.18} />)}
            </g>
            <circle cx={CX} cy={CY} r={R} fill="#000" />
            {/* el personaje, tragado por la sombra */}
            <image href={staticFile(P.foto)} x={CX - R} y={CY - R} width={2 * R} height={2 * R} preserveAspectRatio="xMidYMin slice" clipPath="url(#sombra)" opacity={0.92} />
            <circle cx={CX} cy={CY} r={R} fill="url(#borde)" />
            <circle cx={CX} cy={CY} r={R + 4} fill="none" stroke="#fff3d0" strokeWidth={5} filter="url(#bloom)" />
            <g filter="url(#bloom)">{disco(true)}</g>
          </g>
          {/* etiqueta con línea guía */}
          <g opacity={interpolate(frame, [34, 44, 70 * k, 80 * k], [0, 1, 1, 0], clamp)}>
            <path d={`M${CX + 150} ${CY - 130} L1560 250 H1840`} fill="none" stroke="#cfd6ff" strokeWidth={2} />
          </g>
          {Array.from({length: 90}).map((_, i) => { const a = random("z" + i) * 6.283, r = 200 + random("w" + i) * 700; return <path key={i} d={`M${CX + Math.cos(a) * r * 0.3} ${CY + Math.sin(a) * r * 0.3}L${CX + Math.cos(a) * r * 0.3 * (1 + zoom * 3)} ${CY + Math.sin(a) * r * 0.3 * (1 + zoom * 3)}`} stroke="#ffd9a0" strokeWidth={1.2} opacity={zoom} />; })}
          <path d="M50 110V50H110 M1810 50H1870V110 M1870 970V1030H1810 M110 1030H50V970" fill="none" stroke="#8b93c4" strokeWidth={3} />
        </svg>
        <div style={{position: "absolute", left: 1570, top: 205, fontFamily: mono, fontSize: 30, color: "#cfd6ff", opacity: interpolate(frame, [40, 50, 70 * k, 80 * k], [0, 1, 1, 0], clamp)}}>{P.etiqueta}</div>
        <div style={{position: "absolute", left: 110, top: 100, width: 820, fontFamily: syne, fontSize: P.titulo.length > 24 ? 70 : 92, lineHeight: 1.12, color: "#fff", opacity: tit, filter: `blur(${(1 - tit) * 18}px)`, textShadow: "0 0 30px #000"}}>{P.titulo}</div>
        <div style={{position: "absolute", left: 90, bottom: 80, fontFamily: mono, fontSize: 24, color: "#8b93c4"}}>r = {(10 - zoom * 9).toFixed(2)} Rs</div>
      </AbsoluteFill>
      <AbsoluteFill style={{justifyContent: "center", alignItems: "center", opacity: fin}}>
        <div style={{width: 340, height: 340, borderRadius: "50%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", boxShadow: "0 0 0 5px #fff3d0, 0 0 60px #ff8a1f"}} />
        <div style={{marginTop: 50, maxWidth: 1500, textAlign: "center", fontFamily: syne, fontSize: 76, color: "#fff", textTransform: "uppercase", letterSpacing: interpolate(fin, [0, 1], [34, 6])}}>{P.remate}</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadPlayfair} from "@remotion/google-fonts/PlayfairDisplay";
import {loadFont as loadJosefin} from "@remotion/google-fonts/JosefinSans";

const playfair = loadPlayfair("normal", {weights: ["900"], subsets: ["latin"]}).fontFamily;
const josefin = loadJosefin("normal", {weights: ["300"], subsets: ["latin"]}).fontFamily;
export type Deco30Props = {izquierda: string; derecha: string; bajada: string; placa: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Deco30: React.FC<Deco30Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const marco = interpolate(frame, [0, 34], [0, 1], clamp);
  const rayos = interpolate(frame, [6, 50], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const sube = spring({frame: frame - 12, fps, config: {damping: 16, stiffness: 50}});
  const tit = spring({frame: frame - 30, fps, config: {damping: 20}});
  const abre = spring({frame: frame - 76 * k, fps, config: {damping: 15, stiffness: 60}});
  const placa = spring({frame: frame - 92 * k, fps, config: {damping: 12}});
  const push = interpolate(frame, [0, D], [1, 1.06]);
  const texto: React.CSSProperties = {position: "absolute", top: 120, width: 620, fontFamily: playfair, fontWeight: 900, textTransform: "uppercase", fontVariantNumeric: "lining-nums", backgroundImage: "linear-gradient(180deg,#fff0bd,#d9a93e 52%,#7d5712)", WebkitBackgroundClip: "text", color: "transparent", lineHeight: 1.08};
  // la palabra más larga tiene que caber en los 620 px del costado
  const talla = (t: string) => Math.min(t.length > 18 ? 68 : 92, Math.floor(620 / (Math.max(...t.split(" ").map((w) => w.length)) * 0.78)));

  return (
    <AbsoluteFill style={{background: "#060508", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${push})`}}>
        <svg width={1920} height={1080} style={{position: "absolute"}}>
          <defs>
            <linearGradient id="oro" gradientUnits="userSpaceOnUse" x1={0} y1={0} x2={260} y2={140} spreadMethod="reflect" gradientTransform={`translate(${frame * 7} 0)`}>
              <stop offset="0" stopColor="#7a5514" /><stop offset=".45" stopColor="#d8ad49" /><stop offset=".62" stopColor="#fff3c2" /><stop offset="1" stopColor="#8d661d" />
            </linearGradient>
            <radialGradient id="res" cx="50%" cy="100%" r="80%"><stop offset="0" stopColor="#6b4310" stopOpacity={0.8} /><stop offset="1" stopColor="#6b4310" stopOpacity={0} /></radialGradient>
          </defs>
          <rect width={1920} height={1080} fill="url(#res)" />
          {/* reflectores */}
          {[-1, 1].map((l) => <path key={l} d={`M${960 + l * 260} 1080 L${960 + l * (520 + Math.sin(frame / 25) * 220)} -40 L${960 + l * (760 + Math.sin(frame / 25) * 220)} -40 Z`} fill="#ffe9a8" opacity={0.06} />)}
          {/* sol de rayos */}
          {Array.from({length: 25}).map((_, i) => { const a = Math.PI + (i / 24) * Math.PI, r = (i % 2 ? 640 : 820) * rayos; return <path key={i} d={`M960 1010 L${960 + Math.cos(a - 0.025) * r} ${1010 + Math.sin(a - 0.025) * r} L${960 + Math.cos(a + 0.025) * r} ${1010 + Math.sin(a + 0.025) * r} Z`} fill="url(#oro)" opacity={0.5} />; })}
          {/* rascacielos */}
          <g transform={`translate(0 ${(1 - sube) * 800})`}>
            {[[260, 700], [200, 560], [140, 430], [80, 320]].map(([w, y], i) => (
              <g key={i}><rect x={960 - w / 2} y={y} width={w} height={1010 - y} fill="#0d0b0e" stroke="url(#oro)" strokeWidth={4} />
                {Array.from({length: Math.floor(w / 24)}).map((_, j) => <path key={j} d={`M${960 - w / 2 + 14 + j * 24} ${y + 14}V1010`} stroke="url(#oro)" strokeWidth={1.5} opacity={0.6} />)}
                {Array.from({length: 6}).map((_, j) => <rect key={j} x={960 - w / 2 + 20 + ((j * 47 + i * 29) % (w - 40))} y={y + 24 + j * 22} width={8} height={12} fill="#ffe7a0" opacity={frame > 34 + i * 6 + j * 3 ? 0.95 : 0} />)}</g>))}
            {[92, 68, 44].map((r, i) => <path key={i} d={`M${960 - r} ${320 - i * 26} A${r} ${r} 0 0 1 ${960 + r} ${320 - i * 26}`} fill="none" stroke="url(#oro)" strokeWidth={7} />)}
            <path d="M960 40 L972 225 H948 Z" fill="url(#oro)" />
          </g>
          {/* abanicos */}
          {[260, 1660].map((x) => Array.from({length: 13}).map((_, i) => { const a = -90 + (i - 6) * 14 * abre; return (
            <g key={x + "-" + i} transform={`translate(${x} 1000) rotate(${a})`} opacity={abre > 0.02 ? 1 : 0}>
              <path d="M0 0 L230 -22 A231 231 0 0 1 230 22 Z" fill="#14100a" stroke="url(#oro)" strokeWidth={3} /></g>); }))}
          {/* marco */}
          <path d="M40 90H90V40H1830V90H1880V990H1830V1040H90V990H40Z" fill="none" stroke="url(#oro)" strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - marco} />
          <path d="M62 112H112V62H1808V112H1858V968H1808V1018H112V968H62Z" fill="none" stroke="url(#oro)" strokeWidth={2} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - marco} />
          {Array.from({length: 16}).map((_, i) => { const t = (Math.sin(frame / 5 + i * 1.7) + 1) / 2, x = 100 + random("x" + i) * 1720, y = 80 + random("y" + i) * 900; return <path key={i} d={`M${x - 16 * t} ${y}H${x + 16 * t}M${x} ${y - 16 * t}V${y + 16 * t}`} stroke="#fff6d0" strokeWidth={2} />; })}
        </svg>
        <div style={{...texto, left: 150, textAlign: "right", fontSize: talla(P.izquierda), transform: `translateX(${(1 - tit) * -500}px)`, letterSpacing: (1 - tit) * 30, opacity: tit}}>{P.izquierda}</div>
        <div style={{...texto, left: 1150, textAlign: "left", fontSize: talla(P.derecha), transform: `translateX(${(1 - tit) * 500}px)`, letterSpacing: (1 - tit) * 30, opacity: tit}}>{P.derecha}</div>
        {/* retrato en marco octogonal */}
        <div style={{position: "absolute", left: 1210, top: 440, width: 420, height: 440, transform: `scale(${placa})`, background: "linear-gradient(135deg,#7a5514,#fff0bd,#a5781f)", padding: 10, clipPath: "polygon(18% 0,82% 0,100% 18%,100% 82%,82% 100%,18% 100%,0 82%,0 18%)"}}>
          <div style={{width: "100%", height: "100%", clipPath: "polygon(18% 0,82% 0,100% 18%,100% 82%,82% 100%,18% 100%,0 82%,0 18%)", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "sepia(.55) contrast(1.1)"}} />
        </div>
        <div style={{position: "absolute", left: 250, top: 560, width: 440, textAlign: "center", opacity: placa}}>
          <div style={{border: "4px double #d8ad49", background: "#0d0b0e", padding: "14px 20px", fontFamily: playfair, fontWeight: 900, fontSize: P.placa.length > 8 ? 56 : 96, color: "#f3d47e", fontVariantNumeric: "lining-nums"}}>{P.placa}</div>
          <div style={{marginTop: 24, fontFamily: josefin, fontWeight: 300, fontSize: 36, letterSpacing: 6, textTransform: "uppercase", color: "#e8d9ae", lineHeight: 1.4}}>{P.bajada}</div>
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000c 100%)"}} />
    </AbsoluteFill>
  );
};

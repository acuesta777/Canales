import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont as loadArchivo} from "@remotion/google-fonts/ArchivoBlack";
import {loadFont as loadMonoton} from "@remotion/google-fonts/Monoton";

const archivo = loadArchivo("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const monoton = loadMonoton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Synth37Props = {titulo: string; bajada: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const H = 700;

export const Synth37: React.FC<Synth37Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  // Pliegue 3D por mitades (puerta izquierda y derecha)
  const foldL = spring({frame, fps, config: {damping: 20, stiffness: 55}});
  const foldR = spring({frame: frame - 7, fps, config: {damping: 20, stiffness: 55}});
  const angL = (1 - foldL) * -100;
  const angR = (1 - foldR) * 100;
  const sol = spring({frame: frame - 14, fps, config: {damping: 18, stiffness: 30}});
  const tit = spring({frame: frame - 24, fps, config: {damping: 11}});
  const aberr = interpolate(frame, [24, 36], [18, 0], clamp);
  const glitch = frame > D - 30 && frame < D - 24 ? (random("g" + frame) - 0.5) * 60 : 0;
  const baj = spring({frame: frame - 40, fps, config: {damping: 14, stiffness: 90}});
  const texto: React.CSSProperties = {position: "absolute", left: 96, width: 1084, fontFamily: archivo, fontSize: P.titulo.length > 22 ? 84 : 112, lineHeight: 1.08, textTransform: "uppercase"};

  const scene = (
    <svg width={1920} height={1080} style={{display: "block"}}>
      <defs>
        <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffe45e" /><stop offset=".5" stopColor="#ff8a3c" /><stop offset="1" stopColor="#ff2d8d" /></linearGradient>
        <mask id="franjas"><rect width={1920} height={1080} fill="#fff" />{Array.from({length: 9}).map((_, i) => { const t = ((i * 40 + frame * 1.2) % 360); return <rect key={i} x={0} y={420 + t} width={1920} height={2 + t / 22} fill="#000" />; })}</mask>
        <clipPath id="solc"><circle cx={1400} cy={520} r={300} /></clipPath>
        <filter id="gl" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation={5} result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
      </defs>
      {Array.from({length: 110}).map((_, i) => <circle key={i} cx={random("x" + i) * 1920} cy={random("y" + i) * 450} r={random("r" + i) * 2.2} fill="#fff" opacity={0.3 + 0.7 * Math.abs(Math.sin(frame / 14 + i))} />)}
      <g transform={`translate(0 ${(1 - sol) * 420})`} mask="url(#franjas)">
        <circle cx={1400} cy={520} r={300} fill="url(#sg)" />
        <image href={staticFile(P.foto)} x={1100} y={220} width={600} height={600} preserveAspectRatio="xMidYMin slice" clipPath="url(#solc)" />
        <circle cx={1400} cy={520} r={300} fill="url(#sg)" opacity={0.28} />
      </g>
      <path d={`M0 ${H}L180 590L330 660L520 560L760 ${H}Z M1180 ${H}L1420 640L1600 690L1760 580L1920 650V${H}Z`} fill="#1b0540" stroke="#ff2d8d" strokeWidth={4} />
      <rect y={H} width={1920} height={1080 - H} fill="#12032a" />
      <g stroke="#ff2d8d" strokeWidth={3} filter="url(#gl)">
        {Array.from({length: 14}).map((_, i) => { const t = ((i + frame / 12) % 14) / 14; return <path key={"h" + i} d={`M0 ${H + Math.pow(t, 2.2) * 380}H1920`} />; })}
        {Array.from({length: 25}).map((_, i) => <path key={"v" + i} d={`M960 ${H}L${960 + (i - 12) * 330} 1080`} />)}
      </g>
      {[[110, 900, 1], [1840, 880, -1]].map(([x, y, l], i) => <g key={i} transform={`translate(${x} ${y}) scale(${l} 1) rotate(${Math.sin(frame / 20 + i) * 2.5})`} stroke="#0a0118" fill="none" strokeLinecap="round"><path d="M0 120Q20 -140 70 -330" strokeWidth={24} />{[-170, -130, -80, -30, 20, 60].map((a) => <path key={a} d={`M70 -330q${Math.cos((a * Math.PI) / 180) * 90} ${Math.sin((a * Math.PI) / 180) * 90 - 40} ${Math.cos((a * Math.PI) / 180) * 200} ${Math.sin((a * Math.PI) / 180) * 140 + 30}`} strokeWidth={18} />)}</g>)}
    </svg>
  );

  return (
    <AbsoluteFill style={{background: "#0d0230", overflow: "hidden"}}>
      <AbsoluteFill style={{perspective: 2400, perspectiveOrigin: "50% 50%"}}>
        <div style={{position: "absolute", left: 0, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "0% 50%", transform: `rotateY(${angL}deg)`, background: "linear-gradient(#0d0230 0%,#5b1478 45%,#ff5f6d 65%,#12032a 65%)", filter: `brightness(${0.4 + 0.6 * foldL})`}}>
          {scene}
        </div>
        <div style={{position: "absolute", left: 960, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "100% 50%", transform: `rotateY(${angR}deg)`, background: "linear-gradient(#0d0230 0%,#5b1478 45%,#ff5f6d 65%,#12032a 65%)", filter: `brightness(${0.4 + 0.6 * foldR})`}}>
          <div style={{marginLeft: -960}}>{scene}</div>
        </div>
      </AbsoluteFill>
      <div style={{position: "absolute", inset: 0, transform: `translateX(${glitch}px) perspective(1000px) translateY(${(1 - tit) * 170}px) rotateX(${(1 - tit) * 75}deg) skewX(-8deg)`, transformOrigin: "400px 300px", opacity: Math.min(1, tit * 2)}}>
        <div style={{...texto, top: 140, color: "#2b0a5c", WebkitTextStroke: "14px #2b0a5c"}}>{P.titulo}</div>
        {aberr > 0 && <><div style={{...texto, top: 140, color: "#00f0ff", transform: `translateX(${-aberr}px)`}}>{P.titulo}</div><div style={{...texto, top: 140, color: "#ff2d8d", transform: `translateX(${aberr}px)`}}>{P.titulo}</div></>}
        <div style={{...texto, top: 140, color: "#fff", WebkitTextStroke: "7px #fff"}}>{P.titulo}</div>
        <div style={{...texto, top: 140, backgroundImage: `linear-gradient(105deg, transparent ${frame * 2 - 90}%, #fff ${frame * 2 - 80}%, transparent ${frame * 2 - 70}%), linear-gradient(#1b2a8c 0, #7fd4ff 49%, #6a0f52 50%, #ff7ac0 100%)`, backgroundSize: "100% 100%, 100% 1.08em", WebkitBackgroundClip: "text", color: "transparent"}}>{P.titulo}</div>
      </div>
      <div style={{position: "absolute", left: 96, top: 590, width: 1000, fontFamily: monoton, fontSize: 44, color: "#bff9ff", textShadow: "0 0 10px #00f0ff, 0 0 30px #00f0ff", opacity: interpolate(frame, [40, 50], [0, 1], clamp), transformOrigin: "50% 100%", transform: `perspective(900px) translateY(${(1 - baj) * 90}px) rotateX(${(1 - baj) * 80}deg)`}}>{P.bajada}</div>
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0004 3px 5px)"}} />
      <div style={{position: "absolute", left: 0, right: 0, height: 90, top: (frame * 9) % 1200 - 100, background: "linear-gradient(transparent, #ffffff14, transparent)"}} />
    </AbsoluteFill>
  );
};

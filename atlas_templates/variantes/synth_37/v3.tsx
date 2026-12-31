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
  const {fps} = useVideoConfig();
  const ease = (delay: number, dur: number) => spring({frame: frame - delay, fps, durationInFrames: dur, config: {damping: 200}});

  // Progresos de revelado (todo queda quieto; solo se destapa con máscaras)
  const montP = ease(2, 30);
  const discP = ease(4, 26);
  const fotoP = ease(18, 34);
  const sueloP = ease(14, 26);
  const horP = ease(18, 30);
  const vertP = ease(22, 34);
  const palmP = ease(26, 30);
  const tit = ease(14, 28);
  const aberr = interpolate(frame, [14, 26], [18, 0], clamp);

  const montX = interpolate(montP, [0, 1], [-1200, 2800]);
  const titBottomInset = tit > 0.999 ? 0 : 1080 - H;
  const bajP = interpolate(frame, [34, 54], [0, 1], clamp);

  const titLen = P.titulo.length;
  const texto: React.CSSProperties = {position: "absolute", left: 96, width: 1080, fontFamily: archivo, fontSize: titLen > 44 ? 64 : titLen > 22 ? 84 : 112, lineHeight: 1.08, textTransform: "uppercase"};

  return (
    <AbsoluteFill style={{background: "linear-gradient(#0d0230 0%,#5b1478 45%,#ff5f6d 65%,#12032a 65%)", overflow: "hidden"}}>
      <svg width={1920} height={1080}>
        <defs>
          <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffe45e" /><stop offset=".5" stopColor="#ff8a3c" /><stop offset="1" stopColor="#ff2d8d" /></linearGradient>
          <mask id="franjas"><rect width={1920} height={1080} fill="#fff" />{Array.from({length: 9}).map((_, i) => { const t = ((i * 40 + frame * 1.2) % 360); return <rect key={i} x={0} y={420 + t} width={1920} height={2 + t / 22} fill="#000" />; })}</mask>
          <clipPath id="solc"><circle cx={1400} cy={520} r={300} /></clipPath>
          <clipPath id="discrev"><circle cx={1400} cy={520} r={330 * discP} /></clipPath>
          <clipPath id="fotorev"><circle cx={1400} cy={520} r={330 * fotoP} /></clipPath>
          <clipPath id="montrev"><polygon points={`0,0 ${montX},0 ${montX - 700},1080 0,1080`} /></clipPath>
          <clipPath id="suelorev"><rect x={0} y={H} width={1920} height={Math.max(0.01, (1080 - H) * sueloP)} /></clipPath>
          <clipPath id="horrev"><rect x={960 - 960 * horP} y={0} width={Math.max(0.01, 1920 * horP)} height={1080} /></clipPath>
          <clipPath id="palmrev"><rect x={0} y={1080 - 1080 * palmP} width={1920} height={Math.max(0.01, 1080 * palmP)} /></clipPath>
          <filter id="gl" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation={5} result="b" /><feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        {Array.from({length: 110}).map((_, i) => <circle key={i} cx={random("x" + i) * 1920} cy={random("y" + i) * 450} r={random("r" + i) * 2.2} fill="#fff" opacity={0.3 + 0.7 * Math.abs(Math.sin(frame / 14 + i))} />)}
        <g clipPath="url(#discrev)">
          <g mask="url(#franjas)">
            <circle cx={1400} cy={520} r={300} fill="url(#sg)" />
            <g clipPath="url(#fotorev)">
              <image href={staticFile(P.foto)} x={1100} y={220} width={600} height={600} preserveAspectRatio="xMidYMin slice" clipPath="url(#solc)" />
            </g>
            <circle cx={1400} cy={520} r={300} fill="url(#sg)" opacity={0.28} />
          </g>
        </g>
        <g clipPath="url(#montrev)">
          <path d={`M0 ${H}L180 590L330 660L520 560L760 ${H}Z M1180 ${H}L1420 640L1600 690L1760 580L1920 650V${H}Z`} fill="#1b0540" stroke="#ff2d8d" strokeWidth={4} />
        </g>
        <g clipPath="url(#suelorev)">
          <rect y={H} width={1920} height={1080 - H} fill="#12032a" />
        </g>
        <g stroke="#ff2d8d" strokeWidth={3} filter="url(#gl)">
          <g clipPath="url(#horrev)">
            {Array.from({length: 14}).map((_, i) => { const t = ((i + frame / 12) % 14) / 14; return <path key={"h" + i} d={`M0 ${H + Math.pow(t, 2.2) * 380}H1920`} />; })}
          </g>
          {Array.from({length: 25}).map((_, i) => <path key={"v" + i} d={`M960 ${H}L${960 + (i - 12) * 330} 1080`} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - vertP} />)}
        </g>
        <g clipPath="url(#palmrev)">
          {[[110, 900, 1], [1840, 880, -1]].map(([x, y, l], i) => <g key={i} transform={`translate(${x} ${y}) scale(${l} 1) rotate(${Math.sin(frame / 20 + i) * 2.5})`} stroke="#0a0118" fill="none" strokeLinecap="round"><path d="M0 120Q20 -140 70 -330" strokeWidth={24} />{[-170, -130, -80, -30, 20, 60].map((a) => <path key={a} d={`M70 -330q${Math.cos((a * Math.PI) / 180) * 90} ${Math.sin((a * Math.PI) / 180) * 90 - 40} ${Math.cos((a * Math.PI) / 180) * 200} ${Math.sin((a * Math.PI) / 180) * 140 + 30}`} strokeWidth={18} />)}</g>)}
        </g>
      </svg>
      <div style={{position: "absolute", inset: 0, clipPath: `inset(0px 0px ${titBottomInset}px 0px)`}}>
        <div style={{position: "absolute", inset: 0, transform: `translateY(${(1 - tit) * 620}px) skewX(-8deg)`, transformOrigin: "400px 300px"}}>
          <div style={{...texto, top: 140, color: "#2b0a5c", WebkitTextStroke: "14px #2b0a5c"}}>{P.titulo}</div>
          {aberr > 0 && <><div style={{...texto, top: 140, color: "#00f0ff", transform: `translateX(${-aberr}px)`}}>{P.titulo}</div><div style={{...texto, top: 140, color: "#ff2d8d", transform: `translateX(${aberr}px)`}}>{P.titulo}</div></>}
          <div style={{...texto, top: 140, color: "#fff", WebkitTextStroke: "7px #fff"}}>{P.titulo}</div>
          <div style={{...texto, top: 140, backgroundImage: `linear-gradient(105deg, transparent ${frame * 2 - 90}%, #fff ${frame * 2 - 80}%, transparent ${frame * 2 - 70}%), linear-gradient(#1b2a8c 0, #7fd4ff 49%, #6a0f52 50%, #ff7ac0 100%)`, backgroundSize: "100% 100%, 100% 1.08em", WebkitBackgroundClip: "text", color: "transparent"}}>{P.titulo}</div>
        </div>
      </div>
      <div style={{position: "absolute", left: 96, top: 590, width: 1000, fontFamily: monoton, fontSize: 44, color: "#bff9ff", textShadow: "0 0 10px #00f0ff, 0 0 30px #00f0ff", clipPath: bajP >= 1 ? "none" : `inset(-40px ${(1 - bajP) * 100}% -40px -40px)`}}>{P.bajada}</div>
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0004 3px 5px)"}} />
      <div style={{position: "absolute", left: 0, right: 0, height: 90, top: (frame * 9) % 1200 - 100, background: "linear-gradient(transparent, #ffffff14, transparent)"}} />
    </AbsoluteFill>
  );
};

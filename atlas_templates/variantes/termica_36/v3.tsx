import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/SpaceMono";

const mono = loadFont("normal", {weights: ["400", "700"], subsets: ["latin"]}).fontFamily;
export type Termica36Props = {titulo: string; clave: string; alerta: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
// paleta hierro: negro → violeta → magenta → rojo → naranja → amarillo → blanco
const R = "0 0.22 0.6 0.85 0.98 1 1", G = "0 0 0 0.1 0.45 0.85 1", B = "0.03 0.45 0.55 0.2 0 0.15 0.95";

export const Termica36: React.FC<Termica36Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const ease = Easing.inOut(Easing.cubic);
  const prog = (a: number, b: number) => interpolate(frame, [a * k, b * k], [0, 1], {...clamp, easing: ease});

  // REVELADO: todo queda quieto en su sitio final; solo se destapa con máscaras
  const circulo = prog(2, 42);
  const radio = circulo * 1650;
  const diagonal = prog(12, 55);
  const esquinas = prog(30, 55);
  const marco = prog(58, 90);
  const cruz = prog(88, 100);
  const barra = prog(40, 75);
  const alertaP = prog(92, 122);

  const viaja = 1;
  const zoom = 1.1;
  const mx = Math.sin(frame / 17) * 9, my = Math.sin(frame / 11) * 7;
  const x = 1350, y = 420;
  const lado = 300 - viaja * 80;
  const alerta = P.alerta;
  const sombra: React.CSSProperties = {position: "absolute", fontFamily: mono, color: "#fff", textShadow: "0 2px 6px #000"};
  const titS = (i: number) => spring({frame: frame - 20 * k - i * 5, fps, config: {damping: 200}});
  const rise = (p: number): React.CSSProperties => ({display: "inline-block", transform: `translateY(${(1 - p) * 115}%)`});
  const recP = prog(50, 66);
  const maxP = prog(56, 72);
  const dibuja = (p: number) => ({pathLength: 1, strokeDasharray: `${p} 1`} as const);
  const diag = `polygon(0% 0%, ${diagonal * 200}% 0%, ${diagonal * 200 - 100}% 100%, 0% 100%)`;

  return (
    <AbsoluteFill style={{background: "#05030a", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `translate(${mx}px, ${my}px) scale(${zoom})`, transformOrigin: "1350px 420px"}}>
        <svg width={1920} height={1080} style={{position: "absolute", top: 0, left: 0, clipPath: `circle(${radio}px at 1350px 540px)`}}>
          <defs>
            <filter id="hierro" x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
              <feColorMatrix type="saturate" values="0" result="gris" />
              <feTurbulence type="fractalNoise" baseFrequency="0.6" seed={frame} result="ruido" />
              <feComposite in="gris" in2="ruido" operator="arithmetic" k2={1} k3={0.14} k4={-0.07} />
              <feComponentTransfer><feFuncR type="table" tableValues={R} /><feFuncG type="table" tableValues={G} /><feFuncB type="table" tableValues={B} /></feComponentTransfer>
            </filter>
            <filter id="b40" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation={40} /></filter>
          </defs>
          <g filter="url(#hierro)">
            <rect width={1920} height={1080} fill="#141414" /><rect y={880} width={1920} height={200} fill="#2a2a2a" />
            <ellipse cx={1350} cy={620} rx={420} ry={520} fill="#777" filter="url(#b40)" opacity={0.7 + Math.sin(frame / 9) * 0.08} />
            <image href={staticFile(P.foto)} x={1040} y={150} width={620} height={780} preserveAspectRatio="xMidYMin slice" />
            {[0, 1, 2].map((i) => <ellipse key={i} cx={1350 + Math.sin(frame / 10 + i * 2) * 60} cy={160 - ((frame * 3 + i * 90) % 270) * 0.6} rx={70} ry={50} fill="#999" filter="url(#b40)" opacity={0.5} />)}
          </g>
        </svg>
        <svg width={1920} height={1080} style={{position: "absolute", top: 0, left: 0}}>
          <g stroke="#fff" strokeWidth={4} fill="none">
            <path d="M60 130V60H130" {...dibuja(esquinas)} />
            <path d="M1790 60H1860V130" {...dibuja(esquinas)} />
            <path d="M1860 950V1020H1790" {...dibuja(esquinas)} />
            <path d="M130 1020H60V950" {...dibuja(esquinas)} />
            <rect x={x - lado / 2} y={y - lado / 2} width={lado} height={lado} stroke={marco >= 1 && frame % 8 < 5 ? "#ff2a2a" : "#fff"} strokeWidth={8} {...dibuja(marco)} />
            <path d={`M${x - 40} ${y}H${x + 40}`} {...dibuja(cruz)} />
            <path d={`M${x} ${y - 40}V${y + 40}`} {...dibuja(cruz)} />
          </g>
        </svg>
      </AbsoluteFill>
      <div style={{...sombra, left: 110, top: 150, width: 850, fontSize: P.titulo.length > 24 ? 66 : 86, fontWeight: 700, lineHeight: 1.2}}>
        {P.titulo.split(" ").map((w, i) => (
          <span key={i} style={{display: "inline-block", marginRight: 26, clipPath: "inset(0)", color: w.includes(P.clave) ? "#ffd21f" : "#fff"}}>
            <span style={rise(titS(i))}>{w}</span>
          </span>
        ))}
      </div>
      <div style={{...sombra, left: 150, top: 80, fontSize: 30, clipPath: "inset(0)"}}><span style={rise(recP)}><span style={{color: "#ff3030", opacity: frame % 30 < 20 ? 1 : 0}}>● </span>REC 00:00:{String(Math.floor(frame / fps)).padStart(2, "0")}</span></div>
      <div style={{...sombra, left: 1560, top: 80, fontSize: 30, clipPath: "inset(0)"}}><span style={rise(maxP)}>MÁX 38,{frame % 9} °C</span></div>
      <div style={{position: "absolute", right: 90, top: 200, width: 34, height: 660, border: "2px solid #fff", background: "linear-gradient(#fffdf0,#ffd926,#fa7300,#d91a33,#99008c,#380073,#000008)", clipPath: `inset(0 0 ${(1 - barra) * 100}% 0)`}} />
      <div style={{...sombra, left: 110, top: 900, width: 1700, fontSize: alerta.length > 48 ? 40 : 52, lineHeight: 1.15, fontWeight: 700, color: "#ff5a4a", clipPath: `inset(0 ${(1 - alertaP) * 100}% 0 0)`}}>{alerta}</div>
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0005 3px 5px)", clipPath: diag}} />
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000c 100%)", clipPath: diag}} />
      <AbsoluteFill style={{background: "#fff", opacity: interpolate(frame, [0, 8], [1, 0], clamp)}} />
    </AbsoluteFill>
  );
};

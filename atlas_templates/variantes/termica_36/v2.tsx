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
  // golpe seco: entra rápido, frena de golpe y rebota apenas
  const hit = (inicio: number) =>
    spring({frame: Math.max(0, frame - inicio * k), fps, config: {damping: 13, stiffness: 300, mass: 0.6}});
  const viaja = interpolate(frame, [64 * k, 90 * k], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const zoom = interpolate(frame, [0, D], [1, 1.1]);
  const mx = Math.sin(frame / 17) * 9, my = Math.sin(frame / 11) * 7;
  const x = interpolate(viaja, [0, 1], [700, 1350]), y = interpolate(viaja, [0, 1], [760, 420]);
  const lado = 300 - viaja * 80;
  const alerta = P.alerta.slice(0, Math.max(0, Math.floor((frame - 92 * k) * 1.2)));
  const sombra: React.CSSProperties = {position: "absolute", fontFamily: mono, color: "#fff", textShadow: "0 2px 6px #000"};
  const titS = (i: number) => hit(10 + i * 5);

  const pEsq = hit(2);
  const pRec = hit(44);
  const pMax = hit(52);
  const pMira = hit(58);
  const pBar = hit(72);
  const pAl = hit(88);
  const vis = (p: number) => (p > 0.001 ? 1 : 0);
  const escEsq = 1 + (1 - pEsq) * 0.7;
  const escMira = 1 + (1 - pMira) * 2.5;
  const tamTitulo = P.titulo.length > 40 ? 52 : P.titulo.length > 24 ? 66 : 86;
  const tamAlerta = P.alerta.length > 50 ? 40 : 52;

  return (
    <AbsoluteFill style={{background: "#05030a", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `translate(${mx}px, ${my}px) scale(${zoom})`, transformOrigin: "1350px 420px"}}>
        <svg width={1920} height={1080}>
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
          <g stroke="#fff" strokeWidth={4} fill="none">
            <g opacity={vis(pEsq)} transform={`translate(960 540) scale(${escEsq}) translate(-960 -540)`}>
              <path d="M60 130V60H130 M1790 60H1860V130 M1860 950V1020H1790 M130 1020H60V950" />
            </g>
            <g opacity={vis(pMira)} transform={`translate(${x} ${y}) scale(${escMira}) translate(${-x} ${-y})`}>
              <rect x={x - lado / 2} y={y - lado / 2} width={lado} height={lado} stroke={viaja >= 1 && frame % 8 < 5 ? "#ff2a2a" : "#fff"} strokeWidth={viaja >= 1 ? 8 : 3} />
              <path d={`M${x - 40} ${y}H${x + 40}M${x} ${y - 40}V${y + 40}`} />
            </g>
          </g>
        </svg>
      </AbsoluteFill>
      <div style={{...sombra, left: 110, top: 150, width: 850, fontSize: tamTitulo, fontWeight: 700, lineHeight: 1.2}}>
        {P.titulo.split(" ").map((w, i) => <span key={i} style={{display: "inline-block", marginRight: 26, opacity: vis(titS(i)), transform: `translateY(${(1 - titS(i)) * -480}px)`, color: w.includes(P.clave) ? "#ffd21f" : "#fff"}}>{w}</span>)}
      </div>
      <div style={{...sombra, left: 150, top: 80, fontSize: 30, opacity: vis(pRec), transform: `translateX(${(1 - pRec) * -700}px)`}}><span style={{color: "#ff3030", opacity: frame % 30 < 20 ? 1 : 0}}>● </span>REC 00:00:{String(Math.floor(frame / fps)).padStart(2, "0")}</div>
      <div style={{...sombra, left: 1560, top: 80, fontSize: 30, opacity: vis(pMax), transform: `translateY(${(1 - pMax) * -300}px)`}}>MÁX 38,{frame % 9} °C</div>
      <div style={{position: "absolute", right: 90, top: 200, width: 34, height: 660, border: "2px solid #fff", background: "linear-gradient(#fffdf0,#ffd926,#fa7300,#d91a33,#99008c,#380073,#000008)", opacity: vis(pBar), transform: `translateX(${(1 - pBar) * 400}px)`}} />
      <div style={{...sombra, left: 110, top: 900, width: 1700, fontSize: tamAlerta, fontWeight: 700, color: "#ff5a4a", opacity: vis(pAl), transform: `translateY(${(1 - pAl) * 400}px)`}}>{alerta}</div>
      <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #0005 3px 5px)"}} />
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000c 100%)"}} />
      <AbsoluteFill style={{background: "#fff", opacity: interpolate(frame, [0, 8], [1, 0], clamp)}} />
    </AbsoluteFill>
  );
};

import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadSerif} from "@remotion/google-fonts/DMSerifDisplay";
import {loadFont as loadPlayfair} from "@remotion/google-fonts/PlayfairDisplay";

const serif = loadSerif("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const playfair = loadPlayfair("italic", {weights: ["400"], subsets: ["latin"]}).fontFamily;

export type Vitral17Props = {titulo: string; bajada: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const COL = ["#1f4fbf", "#b3202e", "#e0a21f", "#1d8a5a", "#6b2f9e"];

export const Vitral17: React.FC<Vitral17Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const cam = interpolate(frame, [0, D], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});
  const sol = interpolate(frame, [70 * k, 130 * k], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});
  const tit = spring({frame: frame - 10, fps, config: {damping: 22, stiffness: 60}});
  const W = 760, X = 170, TOP = 60, BOT = 940, CX = X + W / 2, CY = 450, R = 270;
  const arco = `M${X} ${BOT} V${TOP + 420} A${W} ${W} 0 0 1 ${CX} ${TOP} A${W} ${W} 0 0 1 ${X + W} ${TOP + 420} V${BOT} Z`;
  const luz = (desde: number) => interpolate(frame, [desde, desde + 6, desde + 18], [0.12, 1.5, 1], clamp);
  const sector = (r0: number, r1: number, a0: number, a1: number) => {
    const p = (r: number, a: number) => `${CX + Math.cos(a) * r} ${CY + Math.sin(a) * r}`;
    return `M${p(r1, a0)} A${r1} ${r1} 0 0 1 ${p(r1, a1)} L${p(r0, a1)} A${r0} ${r0} 0 0 0 ${p(r0, a0)} Z`;
  };

  const vidrios = (
    <g stroke="#0b0806" strokeWidth={9} strokeLinejoin="round">
      {/* fondo: rombos emplomados, se encienden de abajo arriba */}
      {Array.from({length: 11}).map((_, f) => Array.from({length: 7}).map((__, c) => {
        const x = X + c * (W / 6) - (f % 2 ? W / 12 : 0), y = BOT - f * 90;
        return <path key={f + "-" + c} d={`M${x} ${y - 90} L${x + W / 12} ${y} L${x} ${y + 90} L${x - W / 12} ${y} Z`}
          fill={COL[(f * 3 + c * 2) % 5]} style={{filter: `brightness(${luz(14 + f * 4)})`}} />;
      }))}
      {/* rosetón: del centro hacia afuera */}
      {[[R * 0.78, R, 24], [R * 0.6, R * 0.78, 12]].map(([r0, r1, n], an) => Array.from({length: n}).map((_, i) => (
        <path key={an + "r" + i} d={sector(r0, r1, (i / n) * 6.2832, ((i + 1) / n) * 6.2832)} fill={COL[(i + an * 2) % 5]}
          style={{filter: `brightness(${luz(30 - an * 8 + i * 0.4)})`}} />
      )))}
    </g>
  );

  return (
    <AbsoluteFill style={{background: "#0c0a0d", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${1 + cam * 0.06}) rotate(${(cam - 0.5) * 0.6}deg)`}}>
        <svg width={1920} height={1080}>
          <defs>
            <pattern id="sillar" width={240} height={130} patternUnits="userSpaceOnUse">
              <rect width={240} height={130} fill="#231f24" />
              <path d="M0 0H240 M0 65H240 M0 0V65 M120 65V130" stroke="#100d11" strokeWidth={5} fill="none" />
            </pattern>
            <filter id="piedra"><feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves={4} seed={3} />
              <feDiffuseLighting surfaceScale={3} lightingColor="#d9d0c6"><feDistantLight azimuth={135} elevation={50} /></feDiffuseLighting></filter>
            <filter id="vidrio" x="-5%" y="-5%" width="110%" height="110%">
              <feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves={2} seed={7} />
              <feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  .9 0 0 0 -.2" />
              <feComposite in2="SourceGraphic" operator="in" />
              <feBlend in2="SourceGraphic" mode="soft-light" />
            </filter>
            <filter id="bloom"><feGaussianBlur stdDeviation={26} /></filter>
            <filter id="rayo" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation={38} /></filter>
            <clipPath id="arco"><path d={arco} /></clipPath>
            <clipPath id="ojo"><circle cx={CX} cy={CY} r={R * 0.6} /></clipPath>
          </defs>
          <rect width={1920} height={1080} fill="url(#sillar)" />
          <rect width={1920} height={1080} filter="url(#piedra)" style={{mixBlendMode: "multiply"}} opacity={0.75} />
          <path d="M0 940H1920V1080H0Z" fill="#161215" />
          {Array.from({length: 17}).map((_, i) => <path key={i} d={`M${960 + (i - 8) * 110} 940 L${960 + (i - 8) * 260} 1080`} stroke="#070507" strokeWidth={4} />)}
          {/* rayos de color hacia el piso */}
          <g style={{mixBlendMode: "screen"}} filter="url(#rayo)" opacity={0.18 + sol * 0.34}>
            {[0, 1, 2, 3, 4].map((i) => <path key={i} fill={COL[i]} d={`M${X + 90 + i * 130} ${CY - 150} L${X + 220 + i * 130} ${CY - 150} L${X + 640 + i * 250 + sol * 160} 1080 L${X + 380 + i * 250 + sol * 160} 1080 Z`} />)}
          </g>
          <path d={arco} fill="#0b0806" />
          <g clipPath="url(#arco)">
            <g filter="url(#vidrio)">{vidrios}</g>
            {/* retrato emplomado en el centro del rosetón */}
            <g clipPath="url(#ojo)" style={{filter: `brightness(${luz(24)})`}}>
              <image href={staticFile(P.foto)} x={CX - R * 0.6} y={CY - R * 0.6} width={R * 1.2} height={R * 1.2} preserveAspectRatio="xMidYMin slice"
                style={{filter: "sepia(.35) saturate(1.7) contrast(1.1)"}} />
              {[0, 1, 2, 3, 4, 5].map((i) => <path key={i} d={sector(0, R * 0.6, (i / 6) * 6.2832, ((i + 1) / 6) * 6.2832)} fill={COL[i % 5]} opacity={0.14} stroke="#0b0806" strokeWidth={3} strokeOpacity={0.45} style={{mixBlendMode: "screen"}} />)}
            </g>
            <circle cx={CX} cy={CY} r={R * 0.6} fill="none" stroke="#0b0806" strokeWidth={16} />
            <circle cx={CX - 420 + sol * 840} cy={CY - 80} r={170} fill="#fff3c4" opacity={sol > 0 && sol < 1 ? 0.5 : 0} filter="url(#rayo)" style={{mixBlendMode: "screen"}} />
          </g>
          <path d={arco} fill="none" stroke="#6b625a" strokeWidth={34} />
          <path d={arco} fill="none" stroke="#c9bda9" strokeWidth={5} />
          <circle cx={CX} cy={CY} r={R} fill="none" stroke="#6b625a" strokeWidth={16} />
          <g style={{mixBlendMode: "screen"}} opacity={0.25 + sol * 0.25} filter="url(#bloom)" clipPath="url(#arco)">{vidrios}</g>
          {Array.from({length: 70}).map((_, i) => <circle key={i} cx={200 + random("x" + i) * 1400 + Math.sin(frame / 30 + i) * 20} cy={(random("y" + i) * 1000 + frame * (0.3 + random("v" + i))) % 1000} r={1 + random("r" + i) * 2.5} fill="#ffe9b0" opacity={0.25 + 0.4 * Math.abs(Math.sin(frame / 14 + i))} />)}
        </svg>
        <div style={{position: "absolute", left: 1030, right: 90, top: 230, transform: `translateY(${(1 - tit) * 90}px)`, opacity: tit, filter: `blur(${(1 - tit) * 14}px)`, textAlign: "center"}}>
          <div style={{fontFamily: serif, fontSize: P.titulo.length > 22 ? 84 : 112, lineHeight: 1.1, backgroundImage: "linear-gradient(180deg,#fff1c2,#e0a93a 55%,#8c5a12)", WebkitBackgroundClip: "text", color: "transparent"}}>{P.titulo}</div>
          <div style={{width: 220, height: 3, background: "#b98b2e", margin: "34px auto"}} />
          <div style={{fontFamily: playfair, fontStyle: "italic", fontSize: 46, lineHeight: 1.35, color: "#e9dcc0", opacity: interpolate(frame, [70 * k, 90 * k], [0, 1], clamp)}}>{P.bajada}</div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

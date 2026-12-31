import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Caveat";

const caveat = loadFont("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Pizarron13Props = {titulo: string; formula: string; ejemplo: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Pizarron13: React.FC<Pizarron13Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  // todos los tiempos son frames absolutos; la entrada termina en el frame 80
  const barre = (a: number, b: number) => interpolate(frame, [a, b], [0, 1], clamp);
  const traza = (a: number, b: number) => ({pathLength: 1, strokeDasharray: "1 1", strokeDashoffset: 1 - barre(a, b), opacity: barre(a, b) > 0 ? 1 : 0});
  // máquina de escribir: letra por letra
  const tipea = (txt: string, a: number, b: number) => {
    const n = Math.round(barre(a, b) * txt.length);
    return (
      <>
        <span>{txt.slice(0, n)}</span>
        <span style={{opacity: 0}}>{txt.slice(n)}</span>
      </>
    );
  };
  const push = interpolate(frame, [0, D], [1, 1.05]);

  // foto: primero enorme en el centro, luego retrocede a su sitio
  const pop = spring({frame, fps, durationInFrames: 14, config: {damping: 12}});
  const retro = interpolate(frame, [14, 42], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const fScale = interpolate(retro, [0, 1], [1.7, 1]) * pop;
  const fX = interpolate(retro, [0, 1], [-520, 0]);
  const fY = interpolate(retro, [0, 1], [50, 0]);

  // fondo y marcos al final
  const bgO = interpolate(frame, [58, 80], [0, 1], clamp);
  const woodO = interpolate(frame, [68, 80], [0, 1], clamp);

  // la tiza sigue la punta del texto que se está escribiendo
  const [tx, ty] =
    frame < 40 ? [160 + barre(22, 40) * 900, 700]
    : frame < 54 ? [130 + barre(40, 54) * 650, 520 + Math.sin(frame) * 4]
    : [130 + barre(54, 72) * 900, 250 + Math.sin(frame) * 6];
  const chalkOn = frame < 74;

  return (
    <AbsoluteFill style={{background: "#050807", overflow: "hidden"}}>
      <AbsoluteFill style={{background: "radial-gradient(circle at 50% 45%, #2f5d48, #163428 80%)", opacity: bgO}} />
      <AbsoluteFill style={{transform: `scale(${push})`}}>
        <svg width={1920} height={1080} style={{position: "absolute"}}>
          <defs>
            <filter id="man"><feTurbulence type="fractalNoise" baseFrequency="0.003 0.02" numOctaves={3} seed={6} /><feColorMatrix values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 .5 0 0 0 -.18" /></filter>
            <filter id="tiza" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency="0.8" result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale={6} result="d" />
              <feTurbulence type="turbulence" baseFrequency="0.5" seed={4} result="g" /><feColorMatrix in="g" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 -1.6 1.5" result="a" /><feComposite in="d" in2="a" operator="in" /></filter>
            <filter id="blur"><feGaussianBlur stdDeviation={40} /></filter>
          </defs>
          <g opacity={bgO}>
            <rect width={1920} height={1080} filter="url(#man)" opacity={0.6} />
            <path d="M100 800 Q600 560 1300 820 M700 200 Q1300 60 1800 420" stroke="#fff" strokeWidth={130} opacity={0.05} fill="none" filter="url(#blur)" />
            <g fill="#fff" opacity={0.08} fontFamily={caveat} fontSize={70}><text x={1300} y={880}>a² + b² = c²</text><text x={200} y={560}>Σ x / n</text></g>
          </g>
          <g filter="url(#tiza)" fill="none" strokeLinecap="round">
            <ellipse cx={600} cy={720} rx={560} ry={130} stroke="#ffe066" strokeWidth={11} transform="rotate(-2 600 720)" {...traza(24, 38)} />
            {[0, 1, 2].map((i) => <path key={i} d={`M${1180 + i * 8} ${620 + i * 50} l60 ${-30 + i * 14}`} stroke="#ffe066" strokeWidth={9} {...traza(38 + i * 2, 44 + i * 2)} />)}
            <path d="M1140 480 Q1000 520 880 500 m0 0 l30 -24 m-30 24 l32 20" stroke="#ff9ec4" strokeWidth={9} {...traza(44, 56)} />
            <path d="M130 350 Q600 330 1030 356" stroke="#8fd8ff" strokeWidth={9} {...traza(66, 74)} />
            {/* marco de la foto */}
            <path d="M1180 170 H1760 V790 H1180 V158" stroke="#fff" strokeWidth={9} {...traza(66, 80)} />
          </g>
          {Array.from({length: 26}).map((_, i) => { const t = (frame + i * 3) % 24; return <circle key={i} cx={tx + (random("x" + i) - 0.5) * 40} cy={ty + t * 4} r={2} fill="#fff" opacity={chalkOn ? 0.7 - t / 34 : 0} />; })}
          {chalkOn && <rect x={tx} y={ty - 14} width={70} height={22} rx={6} fill="#f2f2ea" transform={`rotate(-35 ${tx} ${ty})`} />}
          <g opacity={woodO}>
            <rect width={1920} height={34} fill="#6b4426" /><rect y={1016} width={1920} height={64} fill="#6b4426" /><rect y={1016} width={1920} height={10} fill="#8d5f38" />
            <rect x={260} y={988} width={200} height={40} rx={8} fill="#4a3a30" /><rect x={520} y={1006} width={80} height={18} rx={6} fill="#f2f2ea" /><rect x={620} y={1006} width={80} height={18} rx={6} fill="#ffe066" />
          </g>
        </svg>
        <div style={{position: "absolute", left: 130, top: 130, width: 940, fontFamily: caveat, fontSize: P.titulo.length > 24 ? 92 : 120, color: "#f4f4ec", lineHeight: 1.05}}>{tipea(P.titulo, 54, 72)}</div>
        <div style={{position: "absolute", left: 130, top: 430, width: 720, fontFamily: caveat, fontSize: 64, color: "#8fd8ff", lineHeight: 1.15}}>{tipea(P.ejemplo, 40, 54)}</div>
        <div style={{position: "absolute", left: 100, top: 660, width: 1000, textAlign: "center", fontFamily: caveat, fontSize: P.formula.length > 22 ? 74 : 96, color: "#ffe066"}}>{tipea(P.formula, 22, 40)}</div>
        <div style={{position: "absolute", left: 1210, top: 200, width: 520, height: 560, transform: `translate(${fX}px, ${fY}px) scale(${fScale}) rotate(2deg)`, backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", border: "10px solid #f4f4ec"}} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

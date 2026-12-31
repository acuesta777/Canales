import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring} from "remotion";
import {loadFont as loadShrikhand} from "@remotion/google-fonts/Shrikhand";
import {loadFont as loadRighteous} from "@remotion/google-fonts/Righteous";

const shrik = loadShrikhand("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const righteous = loadRighteous("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Psico31Props = {titulo: string; bajada: string; centro: string; foto: string};
const COL = ["#ff7a1a", "#e5157a", "#b6f01e", "#5b1e8c", "#ffd21f"];

export const Psico31: React.FC<Psico31Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const flor = 1;
  const derrite = interpolate(frame, [50, D], [0, 34], {extrapolateLeft: "clamp"});
  // progreso 0..1 con ease-out cúbico, termina en a+d
  const ez = (a: number, d: number) => {
    const t = Math.min(1, Math.max(0, (frame - a) / d));
    return 1 - Math.pow(1 - t, 3);
  };
  const lineas: string[] = [];
  P.titulo.split(" ").forEach((w) => { const u = lineas[lineas.length - 1]; if (u !== undefined && (u + " " + w).length <= 15) lineas[lineas.length - 1] = u + " " + w; else lineas.push(w); });
  const talla = lineas.length > 2 ? 100 : 128;
  const altoLinea = talla * 1.3;

  // barrido diagonal general del fondo (0-40)
  const barrido = interpolate(ez(0, 40), [0, 1], [-40, 190]);
  const clipEscena = `polygon(-50% -50%, ${barrido}% -50%, ${barrido - 60}% 150%, -50% 150%)`;
  // flor: círculo que se abre (28-62)
  const rFlor = ez(28, 34) * 800;
  // foto: círculo que se abre sobre la cara (22-56)
  const rCara = ez(22, 34) * 230;
  // bajada: barrido diagonal (46-78)
  const sB = interpolate(ez(46, 32), [0, 1], [0, 190]);
  const clipBajada = `polygon(-100% -50%, ${sB}% -50%, ${sB - 60}% 150%, -100% 150%)`;
  // centro: círculo que se abre (54-80)
  const rCentro = ez(54, 26) * 160;

  return (
    <AbsoluteFill style={{background: "#1d0b36", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${interpolate(frame, [0, D], [1, 1.08])}) rotate(${Math.sin(frame / 30) * 1.2}deg)`}}>
        <svg width={1920} height={1080} style={{clipPath: clipEscena}}>
          <defs>
            <filter id="aceite" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.004" numOctaves={2} result="n" /><feColorMatrix in="n" type="hueRotate" values={String(frame * 2.4)} result="h" /><feDisplacementMap in="SourceGraphic" in2="h" scale={130} /></filter>
            <filter id="gota"><feTurbulence type="fractalNoise" baseFrequency="0.02 0.004" seed={5} result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale={derrite} xChannelSelector="A" yChannelSelector="R" /></filter>
            <linearGradient id="tit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffd21f" /><stop offset=".55" stopColor="#ff7a1a" /><stop offset="1" stopColor="#e5157a" /></linearGradient>
            <pattern id="trama" width={12} height={12} patternUnits="userSpaceOnUse"><circle cx={6} cy={6} r={2.4} fill="#3a1060" /></pattern>
            <clipPath id="cara"><circle cx={1420} cy={560} r={rCara} /></clipPath>
            <clipPath id="abreFlor"><circle cx={1420} cy={560} r={rFlor} /></clipPath>
          </defs>
          <g filter="url(#aceite)">
            {Array.from({length: 26}).map((_, i) => 26 - i).map((i) => <circle key={i} cx={1420} cy={560} r={i * 68 + Math.sin(frame / 8 - i * 0.7) * 16} fill={COL[(i + Math.floor(frame / 9)) % COL.length]} />)}
          </g>
          {Array.from({length: 30}).map((_, i) => {
            const p = ez(8 + i * 0.9, 32);
            return <circle key={i} cx={1360} cy={590} r={i * 46 + 30} fill="none" stroke="#1d0b36" strokeWidth={5} opacity={0.3} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} />;
          })}
          <g transform={`translate(1420 560) rotate(${frame * 0.6})`} style={{mixBlendMode: "screen"}}>{Array.from({length: 18}).map((_, i) => <path key={i} d="M0 0 L1500 -80 L1500 80Z" fill="#ffd21f" opacity={0.18} transform={`rotate(${i * 20})`} />)}</g>
          {/* flor con el personaje en el centro */}
          <g clipPath="url(#abreFlor)">
            <g transform="translate(1420 560)">
              {[[16, 330, "#e5157a", 1], [16, 290, "#b6f01e", -1]].map(([c, r, color, s], j) => <g key={j} transform={`rotate(${(j * 11) + (s as number) * frame * 0.4})`}>{Array.from({length: c as number}).map((_, i) => <ellipse key={i} cx={0} cy={-(r as number) * (0.55 + 0.45 * flor)} rx={30 + 26 * flor} ry={(r as number) * 0.26} fill={color as string} stroke="#1d0b36" strokeWidth={8} transform={`rotate(${(i * 360) / (c as number)})`} />)}</g>)}
            </g>
          </g>
          <circle cx={1420} cy={560} r={246} fill="#ffd21f" stroke="#1d0b36" strokeWidth={14} />
          <image href={staticFile(P.foto)} x={1190} y={330} width={460} height={460} preserveAspectRatio="xMidYMin slice" clipPath="url(#cara)" />
          <rect width={1920} height={1080} fill="url(#trama)" opacity={0.25} style={{mixBlendMode: "multiply"}} />
        </svg>
        <div style={{position: "absolute", left: 120, top: 100, width: 960, fontFamily: shrik, fontSize: talla, lineHeight: 1.3, filter: "url(#gota)"}}>
          {lineas.map((l, i) => {
            const p = ez(8 + i * 10, 26);
            const corte = interpolate(p, [0, 1], [altoLinea + 40, -300]);
            return (
              <div key={i} style={{whiteSpace: "nowrap", clipPath: `inset(${corte}px -300px -300px -300px)`}}>
                <div style={{transform: `translateY(${(1 - p) * altoLinea * 0.5}px)`}}>
                  {l.split("").map((c, j) => { const arco = Math.sin((j / Math.max(1, l.length - 1)) * Math.PI) * 46; return (
                    <span key={j} style={{display: "inline-block", whiteSpace: "pre", transform: `translateY(${-arco}px)`, color: "#ff7a1a", WebkitTextStroke: "16px #1d0b36", paintOrder: "stroke fill", textShadow: "8px 8px 0 #b6f01e"}}>{c}</span>); })}
                </div>
              </div>
            );
          })}
        </div>
        <div style={{position: "absolute", left: 120, top: 780, width: 820, fontFamily: righteous, fontSize: 48, lineHeight: 1.25, color: "#ffd21f", WebkitTextStroke: "10px #1d0b36", paintOrder: "stroke fill", clipPath: clipBajada}}>{P.bajada}</div>
        <div style={{position: "absolute", left: 1220, top: 800, width: 400, textAlign: "center", transform: `rotate(-4deg)`, clipPath: `circle(${rCentro}% at 50% 50%)`, fontFamily: shrik, fontSize: P.centro.length > 7 ? 68 : 92, color: "#b6f01e", WebkitTextStroke: "14px #1d0b36", paintOrder: "stroke fill"}}>{P.centro}</div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 60%, #000a 100%)"}} />
    </AbsoluteFill>
  );
};

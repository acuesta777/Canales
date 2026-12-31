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
  const flor = spring({frame: frame - 78 * k, fps, config: {damping: 7, stiffness: 80}});
  const derrite = interpolate(frame, [50, D], [0, 34], {extrapolateLeft: "clamp"});
  const lineas: string[] = [];
  P.titulo.split(" ").forEach((w) => { const u = lineas[lineas.length - 1]; if (u !== undefined && (u + " " + w).length <= 15) lineas[lineas.length - 1] = u + " " + w; else lineas.push(w); });
  const talla = lineas.length > 2 ? 100 : 128;

  // Pliegue 3D por mitades (puerta izquierda y puerta derecha) + inclinación general
  const puerta = (delay: number) => spring({frame: frame - delay * k, fps, config: {damping: 16, stiffness: 70, overshootClamping: true}});
  const pIzq = puerta(0);
  const pDer = puerta(10);
  const hoja = spring({frame: frame - 4 * k, fps, config: {damping: 18, stiffness: 60, overshootClamping: true}});
  const rotXGeneral = (1 - hoja) * 38;

  // Contenidos: giran sobre su propio eje de abajo hacia arriba
  const giro = (delay: number) => spring({frame: frame - delay * k, fps, config: {damping: 14, stiffness: 90, overshootClamping: true}});
  const gBajada = giro(46);
  const gCentro = giro(58);

  const escena = () => {
    let n = 0;
    return (
      <AbsoluteFill style={{transform: `scale(${interpolate(frame, [0, D], [1, 1.08])}) rotate(${Math.sin(frame / 30) * 1.2}deg)`}}>
        <svg width={1920} height={1080}>
          <defs>
            <filter id="aceite" x="-20%" y="-20%" width="140%" height="140%"><feTurbulence type="fractalNoise" baseFrequency="0.004" numOctaves={2} result="n" /><feColorMatrix in="n" type="hueRotate" values={String(frame * 2.4)} result="h" /><feDisplacementMap in="SourceGraphic" in2="h" scale={130} /></filter>
            <filter id="gota"><feTurbulence type="fractalNoise" baseFrequency="0.02 0.004" seed={5} result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale={derrite} xChannelSelector="A" yChannelSelector="R" /></filter>
            <linearGradient id="tit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#ffd21f" /><stop offset=".55" stopColor="#ff7a1a" /><stop offset="1" stopColor="#e5157a" /></linearGradient>
            <pattern id="trama" width={12} height={12} patternUnits="userSpaceOnUse"><circle cx={6} cy={6} r={2.4} fill="#3a1060" /></pattern>
            <clipPath id="cara"><circle cx={1420} cy={560} r={230} /></clipPath>
          </defs>
          <g filter="url(#aceite)">
            {Array.from({length: 26}).map((_, i) => 26 - i).map((i) => <circle key={i} cx={1420} cy={560} r={i * 68 + Math.sin(frame / 8 - i * 0.7) * 16} fill={COL[(i + Math.floor(frame / 9)) % COL.length]} />)}
          </g>
          {Array.from({length: 30}).map((_, i) => <circle key={i} cx={1360} cy={590} r={i * 46 + 30} fill="none" stroke="#1d0b36" strokeWidth={5} opacity={0.3} />)}
          <g transform={`translate(1420 560) rotate(${frame * 0.6})`} style={{mixBlendMode: "screen"}}>{Array.from({length: 18}).map((_, i) => <path key={i} d="M0 0 L1500 -80 L1500 80Z" fill="#ffd21f" opacity={0.18} transform={`rotate(${i * 20})`} />)}</g>
          {/* flor con el personaje en el centro */}
          <g transform="translate(1420 560)">
            {[[16, 330, "#e5157a", 1], [16, 290, "#b6f01e", -1]].map(([c, r, color, s], j) => <g key={j} transform={`rotate(${(j * 11) + (s as number) * frame * 0.4})`}>{Array.from({length: c as number}).map((_, i) => <ellipse key={i} cx={0} cy={-(r as number) * (0.55 + 0.45 * flor)} rx={30 + 26 * flor} ry={(r as number) * 0.26} fill={color as string} stroke="#1d0b36" strokeWidth={8} transform={`rotate(${(i * 360) / (c as number)})`} />)}</g>)}
          </g>
          <circle cx={1420} cy={560} r={246} fill="#ffd21f" stroke="#1d0b36" strokeWidth={14} />
          <image href={staticFile(P.foto)} x={1190} y={330} width={460} height={460} preserveAspectRatio="xMidYMin slice" clipPath="url(#cara)" />
          <rect width={1920} height={1080} fill="url(#trama)" opacity={0.25} style={{mixBlendMode: "multiply"}} />
        </svg>
        <div style={{position: "absolute", left: 120, top: 100, width: 960, fontFamily: shrik, fontSize: talla, lineHeight: 1.3, filter: "url(#gota)"}}>
          {lineas.map((l, i) => {
            const base = 60 + (lineas.length - 1 - i) * 8;
            return (
              <div key={i} style={{whiteSpace: "nowrap"}}>{l.split("").map((c, j) => {
                const sp = giro(base + n++ * 1.2);
                const arco = Math.sin((j / Math.max(1, l.length - 1)) * Math.PI) * 46;
                return (
                  <span key={j} style={{display: "inline-block", whiteSpace: "pre", transformOrigin: "50% 100%", opacity: sp > 0.001 ? 1 : 0, transform: `translateY(${-arco * sp}px) perspective(700px) rotateX(${(1 - sp) * -100}deg) rotateY(${(1 - sp) * 70}deg)`, color: "#ff7a1a", WebkitTextStroke: "16px #1d0b36", paintOrder: "stroke fill", textShadow: "8px 8px 0 #b6f01e"}}>{c}</span>);
              })}</div>);
          })}
        </div>
        <div style={{position: "absolute", left: 120, top: 780, width: 820, fontFamily: righteous, fontSize: 48, lineHeight: 1.25, color: "#ffd21f", WebkitTextStroke: "10px #1d0b36", paintOrder: "stroke fill", transformOrigin: "50% 100%", opacity: gBajada > 0.001 ? 1 : 0, transform: `perspective(900px) rotateX(${(1 - gBajada) * -95}deg)`}}>{P.bajada}</div>
        <div style={{position: "absolute", left: 1220, top: 800, width: 400, textAlign: "center", transformOrigin: "50% 100%", opacity: gCentro > 0.001 ? 1 : 0, transform: `perspective(900px) rotateX(${(1 - gCentro) * -95}deg) scale(${flor}) rotate(-4deg)`, fontFamily: shrik, fontSize: P.centro.length > 7 ? 68 : 92, color: "#b6f01e", WebkitTextStroke: "14px #1d0b36", paintOrder: "stroke fill"}}>{P.centro}</div>
      </AbsoluteFill>
    );
  };

  return (
    <AbsoluteFill style={{background: "#1d0b36", overflow: "hidden"}}>
      <AbsoluteFill style={{perspective: 1800, perspectiveOrigin: "50% 50%"}}>
        <AbsoluteFill style={{transformStyle: "preserve-3d", transformOrigin: "50% 100%", transform: `rotateX(${rotXGeneral}deg)`}}>
          {/* mitad izquierda: puerta con bisagra en el borde izquierdo */}
          <div style={{position: "absolute", left: 0, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "0% 50%", transform: `rotateY(${-(1 - pIzq) * 105}deg)`, opacity: pIzq > 0.001 ? 1 : 0, background: "#1d0b36"}}>
            <div style={{position: "absolute", left: 0, top: 0, width: 1920, height: 1080, overflow: "hidden"}}>{escena()}</div>
          </div>
          {/* mitad derecha: puerta con bisagra en el borde derecho */}
          <div style={{position: "absolute", left: 960, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "100% 50%", transform: `rotateY(${(1 - pDer) * 105}deg)`, opacity: pDer > 0.001 ? 1 : 0, background: "#1d0b36"}}>
            <div style={{position: "absolute", left: -960, top: 0, width: 1920, height: 1080, overflow: "hidden"}}>{escena()}</div>
          </div>
        </AbsoluteFill>
      </AbsoluteFill>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 60%, #000a 100%)"}} />
    </AbsoluteFill>
  );
};

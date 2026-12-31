import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random, staticFile} from "remotion";
import {loadFont} from "@remotion/google-fonts/JosefinSans";

const josefin = loadFont("normal", {weights: ["200", "300"], subsets: ["latin"]}).fontFamily;
loadFont("italic", {weights: ["300"], subsets: ["latin"]});

export type Sumie18Props = {
  titulo: string;  // lo que anuncia la frase
  frase: string;   // remate
  sello: string;   // iniciales, 2-3 letras
  foto: string;    // retrato del personaje en public/
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const TINTA = "#14120f";

export const Sumie18: React.FC<Sumie18Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const cam = interpolate(frame, [0, D], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});
  const titulo = spring({frame: frame - 8, fps, config: {damping: 30, stiffness: 50}});
  const sello = spring({frame: frame - 34, fps, config: {damping: 11, stiffness: 180}});
  const SX = 1520, SY = 520, R = 310;
  const gota = Math.round(D * 0.55), impacto = gota + 14;
  const cae = interpolate(frame, [gota, impacto], [-60, SY], {...clamp, easing: Easing.in(Easing.quad)});
  const sol = spring({frame: frame - impacto, fps, config: {damping: 14, stiffness: 70}});
  const retrato = interpolate(frame, [impacto + 2, impacto + 34], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});

  // Pliegue 3D por mitades
  const fold = interpolate(frame, [0, 40], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const angIzq = (1 - fold) * 90;
  const angDer = -(1 - fold) * 90;
  const angX = (1 - fold) * 18;
  // contenidos giran sobre su eje, de abajo hacia arriba
  const tTit = interpolate(frame, [34, 70], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const tFra = interpolate(frame, [impacto + 8, impacto + 36], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const tSel = interpolate(frame, [48, 76], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});

  const Bambu = ({x, alto, ancho, desde, sway}: {x: number; alto: number; ancho: number; desde: number; sway: number}) => {
    const n = 6, h = alto / n;
    return (
      <g>
        {Array.from({length: n}).map((_, i) => {
          const s = spring({frame: frame - desde - i * 7, fps, config: {damping: 18, stiffness: 120}});
          const y = 1100 - i * h, dx = x + i * i * sway;
          return frame < desde + i * 7 ? null : (
            <g key={i}>
              <rect x={dx - ancho / 2} y={y - h * s + 8} width={ancho} height={Math.max(0, h * s - 8)} rx={6} fill="url(#tallo)" />
              <path d={`M${dx - ancho * 0.75} ${y - h * s + 10} Q ${dx} ${y - h * s - 6} ${dx + ancho * 0.75} ${y - h * s + 10}`} stroke={TINTA} strokeWidth={9} fill="none" strokeLinecap="round" />
              {i > 1 && Array.from({length: 3}).map((__, k) => {
                const b = spring({frame: frame - desde - i * 7 - 12 - k * 4, fps, config: {damping: 9}});
                const lado = i % 2 ? 1 : -1, ang = (lado > 0 ? 0 : 180) + lado * (8 + k * 24) + Math.sin(frame / 17 + i + k) * 4;
                const L = 150 + random(`h${x}-${i}-${k}`) * 90;
                return <path key={k} d={`M0 0 Q ${L * 0.4} ${-L * 0.14} ${L} ${L * 0.04} Q ${L * 0.45} ${L * 0.11} 0 0 Z`} fill={TINTA}
                  transform={`translate(${dx} ${y - h + 10}) rotate(${ang}) scale(${b})`} />;
              })}
            </g>
          );
        })}
      </g>
    );
  };

  const monte = (y: number, sem: string) => {
    let d = `M -100 ${y}`;
    for (let x = -100; x < 2000; x += 260) d += ` Q ${x + 130} ${y - 90 - random(sem + x) * 190} ${x + 260} ${y - random(sem + "b" + x) * 40}`;
    return d + " L 2100 1100 L -100 1100 Z";
  };

  const escena = (
    <AbsoluteFill style={{background: "#efe6d2", overflow: "hidden"}}>
      {/* papel de arroz: manchas y fibras */}
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", opacity: 0.35}}>
        <filter id="manchas"><feTurbulence type="fractalNoise" baseFrequency="0.006" numOctaves={3} seed={4} /><feColorMatrix type="saturate" values="0" /></filter>
        <filter id="fibras"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.35" numOctaves={2} seed={9} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width={1920} height={1080} filter="url(#manchas)" opacity={0.7} />
        <rect width={1920} height={1080} filter="url(#fibras)" opacity={0.5} />
        {Array.from({length: 40}).map((_, i) => <path key={i} d={`M${random("fx" + i) * 1920} ${random("fy" + i) * 1080} q 14 ${-8 + random("fq" + i) * 16} 34 ${-6 + random("fr" + i) * 12}`} stroke="#7a6a50" strokeWidth={1.2} fill="none" />)}
      </svg>

      <AbsoluteFill style={{transform: `scale(${1 + cam * 0.06}) translateX(${-cam * 26}px)`}}>
        <svg width={1920} height={1080} style={{position: "absolute"}}>
          <defs>
            <filter id="pincel" x="-10%" y="-10%" width="120%" height="120%">
              <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves={3} seed={2} result="r" />
              <feDisplacementMap in="SourceGraphic" in2="r" scale={14} result="d" />
              <feTurbulence type="fractalNoise" baseFrequency="0.5 0.03" numOctaves={2} seed={8} result="seco" />
              <feColorMatrix in="seco" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 2.1" result="m" />
              <feComposite in="d" in2="m" operator="in" />
            </filter>
            <filter id="aguada" x="-20%" y="-20%" width="140%" height="140%">
              <feTurbulence type="fractalNoise" baseFrequency="0.014" numOctaves={3} seed={6} result="r" />
              <feDisplacementMap in="SourceGraphic" in2="r" scale={70} />
              <feGaussianBlur stdDeviation={4} />
            </filter>
            <filter id="niebla" x="-60%" y="-200%" width="220%" height="500%"><feGaussianBlur stdDeviation={45} /></filter>
            <linearGradient id="m" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#3f3c36" stopOpacity={0.55} /><stop offset="1" stopColor="#3f3c36" stopOpacity={0} /></linearGradient>
            <linearGradient id="tallo"><stop offset="0" stopColor="#0d0c0a" /><stop offset="0.5" stopColor="#4d483e" /><stop offset="1" stopColor="#0d0c0a" /></linearGradient>
          </defs>
          <g filter="url(#aguada)"><path d={monte(720, "a")} fill="url(#m)" opacity={0.6 * titulo} /><path d={monte(880, "b")} fill="url(#m)" opacity={titulo} /></g>
          <g filter="url(#niebla)" fill="#efe6d2">{[0, 1, 2].map((i) => <ellipse key={i} cx={300 + i * 700 + cam * (60 + i * 30)} cy={760 + (i % 2) * 110} rx={420} ry={60} opacity={0.9} />)}</g>
          {/* pájaros a lo lejos */}
          {[0, 1, 2].map((i) => { const x = 900 + i * 70 + frame * 1.2, y = 70 + i * 28 + Math.sin(frame / 12 + i) * 8, a = 10 + Math.sin(frame / 4 + i) * 7;
            return <path key={i} d={`M${x - 24} ${y - a} Q ${x - 10} ${y - 4} ${x} ${y} Q ${x + 10} ${y - 4} ${x + 24} ${y - a}`} stroke={TINTA} strokeWidth={3} fill="none" opacity={0.7} />; })}
          <g filter="url(#aguada)" opacity={0.25}><Bambu x={430} alto={820} ancho={26} desde={4} sway={1.6} /></g>
          <g filter="url(#pincel)"><Bambu x={170} alto={1060} ancho={46} desde={10} sway={2.2} /><Bambu x={300} alto={760} ancho={32} desde={24} sway={3} /></g>
          {/* hoja que cae */}
          <path d="M0 0 Q 36 -14 90 4 Q 40 12 0 0 Z" fill={TINTA} transform={`translate(${430 + Math.sin(frame / 14) * 50} ${160 + frame * 3}) rotate(${Math.sin(frame / 10) * 40})`} />
          {/* gota que se vuelve sol */}
          {frame >= gota && frame < impacto && <ellipse cx={SX} cy={cae} rx={13} ry={24} fill={TINTA} />}
          {frame >= impacto && (
            <g>
              <g filter="url(#aguada)"><circle cx={SX} cy={SY} r={365 * sol} fill="#b0392b" opacity={0.55} stroke="#7c1f16" strokeWidth={14} strokeOpacity={0.7} /></g>
              {Array.from({length: 14}).map((_, i) => { const a = random("a" + i) * 6.28, r = 380 + random("r" + i) * 90; return <circle key={i} cx={SX + Math.cos(a) * r * sol} cy={SY + Math.sin(a) * r * sol} r={3 + random("s" + i) * 7} fill="#7c1f16" opacity={0.7} />; })}
              <circle cx={SX} cy={SY} r={(frame - impacto) * 9} fill="none" stroke={TINTA} strokeWidth={2} opacity={Math.max(0, 0.5 - (frame - impacto) / 60)} />
            </g>
          )}
          {/* retrato en tinta: se revela como una mancha que se expande */}
          {frame >= impacto && (
            <g>
              <mask id="mancha" maskUnits="userSpaceOnUse" x={0} y={0} width={1920} height={1080}>
                <g filter="url(#aguada)"><circle cx={SX} cy={SY} r={R * retrato} fill="#fff" /></g>
              </mask>
              <g mask="url(#mancha)">
                <rect x={SX - R - 60} y={SY - R - 60} width={2 * R + 120} height={2 * R + 120} fill="#efe6d2" />
                <image href={staticFile(P.foto)} x={SX - R} y={SY - R} width={2 * R} height={2 * R} preserveAspectRatio="xMidYMin slice"
                  style={{filter: "grayscale(1) contrast(1.2) brightness(1.05)", mixBlendMode: "multiply"}} />
              </g>
              <g filter="url(#pincel)">
                <circle cx={SX} cy={SY} r={R + 8} fill="none" stroke={TINTA} strokeWidth={30} strokeLinecap="round"
                  strokeDasharray={`${retrato * 0.9 * 6.283 * (R + 8)} 9999`} transform={`rotate(110 ${SX} ${SY})`} />
              </g>
            </g>
          )}
        </svg>

        <div style={{position: "absolute", left: 610, top: 170, width: 560, fontFamily: josefin, fontWeight: 200, fontSize: 72, letterSpacing: 12, textTransform: "uppercase", lineHeight: 1.25, color: TINTA,
          opacity: tTit > 0 ? 1 : 0, transformOrigin: "50% 100%", backfaceVisibility: "hidden", transform: `perspective(900px) rotateX(${(1 - tTit) * -90}deg)`}}>{P.titulo}</div>
        <div style={{position: "absolute", left: 600, top: 590, width: 500, textAlign: "center", fontFamily: josefin, fontStyle: "italic", fontWeight: 300, fontSize: 50, letterSpacing: 3, lineHeight: 1.35, color: TINTA,
          opacity: tFra > 0 ? 1 : 0, transformOrigin: "50% 100%", backfaceVisibility: "hidden", transform: `perspective(900px) rotateX(${(1 - tFra) * -90}deg)`}}>{P.frase}</div>
        {/* sello rojo */}
        <div style={{position: "absolute", left: 1730, top: 890, width: 120, height: 120, background: "#b3271c", color: "#f4ead6", display: "flex", alignItems: "center", justifyContent: "center", fontFamily: josefin, fontWeight: 300, fontSize: 52, borderRadius: 8,
          opacity: tSel > 0 ? 0.92 : 0, transformOrigin: "50% 100%", backfaceVisibility: "hidden",
          transform: `perspective(900px) rotateX(${(1 - tSel) * -90}deg) scale(${1.35 - 0.35 * sello}) rotate(${-8 + 4 * sello}deg)`, boxShadow: "inset 0 0 0 5px #b3271c, inset 0 0 0 8px #f4ead6"}}>{P.sello}</div>
      </AbsoluteFill>
    </AbsoluteFill>
  );

  return (
    <AbsoluteFill style={{background: "#efe6d2", overflow: "hidden", perspective: 1800, perspectiveOrigin: "50% 50%"}}>
      <AbsoluteFill style={{transformStyle: "preserve-3d", transform: `rotateX(${angX}deg)`, transformOrigin: "50% 100%"}}>
        {/* mitad izquierda: puerta con bisagra en el borde izquierdo */}
        <AbsoluteFill style={{transformOrigin: "0% 50%", transform: `rotateY(${angIzq}deg)`, backfaceVisibility: "hidden", opacity: fold > 0 ? 1 : 0}}>
          <AbsoluteFill style={{clipPath: "inset(0 50% 0 0)"}}>{escena}</AbsoluteFill>
        </AbsoluteFill>
        {/* mitad derecha: puerta con bisagra en el borde derecho */}
        <AbsoluteFill style={{transformOrigin: "100% 50%", transform: `rotateY(${angDer}deg)`, backfaceVisibility: "hidden", opacity: fold > 0 ? 1 : 0}}>
          <AbsoluteFill style={{clipPath: "inset(0 0 0 50%)"}}>{escena}</AbsoluteFill>
        </AbsoluteFill>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

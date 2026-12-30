import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Montserrat";

const font = loadFont("normal", {weights: ["600", "900"], subsets: ["latin"]}).fontFamily;
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

// Mapa: países reales (Natural Earth, dominio público); se levantan los países de origen y destino
export const Recorrido: React.FC<{origen: string; destino: string}> = ({origen, destino}) => {
  const f = useCurrentFrame(); const {fps, durationInFrames: D} = useVideoConfig();
  const t = interpolate(f, [18, D * 0.7], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const [a, b] = MAPA.puntos;
  const c = [(a[0] + b[0]) / 2, Math.min(a[1], b[1]) - Math.abs(b[0] - a[0]) * 0.22 - 60];
  const x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0];
  const y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1];
  const sube = interpolate(f, [8, 36], [0, 14], clamp);
  const pin = (p: number[], nombre: string, desde: number) => {
    const s = spring({frame: f - desde, fps, config: {damping: 11}});
    return (<g transform={`translate(${p[0]} ${p[1]}) scale(${s})`}>
      <path d="M0 0 C-8 -24 -36 -42 -36 -72 A36 36 0 1 1 36 -72 C36 -42 8 -24 0 0Z" fill="#e63946" />
      <circle cy={-72} r={14} fill="#fff8ea" />
      <text y={68} textAnchor="middle" fontFamily={font} fontWeight={900} fontSize={58} fill="#14213d" stroke="#fff8ea" strokeWidth={14} paintOrder="stroke">{nombre.toUpperCase()}</text>
    </g>);
  };
  return (<AbsoluteFill style={{background: "#7FC4BE"}}><svg width={1920} height={1080}>
    {MAPA.paises.map((p, i) => <path key={i} d={p.d} fill={["#E7D9C7", "#C9BEDA", "#D7B0A9", "#F2E6CF", "#B6B4D8"][i % 5]} stroke="#fff" strokeWidth={2} />)}
    {MAPA.paises.filter((p) => p.marcado).map((p, i) => <g key={"m" + i}>
      <path d={p.d} fill="#00000040" transform={`translate(8 ${10})`} />
      <path d={p.d} fill="#f4a261" stroke="#fff" strokeWidth={4} transform={`translate(0 ${-sube})`} /></g>)}
    <path d={`M${a} Q${c} ${b}`} fill="none" stroke="#14213d" strokeWidth={10} strokeLinecap="round" pathLength={1} strokeDasharray={`${t} 1`} />
    {pin(a, origen, 4)}{pin(b, destino, D * 0.68)}
    <circle cx={x} cy={y} r={22} fill="#ffb703" stroke="#14213d" strokeWidth={7} />
  </svg></AbsoluteFill>);
};

// Comparación: dos cifras dichas en la frase, con la misma unidad
export const Compara: React.FC<{unidad: string; a: string; b: string; va: number; vb: number; na: string; nb: string}> = (P) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  const max = Math.max(P.va, P.vb);
  const barra = (v: number, num: string, nota: string, color: string, desde: number, left: number) => {
    const s = spring({frame: f - desde, fps, config: {damping: 16, mass: 1.1}});
    const h = Math.max(60, 600 * (v / max)) * s;
    return (<div style={{position: "absolute", left, bottom: 150, width: 460, textAlign: "center", fontFamily: font}}>
      <div style={{fontWeight: 900, fontSize: 120, color: "#fff", opacity: Math.min(1, s * 1.5)}}>{num}</div>
      <div style={{height: h, background: color, borderRadius: "24px 24px 0 0"}} />
      <div style={{position: "absolute", top: "100%", width: "100%", marginTop: 24, fontWeight: 600, fontSize: 46, color: "#c9d4f5"}}>{nota}</div>
    </div>);
  };
  return (<AbsoluteFill style={{background: "#14213d"}}>
    <div style={{position: "absolute", top: 60, width: "100%", textAlign: "center", fontFamily: font, fontWeight: 900, fontSize: 60, letterSpacing: 8, color: "#ffb703"}}>{P.unidad}</div>
    {barra(P.va, P.a, P.na, "#3a86a8", 8, 380)}
    {barra(P.vb, P.b, P.nb, "#e63946", 34, 1080)}
    <div style={{position: "absolute", left: 250, right: 250, bottom: 144, height: 6, background: "#fff"}} />
  </AbsoluteFill>);
};

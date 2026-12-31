import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/Montserrat";

const font = loadFont("normal", {weights: ["600", "900"], subsets: ["latin"]}).fontFamily;
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

// Recorrido: el mismo aspecto de mapa real que el mapa con zoom de las fichas (día, noche o arena); la ruta azul se dibuja del origen al destino
const MODOS = [
  {agua: "#9fd3ea", orilla: "#bfe4f3", tierra: "#eceae4", sel: "#fbf9f4", borde: "#a9a6a0", texto: "#3c4043", halo: "#ffffff", pais: "#80868b", carta: "#ffffff", letra: "#202124", chico: "#5f6368", raya: "#d93025", ruta: "#1a73e8"},
  {agua: "#17263c", orilla: "#1d3350", tierra: "#242f3e", sel: "#33435a", borde: "#5b6b82", texto: "#e8d3a8", halo: "#17212e", pais: "#8fa0b8", carta: "#202b3a", letra: "#ffffff", chico: "#b8c4d6", raya: "#e5533f", ruta: "#4d9bff"},
  {agua: "#8cc6e6", orilla: "#b3dcef", tierra: "#e3d5b8", sel: "#f3e9d2", borde: "#a08f6c", texto: "#3b3222", halo: "#fbf6ea", pais: "#7a6a4a", carta: "#ffffff", letra: "#202124", chico: "#5f6368", raya: "#c5221f", ruta: "#1a5fd0"},
];
export const Recorrido: React.FC<{origen: string; destino: string; modo?: number}> = ({origen, destino, modo = 0}) => {
  const f = useCurrentFrame(); const {fps, durationInFrames: D} = useVideoConfig();
  const m = MODOS[modo % MODOS.length];
  const L = "Roboto, 'Helvetica Neue', Arial, sans-serif";
  const mapa: {puntos: number[][]; paises: {d: string; marcado: boolean; n?: string; x?: number; y?: number}[]} = MAPA;
  const t = interpolate(f, [26, D * 0.62], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const [a, b] = mapa.puntos;
  const c = [(a[0] + b[0]) / 2, Math.min(a[1], b[1]) - Math.abs(b[0] - a[0]) * 0.22 - 60];
  const z = 1 + f * 0.0005;                      // la cámara se acerca muy despacio
  const aparece = interpolate(f, [0, 12], [0, 1], clamp);
  const cerca = Math.hypot(a[0] - b[0], a[1] - b[1]) < 260;      // dos lugares muy juntos: un nombre abajo y el otro arriba
  const pin = (p: number[], nombre: string, desde: number, arriba = false) => {
    const s = spring({frame: f - desde, fps, config: {damping: 10}});
    return (<g transform={`translate(${p[0]} ${p[1]})`}>
      <g transform={`scale(${s})`}>
        <ellipse rx={26} ry={9} fill="#000" opacity={0.28} />
        <path d="M0 0 C-5 -34 -44 -49 -44 -90 A44 44 0 1 1 44 -90 C44 -49 5 -34 0 0Z" fill="#ea4335" stroke="#b31412" strokeWidth={3} />
        <circle cy={-90} r={16} fill="#7d0f0b" />
      </g>
      <text y={arriba ? -156 : 62} textAnchor="middle" fontFamily={L} fontWeight="bold" fontSize={56} opacity={interpolate(f, [desde + 4, desde + 14], [0, 1], clamp)}
        fill={m.texto} stroke={m.halo} strokeWidth={10} strokeLinejoin="round" paintOrder="stroke">{nombre}</text>
    </g>);
  };
  const ruta = `M${a} Q${c} ${b}`;
  const orden = [...mapa.paises.filter((p) => !p.marcado), ...mapa.paises.filter((p) => p.marcado)];
  const buscado = `${origen} → ${destino}`;
  return (<AbsoluteFill style={{background: m.agua}}>
    <svg width={1920} height={1080} style={{position: "absolute", opacity: aparece}}>
      <g transform={`translate(960 540) scale(${z}) translate(-960 -540)`}>
        {mapa.paises.map((p, i) => <path key={"o" + i} d={p.d} fill="none" stroke={m.orilla} strokeWidth={26} strokeLinejoin="round" />)}
        {orden.map((p, i) => <path key={i} d={p.d} fill={p.marcado ? m.sel : m.tierra} stroke={m.borde} strokeWidth={2} />)}
        {mapa.paises.filter((p) => p.marcado).map((p, i) => <path key={"m" + i} d={p.d} fill="none" stroke={m.raya} strokeWidth={4} strokeDasharray="14 9" />)}
        {mapa.paises.filter((p) => p.n).map((p, i) => <text key={"n" + i} x={p.x} y={p.y} textAnchor="middle" fontSize={p.marcado ? 44 : 32} fontFamily={L} fontWeight={500} letterSpacing={3}
          fill={m.pais} stroke={m.halo} strokeWidth={6} paintOrder="stroke">{p.n}</text>)}
        <path d={ruta} fill="none" stroke="#ffffff" strokeWidth={20} strokeLinecap="round" pathLength={1} strokeDasharray={`${t} 1`} opacity={t > 0 ? 0.95 : 0} />
        <path d={ruta} fill="none" stroke={m.ruta} strokeWidth={12} strokeLinecap="round" pathLength={1} strokeDasharray={`${t} 1`} opacity={t > 0 ? 1 : 0} />
        {pin(a, origen, 6)}{pin(b, destino, Math.round(D * 0.6), cerca)}
      </g>
    </svg>
    <div style={{position: "absolute", left: 70, top: 64, display: "flex", alignItems: "center", gap: 26, background: m.carta, color: m.letra, borderRadius: 60, padding: "24px 54px 24px 36px",
      fontFamily: L, fontSize: 50, whiteSpace: "pre", boxShadow: "0 6px 26px rgba(0,0,0,.32)", opacity: aparece, transform: `translateY(${(1 - aparece) * -30}px)`}}>
      <svg width="46" height="46" viewBox="0 0 24 24" fill="none" stroke={m.chico} strokeWidth="2.6" strokeLinecap="round"><circle cx="10" cy="10" r="7" /><path d="M15.5 15.5L22 22" /></svg>
      {buscado.slice(0, Math.max(0, Math.round((f - 8) * 0.9)))}
    </div>
  </AbsoluteFill>);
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

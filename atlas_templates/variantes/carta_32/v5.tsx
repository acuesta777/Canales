import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/PlayfairDisplay";

const playfair = loadFont("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Carta32Props = {titulo: string; bajada: string; estrella: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const ORO = "#d9b25a";

export const Carta32: React.FC<Carta32Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const rosa = spring({frame: frame - 14, fps, config: {damping: 14, stiffness: 30}});
  const traza = (a: number, b: number) => interpolate(frame, [a * k, b * k], [0, 1], clamp);
  const enciende = spring({frame: frame - 100 * k, fps, config: {damping: 10}});
  const PX = 1300, PY = 470;
  const C = [[[260, 560], [360, 480], [470, 540], [580, 450], [640, 560]], [[760, 700], [880, 640], [900, 780], [1010, 840]], [[1560, 200], [1660, 280], [1780, 230], [1760, 370]]];

  // IMPRENTA: franjas de impresión (arriba→abajo, alternando izquierda/derecha)
  const N = 12;
  const H = 1080 / N;
  const franjas = Array.from({length: N}).map((_, i) => {
    const t = interpolate(frame, [(i * 3) * k, (i * 3 + 14) * k], [0, 1], clamp);
    if (t >= 1) return null;
    const dir = i % 2 === 0 ? 1 : -1;
    return <div key={i} style={{position: "absolute", left: 0, top: i * H, width: 1920, height: H + 1, background: "#070b1f", transform: `translateX(${dir * t * 1960}px)`}} />;
  });

  // Foto: gris claro y borrosa → nítida
  const rev = traza(24, 90);
  const resto = 1 - rev;
  const fotoFiltro = `grayscale(${resto}) sepia(.6) brightness(${0.75 + 0.3 * enciende + resto * 0.55}) contrast(${1 - resto * 0.55}) blur(${resto * 8}px)`;

  // Sellos que caen desde muy grande
  const sello = (inicio: number, cfg: {damping: number; stiffness: number; mass: number}) => {
    const s = spring({frame: frame - inicio * k, fps, config: cfg});
    const op = interpolate(frame, [inicio * k, inicio * k + 4], [0, 1], clamp);
    return {scale: 1 + (1 - s) * 4.5, op};
  };
  const st = sello(52, {damping: 14, stiffness: 220, mass: 0.9});
  const se = sello(104, {damping: 14, stiffness: 220, mass: 0.9});

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 60% 45%, #1b2c5c, #070b1f 80%)", overflow: "hidden"}}>
      <svg width={1920} height={1080}>
        <g transform={`rotate(${frame * 0.09} ${PX} ${PY})`} fill="none" stroke={ORO}>
          {[380, 480, 600, 750, 900].map((r, i) => <circle key={r} cx={PX} cy={PY} r={r} strokeWidth={1.4} opacity={0.45} strokeDasharray={i % 2 ? "4 10" : undefined} />)}
          {Array.from({length: 24}).map((_, i) => <path key={i} d={`M${PX} ${PY}l${Math.cos((i * Math.PI) / 12) * 900} ${Math.sin((i * Math.PI) / 12) * 900}`} opacity={0.2} />)}
          {Array.from({length: 24}).map((_, i) => <text key={"n" + i} x={PX + Math.cos((i * Math.PI) / 12) * 626} y={PY + Math.sin((i * Math.PI) / 12) * 626} fill={ORO} stroke="none" fontSize={22} fontFamily={playfair}>{i * 15}°</text>)}
          <ellipse cx={PX} cy={PY} rx={700} ry={360} strokeDasharray="3 9" opacity={0.6} />
          {Array.from({length: 220}).map((_, i) => <circle key={"e" + i} cx={random("x" + i) * 2200 - 140} cy={random("y" + i) * 1300 - 110} r={random("r" + i) * 2.4} fill="#f4e6b8" stroke="none" opacity={0.4 + 0.5 * Math.abs(Math.sin(frame / 18 + i))} />)}
        </g>
        {C.map((c, i) => (
          <g key={i}>
            <polyline points={c.map((p) => p.join(",")).join(" ")} fill="none" stroke={ORO} strokeWidth={3} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - traza(22 + i * 14, 50 + i * 14)} />
            {c.map(([x, y], j) => { const s = spring({frame: frame - 16 - i * 14 - j * 4, fps, config: {damping: 9}}); return <g key={j} transform={`translate(${x} ${y}) scale(${s})`}><circle r={18} fill="#ffe9a8" opacity={0.18} /><circle r={5} fill="#fff6d8" /><path d="M-16 0H16M0 -16V16" stroke="#fff6d8" strokeWidth={1.4} /></g>; })}
          </g>))}
        {/* líneas guía hasta la estrella del personaje */}
        <path d={`M580 450 L${PX - 232} ${PY}`} stroke="#ffe9a8" strokeWidth={4} strokeDasharray="10 14" pathLength={undefined} opacity={traza(74, 82)} />
        <path d={`M1560 200 L${PX + 170} ${PY - 160}`} stroke="#ffe9a8" strokeWidth={4} strokeDasharray="10 14" opacity={traza(84, 96)} />
        <circle cx={PX} cy={PY} r={232 + enciende * 40} fill="#ffe9a8" opacity={0.16 * enciende} />
        {Array.from({length: 16}).map((_, i) => <path key={i} d={`M${PX} ${PY}l${Math.cos((i * Math.PI) / 8) * (i % 2 ? 300 : 370) * enciende} ${Math.sin((i * Math.PI) / 8) * (i % 2 ? 300 : 370) * enciende}`} stroke="#ffe9a8" strokeWidth={i % 2 ? 2 : 4} opacity={0.7} />)}
        {/* rosa de los vientos */}
        <g transform={`translate(1700 850) rotate(${(1 - rosa) * 260}) scale(${rosa})`}>
          <circle r={130} fill="none" stroke={ORO} strokeWidth={3} /><circle r={112} fill="none" stroke={ORO} strokeDasharray="2 8" strokeWidth={8} />
          {[0, 45, 90, 135, 180, 225, 270, 315].map((a) => <g key={a} transform={`rotate(${a})`}><path d={`M0 ${a % 90 ? -96 : -150} L18 -18 L0 0Z`} fill={ORO} /><path d={`M0 ${a % 90 ? -96 : -150} L-18 -18 L0 0Z`} fill="#6d5424" /></g>)}
        </g>
        {/* barco y mar grabado */}
        {Array.from({length: 4}).map((_, i) => <path key={i} d={`M0 ${950 + i * 30} q60 -24 120 0 ${Array.from({length: 16}).map(() => "t120 0").join(" ")}`} transform={`translate(${Math.sin(frame / 16 + i) * 24 - 60} 0)`} fill="none" stroke={ORO} strokeWidth={2} opacity={0.6} />)}
        <g transform={`translate(520 ${interpolate(traza(10, 40), [0, 1], [1200, 940]) + Math.sin(frame / 12) * 8}) rotate(${Math.sin(frame / 15) * 3})`} fill="#04060f" stroke={ORO} strokeWidth={3}>
          <path d="M-100 0H100L70 44H-70Z" /><path d="M0 0V-150" /><path d="M6 -140 Q90 -90 6 -30Z M-6 -120 Q-74 -80 -6 -30Z" />
        </g>
        <rect x={30} y={30} width={1860} height={1020} fill="none" stroke={ORO} strokeWidth={5} /><rect x={48} y={48} width={1824} height={984} fill="none" stroke={ORO} strokeWidth={1.5} />
        <rect x={39} y={39} width={1842} height={1002} fill="none" stroke={ORO} strokeWidth={9} strokeDasharray="30 30" opacity={0.5} />
      </svg>
      <div style={{position: "absolute", left: PX - 220, top: PY - 220, width: 440, height: 440, borderRadius: "50%", border: `8px solid ${ORO}`, backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: fotoFiltro, boxSizing: "border-box"}} />
      <div style={{position: "absolute", left: PX - 250, top: PY + 250, width: 500, textAlign: "center", fontFamily: playfair, fontSize: 46, letterSpacing: 14, color: "#ffe9a8", textTransform: "uppercase", opacity: Math.min(traza(104, 116) * 4, 1) * se.op, transform: `scale(${se.scale})`, transformOrigin: "50% 50%", textShadow: "0 0 18px #000"}}>{P.estrella}</div>
      {/* franjas de impresión */}
      <AbsoluteFill>{franjas}</AbsoluteFill>
      <div style={{position: "absolute", left: 96, top: 90, width: 820, boxSizing: "border-box", padding: "28px 36px", background: "#060a1ccc", border: `2px solid ${ORO}`, opacity: st.op, transform: `scale(${st.scale})`, transformOrigin: "50% 50%", fontFamily: playfair}}>
        <div style={{fontSize: P.titulo.length > 24 ? 62 : 80, lineHeight: 1.15, backgroundImage: "linear-gradient(#fff0bd,#c9952f)", WebkitBackgroundClip: "text", color: "transparent", overflowWrap: "break-word"}}>{P.titulo}</div>
        <div style={{marginTop: 14, fontSize: 32, lineHeight: 1.35, color: "#e8dcb4", overflowWrap: "break-word"}}>{P.bajada}</div>
      </div>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 50%, #000c 100%)"}} />
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "soft-light", opacity: 0.5}}><filter id="papel"><feTurbulence type="fractalNoise" baseFrequency="0.006" numOctaves={4} seed={9} /><feColorMatrix values="0 0 0 0 .7 0 0 0 0 .55 0 0 0 0 .3 1.6 0 0 0 -.4" /></filter><rect width={1920} height={1080} filter="url(#papel)" /></svg>
    </AbsoluteFill>
  );
};

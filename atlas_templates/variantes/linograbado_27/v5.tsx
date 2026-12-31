import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadAnton} from "@remotion/google-fonts/Anton";
import {loadFont as loadCaveat} from "@remotion/google-fonts/Caveat";

const anton = loadAnton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const caveat = loadCaveat("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type Lino27Props = {titulo: string; bajada: string; firma: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const ROJO = "#c8361f", PAPEL = "#efe5ce", W = 1400, H = 820;

export const Lino27: React.FC<Lino27Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;

  // IMPRENTA: franjas horizontales que se imprimen de arriba hacia abajo, alternando izquierda y derecha
  const N = 10;
  const alto = H / N;
  const franja = (i: number) =>
    interpolate(frame, [i * 7 * k, (i * 7 + 16) * k], [0, 1], {...clamp, easing: Easing.out(Easing.quad)});

  // sello que cae desde muy grande y golpea el papel
  const sello = (ini: number, grande: number, dur: number) => {
    const t = interpolate(frame, [ini * k, (ini + dur) * k], [0, 1], {...clamp, easing: Easing.in(Easing.cubic)});
    const s = spring({frame: frame - (ini + dur) * k, fps, config: {damping: 9, stiffness: 240}});
    const op = interpolate(frame, [ini * k, (ini + dur * 0.4) * k], [0, 1], clamp);
    return {esc: 1 + (1 - t) * (grande - 1) + 0.07 * (1 - s), op};
  };
  const stTitulo = sello(36, 8, 14);
  const stFirma = sello(60, 6, 12);
  const stBajada = sello(80, 5, 12);

  // golpe del sello: la hoja vibra y se asienta
  const golpe = Math.sin(frame * 2.6) * interpolate(frame, [50 * k, 62 * k], [7, 0], clamp);
  const golpe2 = Math.sin(frame * 2.9) * interpolate(frame, [72 * k, 82 * k], [4, 0], clamp);
  const vibra = frame < 50 * k ? 0 : golpe + (frame >= 72 * k ? golpe2 : 0);

  // foto: de gris claro desvaído a nítida
  const f = interpolate(frame, [40 * k, 110 * k], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const fotoFiltro = f >= 1 ? "none" : `grayscale(1) brightness(${1 + 0.9 * (1 - f)}) contrast(${0.25 + 0.75 * f}) blur(${(1 - f) * 8}px)`;

  const pag = interpolate(frame, [92 * k, 104 * k], [0, 1], clamp);

  // gubiada: lente afilada en las puntas
  const gubia = (x: number, y: number, l: number, g: number, ang: number, c: string, key: string) => <path key={key} d={`M0 0 Q${l / 2} ${-g} ${l} 0 Q${l / 2} ${g} 0 0Z`} fill={c} transform={`translate(${x} ${y}) rotate(${ang})`} />;

  const lineas = P.titulo.toUpperCase().split(" ").reduce((l: string[], w) => { const u = l[l.length - 1]; if (u !== undefined && (u + " " + w).length <= 16) l[l.length - 1] = u + " " + w; else l.push(w); return l; }, []);
  const maxLen = Math.max(1, ...lineas.map((l) => l.length));
  const fsTitulo = Math.min(P.titulo.length > 20 ? 58 : 84, Math.floor((620 / maxLen - 4) / 0.5));
  const fsFirma = Math.min(30, Math.floor((560 / Math.max(1, P.firma.length) - 3) / 0.5));

  const estampa = (
    <svg width={W} height={H} style={{display: "block"}}>
      <defs><filter id="tinta" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves={3} result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale={9} /></filter>
        <filter id="tinte"><feColorMatrix type="saturate" values="0" /><feComponentTransfer><feFuncR type="discrete" tableValues="0.08 0.08 0.35 0.75 0.94" /><feFuncG type="discrete" tableValues="0.07 0.07 0.31 0.68 0.9" /><feFuncB type="discrete" tableValues="0.06 0.06 0.27 0.56 0.81" /></feComponentTransfer></filter>
        <clipPath id="franjas">
          {Array.from({length: N}).map((_, i) => {
            const p = franja(i);
            const w = p * W;
            return <rect key={"f" + i} x={i % 2 === 0 ? 0 : W - w} y={i * alto} width={w} height={alto + 1} />;
          })}
        </clipPath>
      </defs>
      <rect width={W} height={H} fill={PAPEL} />
      <g clipPath="url(#franjas)">
        <g filter="url(#tinta)">
          <rect x={40} y={40} width={W - 80} height={H - 80} fill="#141210" />
          <circle cx={1010} cy={330} r={300} fill={ROJO} />
          {Array.from({length: 44}).map((_, i) => gubia(1010, 330, 330 + random("l" + i) * 200, 9, (i / 44) * 360, PAPEL, "s" + i))}
          {Array.from({length: 130}).map((_, i) => gubia(60 + (i % 10) * 76 + random("a" + i) * 30, 500 + Math.floor(i / 10) * 22 + Math.sin(i) * 8, 56, 6, Math.sin(i * 0.7) * 12, PAPEL, "o" + i))}
          <rect x={720} y={90} width={580} height={650} fill={PAPEL} />
        </g>
        <g style={{filter: fotoFiltro}}>
          <image href={staticFile(P.foto)} x={742} y={112} width={536} height={606} preserveAspectRatio="xMidYMin slice" filter="url(#tinte)" />
        </g>
      </g>
      <g opacity={stTitulo.op} transform={`translate(380 230) scale(${stTitulo.esc}) translate(-380 -230)`}>
        <text x={90} y={170} fontFamily={anton} fontSize={fsTitulo} letterSpacing={4} fill={PAPEL}>{lineas.map((l, i) => <tspan key={i} x={90} dy={i ? "1.15em" : 0}>{l}</tspan>)}</text>
      </g>
      <g opacity={stFirma.op} transform={`translate(380 458) scale(${stFirma.esc}) translate(-380 -458)`}>
        <rect x={90} y={430} width={580} height={56} fill={ROJO} />
        <text x={380} y={468} textAnchor="middle" fontFamily={anton} fontSize={fsFirma} letterSpacing={3} fill={PAPEL}>{P.firma.toUpperCase()}</text>
      </g>
    </svg>
  );

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #4a3526, #1c130d)", overflow: "hidden"}}>
      <div style={{position: "absolute", left: 260, top: 180, width: W, height: H, transform: `translateY(${vibra}px)`}}>
        {/* sombra de la plancha de linóleo bajo la hoja */}
        <div style={{position: "absolute", inset: 0, background: "#8a6f5c", transform: "scaleX(-1)", boxShadow: "0 30px 60px #000c"}} />
        <div style={{position: "absolute", inset: 0}}>{estampa}</div>
      </div>
      <div style={{position: "absolute", left: 90, top: 40, maxWidth: 1700, boxSizing: "border-box", opacity: stBajada.op, transform: `rotate(-2deg) scale(${stBajada.esc})`, background: PAPEL, padding: "10px 40px", fontFamily: caveat, fontSize: 52, color: "#2a2118"}}>{P.bajada}</div>
      <div style={{position: "absolute", right: 90, top: 965, opacity: pag, fontFamily: caveat, fontSize: 40, color: PAPEL}}>3/20</div>
    </AbsoluteFill>
  );
};

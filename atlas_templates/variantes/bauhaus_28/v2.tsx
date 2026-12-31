import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/Jost";

const jost = loadFont("normal", {weights: ["400", "700"], subsets: ["latin"]}).fontFamily;
export type Bauhaus28Props = {titulo: string; numero: string; datos: string; foto: string};
const CREMA = "#efe5cf", ROJO = "#d4342a", AZUL = "#1d4f9e", AMA = "#f1b80a", NEGRO = "#161514";

export const Bauhaus28: React.FC<Bauhaus28Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const DUR = 8;
  // entrada seca: acelera y frena de golpe al llegar
  const seq = (a: number, desde: number, hasta: number, dur = DUR) => interpolate(frame, [a * k, (a + dur) * k], [desde, hasta], {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.in(Easing.quad)});

  const palabras = P.titulo.split(" ");
  const T0 = 92;
  const paso = 3.5;
  const inicios = [5, 17, 29, 41, 52, 62, 72, 82, ...palabras.map((_, i) => T0 + i * paso), 124, 134];
  let amp = 0;
  let signo = 1;
  inicios.forEach((a) => {
    const t = frame - (a + DUR) * k;
    if (t >= 0 && t < 5) {
      amp = 7 - t * 1.4;
      signo = Math.floor(t) % 2 === 0 ? 1 : -1;
    }
  });
  const gx = amp * signo;
  const gy = -amp * 0.6 * signo;

  const tamTitulo = P.titulo.length > 34 ? 64 : P.titulo.length > 22 ? 86 : 112;
  const tamNumero = P.numero.length > 10 ? 96 : P.numero.length > 6 ? 150 : 250;

  return (
    <AbsoluteFill style={{background: CREMA, overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `translate(${gx}px, ${gy}px) scale(${interpolate(frame, [0, D], [1, 1.03])})`}}>
        <svg width={1920} height={1080}>
          {/* fondo: ya está desde el primer cuadro */}
          {Array.from({length: 13}).map((_, i) => <path key={i} d={`M${120 + i * 140} 0V1080`} stroke={NEGRO} strokeWidth={1} opacity={0.18} />)}
          <path d="M0 1080 L1920 0" stroke={NEGRO} strokeWidth={2} opacity={0.5} />
          {/* banda: desde el borde derecho */}
          <g transform={`translate(${seq(82, 2900, 720)} 0)`}><path d="M-100 1080 L1920 -60 L1920 40 L80 1080Z" fill={NEGRO} /><path d="M80 1080 L1920 40 L1920 110 L200 1080Z" fill={ROJO} /></g>
          {/* círculo rojo: desde la izquierda */}
          <circle cx={seq(5, -400, 1390)} cy={440} r={340} fill={ROJO} />
          {/* cuadrado azul: desde la derecha */}
          <g transform={`translate(${seq(29, 2300, 1620)} 850) rotate(${seq(29, 0, 180)})`}><rect x={-140} y={-140} width={280} height={280} rx={seq(37, 0, 140, 6)} fill={AZUL} /></g>
          {/* triángulo: desde abajo */}
          <g transform={`translate(880 ${seq(41, 1400, 900)}) rotate(${seq(41, 0, 90)})`}><path d="M0 -130 L120 90 L-120 90Z" fill={AMA} /></g>
          {/* barra negra: desde la izquierda */}
          <rect x={seq(52, -800, 120)} y={560} width={320} height={34} fill={NEGRO} />
          {/* puntos: caen desde abajo, uno tras otro */}
          {Array.from({length: 10}).map((_, i) => <circle key={i} cx={140 + i * 60} cy={seq(62 + i * 0.9, 1200, 1010, 4)} r={14} fill={NEGRO} stroke={NEGRO} strokeWidth={3} />)}
          {/* reloj: desde la esquina superior derecha */}
          <g transform={`translate(${seq(72, 2100, 1760)} ${seq(72, -200, 140)}) rotate(${frame * 4})`}><circle r={70} fill="none" stroke={NEGRO} strokeWidth={6} /><path d="M0 0V-62" stroke={ROJO} strokeWidth={9} /></g>
        </svg>
        {/* retrato recortado en círculo sobre el disco rojo: desde arriba */}
        <div style={{position: "absolute", left: 1140, top: seq(17, -600, 190), width: 500, height: 500, borderRadius: "50%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "grayscale(1) contrast(1.2)"}} />
        <div style={{position: "absolute", left: 120, top: 120, width: 800, fontFamily: jost, fontWeight: 700, fontSize: tamTitulo, lineHeight: 1.02, color: NEGRO, textTransform: "lowercase"}}>
          {palabras.map((w, i) => (
            <React.Fragment key={i}>
              <span style={{display: "inline-block", transform: `translateY(${seq(T0 + i * paso, -420, 0)}px)`}}>{w}</span>
              {i < palabras.length - 1 ? " " : null}
            </React.Fragment>
          ))}
        </div>
        <div style={{position: "absolute", left: 120, top: 620, maxWidth: 1000, fontFamily: jost, fontWeight: 700, fontSize: tamNumero, color: ROJO, textTransform: "lowercase", transform: `translateY(${seq(124, 600, 0)}px)`, lineHeight: 1}}>{P.numero}</div>
        <div style={{position: "absolute", left: 122, top: 325, width: 620, fontFamily: jost, fontSize: 32, letterSpacing: 10, textTransform: "lowercase", color: NEGRO, transform: `translateX(${seq(134, -900, 0)}px)`}}>{P.datos}</div>
      </AbsoluteFill>
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "multiply", opacity: 0.18}}><filter id="f"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves={2} seed={2} /><feColorMatrix type="saturate" values="0" /></filter><rect width={1920} height={1080} filter="url(#f)" /></svg>
    </AbsoluteFill>
  );
};

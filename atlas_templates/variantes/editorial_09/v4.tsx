import React, {useMemo} from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont as loadFraunces} from "@remotion/google-fonts/Fraunces";
import {loadFont as loadWork} from "@remotion/google-fonts/WorkSans";
import {loadFont as loadCaveat} from "@remotion/google-fonts/Caveat";

const fraunces = loadFraunces("normal", {weights: ["800"], subsets: ["latin"]}).fontFamily;
const frauncesIt = loadFraunces("italic", {weights: ["700"], subsets: ["latin"]}).fontFamily;
const work = loadWork("normal", {weights: ["500", "700"], subsets: ["latin"]}).fontFamily;
const caveat = loadCaveat("normal", {weights: ["600"], subsets: ["latin"]}).fontFamily;

export type Editorial09Props = {
  volanta: string;     // rótulo rojo en mayúsculas
  titular: string;     // titular; la última palabra va en itálica roja
  esperas: string;     // nota manuscrita de la recta discontinua ("lo que esperabas")
  real: string;        // nota manuscrita de la curva real
  franja: string;      // rótulo de la franja rayada
  remate: string;      // "acá empieza"
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const ROJO = "#B4301E", AZUL = "#1f4e9e", TINTA = "#1a1a2e";
const X0 = 170, X1 = 1700, Y0 = 960, Y1 = 520, KX = 1150;           // ejes y codo de la curva

const curva = (u: number) => {                                        // u de 0 a 1: casi plana y después sube fuerte
  const x = X0 + (X1 - X0) * u;
  const k = (KX - X0) / (X1 - X0);
  const plana = u < k ? 0.08 * (u / k) ** 1.4 : 0.08;
  const sube = u > k ? ((u - k) / (1 - k)) ** 1.9 : 0;
  return [x, Y0 - (Y0 - Y1) * (plana + sube * 0.92)] as [number, number];
};

export const Editorial09: React.FC<Editorial09Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const N = 220;
  const pts = useMemo(() => Array.from({length: N + 1}, (_, i) => curva(i / N)), []);
  const prog = interpolate(frame, [20, 70, 100], [0, 0.52, 1], {...clamp, easing: Easing.inOut(Easing.quad)});
  const hasta = Math.max(1, Math.floor(prog * N));
  const d = "M" + pts.slice(0, hasta + 1).map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join("L");
  const tip = pts[hasta];
  const remate = interpolate(frame, [96, 115], [0, 1], clamp);
  const palabras = P.titular.split(" ");
  const ultima = palabras.pop() || "";
  const ejes = interpolate(frame, [4, 26], [0, 1], clamp);
  const franja = interpolate(frame, [60, 80], [0, 1], clamp);
  const espera = interpolate(frame, [28, 56], [0, 1], clamp);

  // giro sobre el propio eje (rotateX), de abajo hacia arriba según el retardo
  const giro = (delay: number) => {
    const s = spring({frame: frame - delay, fps, config: {damping: 18, stiffness: 120}});
    const v = Math.min(1, Math.max(0, s));
    return v >= 0.999 ? "none" : `perspective(900px) rotateX(${(1 - v) * 90}deg)`;
  };

  const Palabra = ({w, i, rojo}: {w: string; i: number; rojo?: boolean}) => {
    return (
      <span style={{display: "inline-block", verticalAlign: "bottom", marginRight: 22}}>
        <span style={{display: "inline-block", transform: giro(40 + i * 4), transformOrigin: "50% 100%", backfaceVisibility: "hidden",
                      fontFamily: rojo ? frauncesIt : fraunces, fontStyle: rojo ? "italic" : "normal", color: rojo ? ROJO : TINTA}}>{w}</span>
      </span>
    );
  };

  const escena = () => (
    <AbsoluteFill style={{background: "#F2ECDD"}}>
      <svg width={1920} height={1080} style={{position: "absolute", top: 0, left: 0}}>
        <defs>
          <filter id="fibra" x="0" y="0" width="100%" height="100%">
            <feTurbulence type="fractalNoise" baseFrequency="0.02 0.6" numOctaves="3" seed="9" />
            <feColorMatrix type="matrix" values="0 0 0 0 0.45  0 0 0 0 0.38  0 0 0 0 0.25  0 0 0 0.5 -0.1" />
          </filter>
          <filter id="grano"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="2" /><feColorMatrix type="saturate" values="0" /></filter>
          <pattern id="rayas" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="5" height="14" fill="rgba(180,48,30,.22)" /></pattern>
          <marker id="flecha" markerWidth="12" markerHeight="12" refX="9" refY="6" orient="auto"><path d="M1,1 L10,6 L1,11" fill="none" stroke={TINTA} strokeWidth="1.6" /></marker>
          <marker id="flechaR" markerWidth="12" markerHeight="12" refX="9" refY="6" orient="auto"><path d="M1,1 L10,6 L1,11" fill="none" stroke={ROJO} strokeWidth="1.6" /></marker>
          <radialGradient id="vin" cx="0.5" cy="0.5" r="0.75"><stop offset="0.6" stopColor="rgba(0,0,0,0)" /><stop offset="1" stopColor="rgba(90,60,20,.22)" /></radialGradient>
        </defs>
        <rect width={1920} height={1080} filter="url(#fibra)" style={{mixBlendMode: "multiply"}} opacity={0.35} />
        {/* filetes dobles */}
        <line x1={96} y1={92} x2={1824} y2={92} stroke={TINTA} strokeWidth={4} />
        <line x1={96} y1={102} x2={1824} y2={102} stroke={TINTA} strokeWidth={1.4} />
        {/* grilla punteada */}
        {Array.from({length: 6}, (_, i) => <line key={i} x1={X0} x2={X1} y1={Y0 - (i + 1) * 108} y2={Y0 - (i + 1) * 108} stroke="#8a8272" strokeWidth={1} strokeDasharray="3 9" opacity={0.55 * ejes} />)}
        {/* franja vertical rayada */}
        <rect x={KX - 70} y={Y1 - 60} width={140} height={Y0 - Y1 + 60} fill="url(#rayas)" opacity={franja} />
        <line x1={KX - 70} x2={KX - 70} y1={Y1 - 60} y2={Y0} stroke={ROJO} strokeWidth={1.4} opacity={0.5 * franja} />
        <line x1={KX + 70} x2={KX + 70} y1={Y1 - 60} y2={Y0} stroke={ROJO} strokeWidth={1.4} opacity={0.5 * franja} />
        {/* ejes con flechas */}
        <line x1={X0} y1={Y0} x2={X0 + (X1 - X0 + 40) * ejes} y2={Y0} stroke={TINTA} strokeWidth={3} markerEnd={ejes > 0.95 ? "url(#flecha)" : undefined} />
        <line x1={X0} y1={Y0} x2={X0} y2={Y0 - (Y0 - Y1 + 70) * ejes} stroke={TINTA} strokeWidth={3} markerEnd={ejes > 0.95 ? "url(#flecha)" : undefined} />
        {/* lo que esperás: recta discontinua gris */}
        <line x1={X0} y1={Y0} x2={X0 + (X1 - X0) * espera} y2={Y0 - (Y0 - Y1) * 0.8 * espera} stroke="#8d877a" strokeWidth={3} strokeDasharray="14 12" />
        {/* la curva real */}
        <path d={d} fill="none" stroke={ROJO} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />
        <circle cx={tip[0]} cy={tip[1]} r={13} fill={ROJO} />
        <circle cx={tip[0]} cy={tip[1]} r={13 + 12 * remate} fill="none" stroke={ROJO} strokeWidth={2.5} opacity={1 - remate * 0.6} />
        {/* línea guía del remate */}
        <line x1={KX} x2={KX} y1={Y0 - 60} y2={Y0 - 60 - (Y0 - 60 - (Y1 - 120)) * remate} stroke={ROJO} strokeWidth={2.4} strokeDasharray="6 8" />
        <rect width={1920} height={1080} filter="url(#grano)" opacity={0.07} style={{mixBlendMode: "multiply"}} />
        <rect width={1920} height={1080} fill="url(#vin)" />
      </svg>

      {/* volanta */}
      <div style={{position: "absolute", left: 96, top: 44, maxWidth: 1728, fontFamily: work, fontWeight: 700, fontSize: 24, letterSpacing: 7, color: ROJO,
                   transform: giro(56), transformOrigin: "50% 100%"}}>{P.volanta}</div>
      {/* titular */}
      <div style={{position: "absolute", left: 96, right: 96, top: 128, fontSize: 98, lineHeight: 1.04}}>
        {palabras.map((w, i) => <Palabra key={i} w={w} i={i} />)}
        <Palabra w={ultima} i={palabras.length} rojo />
      </div>
      {/* notas manuscritas */}
      <div style={{position: "absolute", left: X0 + 90, top: Y0 - 330, maxWidth: 900, fontFamily: caveat, fontWeight: 600, fontSize: 44, color: AZUL, opacity: espera,
                   transform: giro(32) === "none" ? "rotate(-6deg)" : `${giro(32)} rotate(-6deg)`, transformOrigin: "50% 100%"}}>{P.esperas}</div>
      <div style={{position: "absolute", left: X0 + 190, top: Y0 - 130, maxWidth: 900, fontFamily: caveat, fontWeight: 600, fontSize: 44, color: ROJO, opacity: interpolate(frame, [34, 52], [0, 1], clamp),
                   transform: giro(26), transformOrigin: "50% 100%"}}>{P.real}</div>
      <div style={{position: "absolute", left: KX - 150, top: Y0 + 22, width: 300, textAlign: "center", fontFamily: work, fontWeight: 700, fontSize: 20, letterSpacing: 3, color: ROJO, opacity: franja,
                   transform: giro(58), transformOrigin: "50% 100%"}}>{P.franja}</div>
      {/* remate */}
      <div style={{position: "absolute", left: KX - 640, width: 560, textAlign: "right", top: Y0 - 330 - 60 * remate, fontFamily: frauncesIt, fontStyle: "italic", fontWeight: 700, fontSize: 66, color: ROJO, opacity: remate,
                   transform: giro(96), transformOrigin: "100% 100%"}}>{P.remate} →</div>
    </AbsoluteFill>
  );

  // pliegue 3D: dos mitades que se despliegan como hojas de una puerta
  const ease = Easing.out(Easing.cubic);
  const angL = interpolate(frame, [0, 30], [-100, 0], {...clamp, easing: ease});
  const angR = interpolate(frame, [8, 38], [100, 0], {...clamp, easing: ease});
  const tiltL = interpolate(frame, [0, 30], [22, 0], {...clamp, easing: ease});
  const tiltR = interpolate(frame, [8, 38], [-22, 0], {...clamp, easing: ease});
  const tf = (ry: number, rx: number) => (Math.abs(ry) < 0.01 && Math.abs(rx) < 0.01 ? "none" : `rotateY(${ry}deg) rotateX(${rx}deg)`);

  return (
    <AbsoluteFill style={{background: "#F2ECDD", perspective: 1800, perspectiveOrigin: "50% 50%"}}>
      <AbsoluteFill style={{clipPath: "inset(0 49.95% 0 0)", transform: tf(angL, tiltL), transformOrigin: "0% 50%", backfaceVisibility: "hidden"}}>
        {escena()}
      </AbsoluteFill>
      <AbsoluteFill style={{clipPath: "inset(0 0 0 49.95%)", transform: tf(angR, tiltR), transformOrigin: "100% 50%", backfaceVisibility: "hidden"}}>
        {escena()}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

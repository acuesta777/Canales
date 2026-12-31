import React, {useMemo} from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont as loadInter} from "@remotion/google-fonts/Inter";
import {loadFont as loadWork} from "@remotion/google-fonts/WorkSans";

const inter = loadInter("normal", {weights: ["800", "900"], subsets: ["latin"]}).fontFamily;
const work = loadWork("normal", {weights: ["600"], subsets: ["latin"]}).fontFamily;

export type Mapa07Props = {
  origen: string;      // estación de salida
  destino: string;     // estación final (combinación)
  titulo: string;      // título de la leyenda
  rio: string;         // nombre del río, en textPath
  paradas: string[];   // hasta 3 estaciones intermedias con nombre
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const PAPEL = "#F4F1EA", ROJO = "#D6362B", AZUL = "#1F5FBF", VERDE = "#2E9A57", AMARILLO = "#F2B705", TINTA = "#14141c";

type P = [number, number];
// línea principal: solo tramos horizontales, verticales y a 45°
const PRINCIPAL: P[] = [[240, 830], [620, 830], [880, 570], [1230, 570], [1230, 340], [1650, 340]];
const AZUL_L: P[] = [[130, 430], [980, 430], [1260, 710], [1700, 710]];
const VERDE_L: P[] = [[760, 150], [760, 620], [1000, 880], [1500, 880]];
const AMARILLA: P[] = [[380, 1000], [700, 680], [700, 570], [1480, 570], [1750, 300]];

const largos = (l: P[]) => l.slice(1).map((p, i) => Math.hypot(p[0] - l[i][0], p[1] - l[i][1]));
const posEn = (l: P[], frac: number): {p: P; hasta: P[]} => {
  const ls = largos(l), total = ls.reduce((a, b) => a + b, 0);
  let d = Math.min(1, Math.max(0, frac)) * total;
  const hasta: P[] = [l[0]];
  for (let i = 0; i < ls.length; i++) {
    if (d <= ls[i]) { const t = d / ls[i]; const p: P = [l[i][0] + (l[i + 1][0] - l[i][0]) * t, l[i][1] + (l[i + 1][1] - l[i][1]) * t]; hasta.push(p); return {p, hasta}; }
    d -= ls[i]; hasta.push(l[i + 1]);
  }
  return {p: l[l.length - 1], hasta};
};
const fracDe = (l: P[], idx: number) => { const ls = largos(l), t = ls.reduce((a, b) => a + b, 0); return ls.slice(0, idx).reduce((a, b) => a + b, 0) / t; };
const trazo = (l: P[]) => "M" + l.map((p) => p.join(" ")).join("L");

export const Mapa07: React.FC<Mapa07Props> = (P_) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const prog = interpolate(frame, [26, 104], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const {p: tren, hasta} = posEn(PRINCIPAL, prog);
  const dibuja = (k: number) => interpolate(frame, [4 + k * 7, 30 + k * 7], [1, 0], clamp);
  const remate = interpolate(frame, [104, 122], [0, 1], clamp);
  const pulso = (frame - 104) / 30;
  const fin = spring({frame: frame - 104, fps, config: {damping: 11, stiffness: 120}});
  // estaciones de la línea principal: [índice del vértice, nombre]
  const est = useMemo(() => {
    const nombres = [P_.origen, P_.paradas[0] || "", P_.paradas[1] || "", P_.paradas[2] || "", "", P_.destino];
    return PRINCIPAL.map((pt, i) => ({pt, nombre: nombres[i] || "", f: fracDe(PRINCIPAL, i)}));
  }, [P_.origen, P_.destino, P_.paradas.join("|")]);
  const aparece = (f: number) => spring({frame: frame - (26 + f * 78) - 2, fps, config: {damping: 9, stiffness: 160}});
  const estaciones = (l: P[], color: string, saltar = -1) => l.map((pt, i) => i !== saltar && (
    <circle key={`${color}${i}`} cx={pt[0]} cy={pt[1]} r={14} fill="#fff" stroke={color} strokeWidth={6} opacity={interpolate(frame, [20 + i * 4, 32 + i * 4], [0, 1], clamp)} />
  ));
  const ruta = hasta.length > 1 ? "M" + hasta.map((p) => p.map((v) => v.toFixed(1)).join(" ")).join("L") : "";

  // pliegue 3D: dos mitades que se despliegan como puertas
  const ease = Easing.out(Easing.cubic);
  const angIzq = interpolate(frame, [0, 26], [100, 0], {...clamp, easing: ease});
  const angDer = interpolate(frame, [6, 32], [100, 0], {...clamp, easing: ease});
  const inclina = interpolate(frame, [0, 34], [28, 0], {...clamp, easing: ease});
  const sombraIzq = interpolate(frame, [0, 26], [0.55, 0], clamp);
  const sombraDer = interpolate(frame, [6, 32], [0.55, 0], clamp);

  // contenidos: giran sobre su propio eje, de abajo hacia arriba
  const giro = (y: number) => {
    const d = 30 + (1 - y / 1080) * 22;
    return interpolate(frame, [d, d + 18], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.4))});
  };

  const svg = (
    <svg width={1920} height={1080} style={{position: "absolute", top: 0, left: 0}}>
      <defs>
        <pattern id="rejilla" width="48" height="48" patternUnits="userSpaceOnUse"><path d="M48 0H0V48" fill="none" stroke="#e3ddcf" strokeWidth="1" /></pattern>
        <pattern id="parque" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="12" fill="#bfd8b4" /></pattern>
        <filter id="papel"><feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="6" /><feColorMatrix type="saturate" values="0" /></filter>
        <radialGradient id="vin" cx="0.5" cy="0.5" r="0.75"><stop offset="0.6" stopColor="rgba(0,0,0,0)" /><stop offset="1" stopColor="rgba(120,100,60,.2)" /></radialGradient>
        <path id="cauce" d="M-40,320 C300,250 520,420 900,380 C1300,340 1500,520 1960,470" />
      </defs>
      <rect width={1920} height={1080} fill={PAPEL} />
      <rect width={1920} height={1080} fill="url(#rejilla)" />
      {/* zonas tarifarias */}
      {[820, 610, 400].map((r, i) => <circle key={r} cx={1000} cy={560} r={r} fill={i % 2 ? "#ece6d8" : "#efe9dc"} opacity={0.9} />)}
      {/* parques rayados */}
      <rect x={250} y={640} width={300} height={170} fill="url(#parque)" stroke="#a9c79b" strokeWidth={2} />
      <rect x={1380} y={760} width={330} height={190} fill="url(#parque)" stroke="#a9c79b" strokeWidth={2} />
      {/* río */}
      <use href="#cauce" fill="none" stroke="#b9dcee" strokeWidth={74} strokeLinecap="round" />
      <text fontFamily={work} fontWeight={600} fontSize={26} letterSpacing={10} fill="#5b97b8"><textPath href="#cauce" startOffset="22%">{P_.rio}</textPath></text>

      {/* líneas: contorno del color del papel para que se crucen limpias */}
      {([[AZUL_L, AZUL, 1], [VERDE_L, VERDE, 2], [AMARILLA, AMARILLO, 3]] as [P[], string, number][]).map(([l, c, k]) => (
        <g key={c}>
          <path d={trazo(l)} fill="none" stroke={PAPEL} strokeWidth={34} strokeLinejoin="round" strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={dibuja(k)} />
          <path d={trazo(l)} fill="none" stroke={c} strokeWidth={22} strokeLinejoin="round" strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={dibuja(k)} />
        </g>
      ))}
      <path d={trazo(PRINCIPAL)} fill="none" stroke={PAPEL} strokeWidth={34} strokeLinejoin="round" strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={dibuja(0)} />
      <path d={trazo(PRINCIPAL)} fill="none" stroke="#e8b8b3" strokeWidth={22} strokeLinejoin="round" strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={dibuja(0)} />
      {ruta && <path d={ruta} fill="none" stroke={ROJO} strokeWidth={22} strokeLinejoin="round" strokeLinecap="round" />}
      {estaciones(AZUL_L, AZUL)}{estaciones(VERDE_L, VERDE)}{estaciones(AMARILLA, AMARILLO)}

      {/* estaciones de la línea principal: pop al pasar el tren */}
      {est.map((e, i) => {
        const s = Math.max(0, aparece(e.f)), final = i === est.length - 1;
        return (
          <g key={i} transform={`translate(${e.pt[0]} ${e.pt[1]}) scale(${final ? 1 : s})`} opacity={final ? Math.min(1, s) : 1}>
            <circle r={final ? 30 : 16} fill="#fff" stroke={final ? TINTA : ROJO} strokeWidth={final ? 9 : 6} />
            {final && <circle r={11} fill={ROJO} />}
          </g>
        );
      })}
      {/* anillos que pulsan en la combinación final */}
      {[0, 0.33, 0.66].map((o, i) => {
        const q = ((pulso - o) % 1 + 1) % 1;
        return remate > 0 && <circle key={i} cx={est[est.length - 1].pt[0]} cy={est[est.length - 1].pt[1]} r={30 + q * 110} fill="none" stroke={ROJO} strokeWidth={5 * (1 - q)} opacity={remate * (1 - q)} />;
      })}
      {/* tren: cápsula con ventanitas */}
      {prog > 0 && prog < 0.999 && (
        <g transform={`translate(${tren[0]} ${tren[1]})`}>
          <rect x={-46} y={-17} width={92} height={34} rx={17} fill={TINTA} />
          {[-26, -9, 8, 25].map((x) => <rect key={x} x={x - 6} y={-8} width={12} height={12} rx={3} fill="#cfe3ff" />)}
        </g>
      )}
      <rect width={1920} height={1080} filter="url(#papel)" opacity={0.07} style={{mixBlendMode: "multiply"}} />
      <rect width={1920} height={1080} fill="url(#vin)" />
    </svg>
  );

  return (
    <AbsoluteFill style={{background: "#cfc8b6", perspective: 2200, perspectiveOrigin: "50% 50%"}}>
      <AbsoluteFill style={{transformStyle: "preserve-3d", transformOrigin: "50% 100%", transform: `rotateX(${inclina}deg)`}}>
        {/* mitad izquierda: bisagra en el centro */}
        <div style={{position: "absolute", left: 0, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "100% 50%", transform: `rotateY(${angIzq}deg)`}}>
          <div style={{position: "absolute", left: 0, top: 0, width: 1920, height: 1080}}>{svg}</div>
          <div style={{position: "absolute", inset: 0, background: "#1b1a14", opacity: sombraIzq}} />
        </div>
        {/* mitad derecha: bisagra en el centro */}
        <div style={{position: "absolute", left: 960, top: 0, width: 960, height: 1080, overflow: "hidden", transformOrigin: "0% 50%", transform: `rotateY(${-angDer}deg)`}}>
          <div style={{position: "absolute", left: -960, top: 0, width: 1920, height: 1080}}>{svg}</div>
          <div style={{position: "absolute", inset: 0, background: "#1b1a14", opacity: sombraDer}} />
        </div>
      </AbsoluteFill>

      {/* nombres de estación */}
      {est.map((e, i) => {
        const final = i === est.length - 1;
        if (!e.nombre) return null;
        const s = Math.min(1, Math.max(0, final ? fin : aparece(e.f)));
        const g = giro(e.pt[1]);
        const arriba = i % 2 === 0 ? 50 : -78;
        const izq = Math.min(1824 - 440, Math.max(96, e.pt[0] - 220));
        const tam = final ? (e.nombre.length > 18 ? 44 : 56) : (e.nombre.length > 18 ? 26 : 32);
        return (
          <div key={i} style={{position: "absolute", left: izq, width: 440, top: e.pt[1] + (final ? -118 : arriba), textAlign: "center", fontFamily: inter, fontWeight: 900,
                               fontSize: tam, lineHeight: 1.1, color: TINTA, opacity: Math.min(s, g), transformOrigin: "50% 50%",
                               transform: `perspective(700px) rotateX(${(1 - g) * -90}deg) translateY(${(1 - s) * 16}px) scale(${final ? 0.8 + 0.2 * s : 1})`,
                               textShadow: `0 0 8px ${PAPEL}, 0 0 8px ${PAPEL}, 0 0 14px ${PAPEL}`}}>{e.nombre}</div>
        );
      })}
      {/* leyenda tipo plano */}
      <div style={{position: "absolute", left: 96, top: 70, maxWidth: 1000, boxSizing: "border-box", border: `4px solid ${TINTA}`, background: PAPEL, padding: "16px 26px 18px", fontFamily: inter, color: TINTA, boxShadow: "6px 6px 0 rgba(20,20,28,.15)",
                   opacity: giro(70), transformOrigin: "50% 100%", transform: `perspective(900px) rotateX(${(1 - giro(70)) * -90}deg)`}}>
        <div style={{fontFamily: work, fontWeight: 600, fontSize: 18, letterSpacing: 7}}>RECORRIDO</div>
        <div style={{fontWeight: 900, fontSize: 44, marginTop: 4, lineHeight: 1.1}}>{P_.titulo}</div>
        <div style={{display: "flex", gap: 10, marginTop: 10}}>
          {[ROJO, AZUL, VERDE, AMARILLO].map((c) => <span key={c} style={{width: 46, height: 11, borderRadius: 6, background: c, display: "inline-block"}} />)}
        </div>
      </div>
    </AbsoluteFill>
  );
};

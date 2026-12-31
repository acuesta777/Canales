import React, {useMemo} from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont as loadArchivo} from "@remotion/google-fonts/ArchivoBlack";
import {loadFont as loadGrotesk} from "@remotion/google-fonts/SpaceGrotesk";

const archivo = loadArchivo().fontFamily;
const grotesk = loadGrotesk("normal", {weights: ["500", "700"], subsets: ["latin"]}).fontFamily;

export type Flujo11Props = {
  palabra: string;   // la palabra que arma el campo (una sola, mayúsculas, máx. 12 letras)
  rotulo: string;    // rótulo chico arriba
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const TINTA = "#1E1A17", TERRACOTA = "#C4552E", CREMA = "#F1E8D8";
const W = 1920, H = 1080, NP = 2300, COLA = 42, FRAMES = 150;

// value noise propio (fbm) determinista
const suave = (t: number) => t * t * (3 - 2 * t);
const r2 = (i: number, j: number) => random(`vn${i}_${j}`);
const vnoise = (x: number, y: number) => {
  const xi = Math.floor(x), yi = Math.floor(y), u = suave(x - xi), v = suave(y - yi);
  return (r2(xi, yi) * (1 - u) + r2(xi + 1, yi) * u) * (1 - v) + (r2(xi, yi + 1) * (1 - u) + r2(xi + 1, yi + 1) * u) * v;
};
const fbm = (x: number, y: number) => vnoise(x, y) * 0.55 + vnoise(x * 2.1, y * 2.1) * 0.3 + vnoise(x * 4.3, y * 4.3) * 0.15;

// puntos del esqueleto de la palabra: se muestrean desde un canvas de texto al construir la simulación
const puntosPalabra = (palabra: string): [number, number][] => {
  if (typeof document === "undefined") return [];
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d")!;
  g.fillStyle = "#000"; g.textAlign = "center"; g.textBaseline = "middle";
  let fs = 330;
  g.font = `${fs}px "Archivo Black", Arial Black, sans-serif`;
  while (g.measureText(palabra).width > 1600 && fs > 80) { fs -= 12; g.font = `${fs}px "Archivo Black", Arial Black, sans-serif`; }
  g.fillText(palabra, W / 2, H / 2 + 20);
  const d = g.getImageData(0, 0, W, H).data, out: [number, number][] = [];
  for (let y = 0; y < H; y += 9) for (let x = 0; x < W; x += 9) if (d[(y * W + x) * 4 + 3] > 128) out.push([x, y]);
  return out;
};

export const Flujo11: React.FC<Flujo11Props> = (P) => {
  const reloj = useCurrentFrame(), {durationInFrames} = useVideoConfig();
  // en planos cortos la animación se acelera para que la palabra llegue a formarse
  const frame = Math.min(FRAMES - 1, Math.round(reloj * Math.max(1, FRAMES / durationInFrames)));
  const {fps} = useVideoConfig();

  // simulación precalculada una sola vez: pos[p][f] = [x, y]
  const sim = useMemo(() => {
    const objetivos = puntosPalabra(P.palabra);
    const pos: Float32Array = new Float32Array(NP * FRAMES * 2);
    const x = new Float32Array(NP), y = new Float32Array(NP), libre = new Uint8Array(NP).fill(1);
    const meta = new Int32Array(NP).fill(-1);
    for (let p = 0; p < NP; p++) { x[p] = random(`x${p}`) * W; y[p] = random(`y${p}`) * H; }
    const orden = objetivos.map((_, i) => i).sort((a, b) => random(`o${a}`) - random(`o${b}`)).slice(0, 760);
    for (let f = 0; f < FRAMES; f++) {
      const alinea = interpolate(f, [40, 90], [0, 1], clamp);
      for (let p = 0; p < NP; p++) {
        const caos = fbm(x[p] / 260 + f * 0.004, y[p] / 260) * Math.PI * 4;
        const flujo = Math.sin(x[p] / 230 + f * 0.03) * 0.55;               // flujo horizontal ondulado
        let ang = caos * (1 - alinea) + flujo * alinea;
        let vel = 4.2;
        if (meta[p] >= 0) {                                                   // reclutada: gira hacia su objetivo
          const [tx, ty] = objetivos[meta[p]];
          const a2 = Math.atan2(ty - y[p], tx - x[p]), d = Math.hypot(tx - x[p], ty - y[p]);
          ang = a2; vel = Math.min(9, 1.5 + d * 0.12);
          if (d < 3) { x[p] = tx; y[p] = ty; vel = 0; }
        }
        x[p] += Math.cos(ang) * vel; y[p] += Math.sin(ang) * vel;
        if (meta[p] < 0) { if (x[p] > W) x[p] = 0; if (x[p] < 0) x[p] = W; if (y[p] > H) y[p] = 0; if (y[p] < 0) y[p] = H; }
        pos[(p * FRAMES + f) * 2] = x[p]; pos[(p * FRAMES + f) * 2 + 1] = y[p];
      }
      if (f === 52) {                                                         // cada objetivo recluta a la partícula libre más cercana
        for (const o of orden) {
          let mejor = -1, md = 1e12;
          for (let p = 0; p < NP; p++) if (libre[p]) { const d = (x[p] - objetivos[o][0]) ** 2 + (y[p] - objetivos[o][1]) ** 2; if (d < md) { md = d; mejor = p; } }
          if (mejor >= 0) { libre[mejor] = 0; meta[mejor] = o; }
        }
      }
    }
    return {pos, objetivos};
  }, [P.palabra]);

  const alineacion = Math.round(interpolate(frame, [40, 100], [4, 100], clamp));
  const remate = interpolate(frame, [100, 125], [0, 1], clamp);
  const tit = spring({frame: frame - 100, fps, config: {damping: 14, stiffness: 120}});

  // --- animación: pliegue 3D por mitades + contenidos girando de abajo hacia arriba ---
  const puerta = (retraso: number) => spring({frame: frame - retraso, fps, config: {damping: 200, stiffness: 70}});
  const sIzq = puerta(0), sDer = puerta(9);
  const angIzq = interpolate(sIzq, [0, 1], [92, 0], clamp);
  const angDer = interpolate(sDer, [0, 1], [-92, 0], clamp);
  const giro = (retraso: number) => spring({frame: frame - retraso, fps, config: {damping: 16, stiffness: 90}});
  const gMedidor = giro(22), gRotulo = giro(34);
  const rotMedidor = interpolate(gMedidor, [0, 1], [-90, 0]);
  const rotRotulo = interpolate(gRotulo, [0, 1], [-90, 0]);
  const opMedidor = interpolate(gMedidor, [0, 0.3], [0, 1], clamp);
  const opRotulo = interpolate(gRotulo, [0, 0.3], [0, 1], clamp);
  const rotPalabra = interpolate(Math.min(1, Math.max(0, tit)), [0, 1], [-90, 0], clamp);

  // tamaño de la palabra: nunca se sale del cuadro (margen ≥ 5 %)
  const baseFs = P.palabra.length > 8 ? 230 : 300;
  const n = Math.max(1, P.palabra.length);
  const fsPalabra = Math.min(baseFs, Math.floor(1700 / (n * 0.76 + 0.05)));

  // estelas: últimos COLA frames de cada partícula, opacidad decreciente (agrupadas por color y tramo para dibujar rápido)
  const tramos: React.ReactNode[] = [];
  for (let k = 0; k < 6; k++) {
    for (const [color, esTerra] of [[TINTA, false], [TERRACOTA, true]] as [string, boolean][]) {
      let d = "";
      for (let p = 0; p < NP; p++) {
        if ((p % 10 < 3) !== esTerra) continue;                               // 70% tinta, 30% terracota
        const f1 = frame - k * (COLA / 6), f0 = f1 - COLA / 6;
        if (f0 < 0) continue;
        const a = Math.floor(f0), b = Math.floor(f1);
        const x0 = sim.pos[(p * FRAMES + a) * 2], y0 = sim.pos[(p * FRAMES + a) * 2 + 1];
        const x1 = sim.pos[(p * FRAMES + b) * 2], y1 = sim.pos[(p * FRAMES + b) * 2 + 1];
        const xm = sim.pos[(p * FRAMES + Math.floor((a + b) / 2)) * 2], ym = sim.pos[(p * FRAMES + Math.floor((a + b) / 2)) * 2 + 1];
        if (Math.hypot(x1 - x0, y1 - y0) > 140 || Math.hypot(xm - x0, ym - y0) > 90 || Math.hypot(x1 - xm, y1 - ym) > 90) continue;                   // la partícula dio la vuelta por el borde: no se une
        d += `M${x0.toFixed(0)} ${y0.toFixed(0)}Q${xm.toFixed(0)} ${ym.toFixed(0)} ${x1.toFixed(0)} ${y1.toFixed(0)}`;
      }
      if (d) tramos.push(<path key={`${k}${color}`} d={d} stroke={color} strokeWidth={2.2 - k * 0.15} strokeLinecap="round" fill="none" opacity={0.62 * Math.pow(1 - k / 6, 1.6)} />);
    }
  }

  const escena = (
    <div style={{position: "absolute", left: 0, top: 0, width: W, height: H, background: `radial-gradient(circle at 50% 45%, #f7efe1 0%, ${CREMA} 55%, #dccdb4 100%)`}}>
      <svg width={W} height={H} style={{position: "absolute", top: 0, left: 0}}>
        <defs>
          <filter id="grano"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="5" /><feColorMatrix type="saturate" values="0" /></filter>
          <radialGradient id="vin" cx="0.5" cy="0.5" r="0.75"><stop offset="0.55" stopColor="rgba(120,70,20,0)" /><stop offset="1" stopColor="rgba(120,70,20,.28)" /></radialGradient>
        </defs>
        {tramos}
        <rect width={W} height={H} filter="url(#grano)" opacity={0.08} style={{mixBlendMode: "multiply"}} />
        <rect width={W} height={H} fill="url(#vin)" />
      </svg>
    </div>
  );

  return (
    <AbsoluteFill style={{background: CREMA}}>
      {/* fondo y estelas: se despliega como puerta de dos hojas */}
      <AbsoluteFill style={{perspective: 1700, perspectiveOrigin: "50% 50%"}}>
        <div style={{position: "absolute", left: 0, top: 0, width: W / 2, height: H, transformOrigin: "0% 50%", transform: `rotateY(${angIzq}deg)`, backfaceVisibility: "hidden"}}>
          <div style={{position: "absolute", inset: 0, overflow: "hidden"}}>{escena}</div>
        </div>
        <div style={{position: "absolute", left: W / 2, top: 0, width: W / 2, height: H, transformOrigin: "100% 50%", transform: `rotateY(${angDer}deg)`, backfaceVisibility: "hidden"}}>
          <div style={{position: "absolute", left: -W / 2, top: 0, width: W, height: H}}>
            <div style={{position: "absolute", left: 0, top: 0, width: W, height: H, clipPath: `inset(0 0 0 ${W / 2}px)`}}>{escena}</div>
          </div>
        </div>
      </AbsoluteFill>

      {/* la palabra nítida se engrosa en terracota con sombra */}
      <div style={{position: "absolute", left: 0, right: 0, top: 0, bottom: 0, display: "flex", alignItems: "center", justifyContent: "center", paddingTop: 40}}>
        <span style={{display: "inline-block", whiteSpace: "nowrap", transformOrigin: "50% 100%", transform: `perspective(1000px) rotateX(${rotPalabra}deg)`,
                      fontFamily: archivo, fontSize: fsPalabra, color: TERRACOTA, opacity: remate * Math.min(1, Math.max(0, tit)),
                      WebkitTextStroke: `${remate * 10}px ${TERRACOTA}`, textShadow: `0 ${10 * remate}px 0 rgba(30,26,23,.55)`, letterSpacing: 4}}>
          {P.palabra}
        </span>
      </div>

      {/* rótulo y medidor de alineación */}
      <div style={{position: "absolute", left: 96, top: 70, maxWidth: 1000, fontFamily: grotesk, fontWeight: 700, fontSize: 28, letterSpacing: 6, color: TINTA,
                   transformOrigin: "50% 100%", transform: `perspective(900px) rotateX(${rotRotulo}deg)`, opacity: opRotulo}}>{P.rotulo}</div>
      <div style={{position: "absolute", right: 96, bottom: 70, width: 360, fontFamily: grotesk, fontWeight: 500, fontSize: 22, letterSpacing: 3, color: TINTA,
                   transformOrigin: "50% 100%", transform: `perspective(900px) rotateX(${rotMedidor}deg)`, opacity: opMedidor}}>
        ALINEACIÓN {alineacion}%
        <div style={{marginTop: 8, height: 8, background: "rgba(30,26,23,.18)", borderRadius: 4}}>
          <div style={{width: `${alineacion}%`, height: 8, background: TERRACOTA, borderRadius: 4}} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

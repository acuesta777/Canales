import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadFraunces} from "@remotion/google-fonts/Fraunces";
import {loadFont as loadJost} from "@remotion/google-fonts/Jost";

const fraunces = loadFraunces("normal", {weights: ["800"], subsets: ["latin"]}).fontFamily;
loadFraunces("italic", {weights: ["600"], subsets: ["latin"]});
const jost = loadJost("normal", {weights: ["500"], subsets: ["latin"]}).fontFamily;

export type Diorama21Props = {
  foto: string;      // archivo en public/: el personaje recortado en papel
  titulo: string;    // dato corto
  etiqueta: string;  // nombre
  frase: string;     // frase final, corta
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const onda = (y: number, amp: number, paso: number, sem: string) => {
  let d = `M -200 ${y}`;
  for (let x = -200; x < 2120; x += paso) d += ` Q ${x + paso / 2} ${y - amp * (0.4 + random(sem + x))} ${x + paso} ${y + (random(sem + "b" + x) - 0.5) * amp * 0.5}`;
  return d + " L 2200 1300 L -200 1300 Z";
};
const Pino = ({x, y, h, c}: {x: number; y: number; h: number; c: string}) => (
  <path d={`M${x} ${y - h} L${x + h * 0.18} ${y - h * 0.66} L${x + h * 0.11} ${y - h * 0.66} L${x + h * 0.27} ${y - h * 0.33} L${x + h * 0.17} ${y - h * 0.33} L${x + h * 0.34} ${y} L${x - h * 0.34} ${y} L${x - h * 0.17} ${y - h * 0.33} L${x - h * 0.27} ${y - h * 0.33} L${x - h * 0.11} ${y - h * 0.66} L${x - h * 0.18} ${y - h * 0.66} Z`} fill={c} />
);

// barrido diagonal: región visible que avanza con p (0..1); "none" al terminar
const diag = (p: number, mirror: boolean) => {
  if (p >= 1) return "none";
  const c = -200 + p * 3900;
  const pts: [number, number][] = [[-400, -400], [c, -400], [c - 1400, 1500], [-400, 1500]];
  return `polygon(${pts.map(([x, y]) => `${mirror ? 1920 - x : x}px ${y}px`).join(", ")})`;
};

export const Diorama21: React.FC<Diorama21Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const out = Easing.out(Easing.cubic);
  const prog = (a: number, b: number) => interpolate(frame, [a, b], [0, 1], {...clamp, easing: out});
  const remate = Math.round(D * 0.6);
  const luz = frame < remate ? 0 : frame < remate + 12 ? (Math.sin(frame * 2.2) > 0 ? 1 : 0.2) : 1;

  const pFondo = prog(0, 22);
  const pLuna = prog(8, 36);
  const iniPers = 20;
  const personaje = spring({frame: frame - iniPers, fps, durationInFrames: 40, config: {damping: 200}});
  const pEtiq = prog(24, 46);
  const pTit = prog(32, 58);
  const pFrase = prog(remate + 10, remate + 30);
  const pFlies = prog(30, 60);

  // cada capa: sombra proyectada, canto claro, posición final fija, revelada con barrido diagonal
  const Capa = ({i, children}: {i: number; children: React.ReactNode}) => (
    <svg width={1920} height={1080} style={{position: "absolute", overflow: "visible", transformOrigin: "50% 75%",
      transform: `translate(${-i * 16}px, 0px) scale(${1 + i * 0.024})`,
      clipPath: diag(prog((i - 1) * 9, (i - 1) * 9 + 30), i % 2 === 0),
      filter: "drop-shadow(0 -10px 16px rgba(0,0,0,0.45))"}}>
      <g stroke="rgba(255,240,210,0.35)" strokeWidth={2.5}>{children}</g>
    </svg>
  );

  return (
    <AbsoluteFill style={{background: "#0b1020", overflow: "hidden"}}>
      <div style={{position: "absolute", inset: 0, background: "linear-gradient(#16213f, #35477a 60%, #7b86ad)", clipPath: diag(pFondo, false)}} />

      {/* cielo: luna que se abre y estrellas cuyos hilos se dibujan */}
      <svg width={1920} height={1080} style={{position: "absolute"}}>
        <defs>
          <clipPath id="lunaClip"><circle cx={1640} cy={200} r={180 * pLuna} /></clipPath>
        </defs>
        <g clipPath="url(#lunaClip)">
          <circle cx={1640} cy={200} r={170} fill="#f4e7bd" opacity={0.13} />
          <circle cx={1640} cy={200} r={105} fill="#f4e7bd" />
          {[[1610, 170, 22], [1680, 225, 16], [1615, 245, 11]].map(([x, y, r]) => <circle key={x + y} cx={x} cy={y} r={r} fill="#dccd9d" />)}
        </g>
        {[140, 340, 1250, 1430, 1820, 620, 960].map((x, i) => {
          const s = prog(14 + i * 4, 38 + i * 4);
          const y = 70 + random("e" + i) * 190, bal = Math.sin(frame / 16 + i) * 9;
          const pts = Array.from({length: 10}).map((_, k) => { const r = k % 2 ? 9 : 22, a = (k / 10) * Math.PI * 2 - Math.PI / 2; return `${x + bal + Math.cos(a) * r},${y + Math.sin(a) * r}`; }).join(" ");
          return (
            <g key={i}>
              <clipPath id={`cs${i}`}><rect x={x - 70} y={-20} width={140} height={(y + 90) * s} /></clipPath>
              <g clipPath={`url(#cs${i})`}>
                <line x1={x} y1={0} x2={x + bal} y2={y} stroke="#c9b98a" strokeWidth={1.5} />
                <polygon points={pts} fill="#e8b94f" />
              </g>
            </g>
          );
        })}
      </svg>

      <Capa i={1}>
        <path d={onda(660, 110, 420, "a")} fill="#7482a8" />
        {[120, 260, 1500, 1660, 1790].map((x, k) => <Pino key={x} x={x} y={650} h={90 + (k % 3) * 25} c="#66749c" />)}
      </Capa>
      <Capa i={2}><path d={onda(750, 90, 380, "b")} fill="#495c80" /></Capa>
      <Capa i={3}>
        <path d={onda(850, 60, 500, "c")} fill="#324660" />
        {/* casita con ventana que se enciende y humo de papel */}
        {frame > remate && [0, 1, 2, 3].map((k) => {
          const t = ((frame - remate + k * 14) % 56) / 56;
          return <circle key={k} cx={1590 + t * 60} cy={610 - t * 170} r={14 + t * 30} fill="#e9e2d0" opacity={(1 - t) * 0.7} />;
        })}
        <rect x={1560} y={620} width={52} height={90} fill="#7a3f34" />
        <rect x={1400} y={690} width={260} height={180} fill="#a5574a" />
        <path d="M1375 700 L1530 580 L1685 700 Z" fill="#6d342c" />
        <rect x={1445} y={735} width={70} height={70} fill={luz > 0.5 ? "#ffd66b" : "#1c2436"} />
        <path d="M1480 735 V805 M1445 770 H1515" stroke="#5a2a22" strokeWidth={6} />
        <rect x={1560} y={765} width={55} height={105} fill="#4a2620" />
        <circle cx={1480} cy={770} r={150} fill="#ffcf5c" stroke="none" opacity={0.22 * luz} />
      </Capa>
      <Capa i={4}>
        <Pino x={60} y={1000} h={720} c="#17283a" /><Pino x={250} y={1040} h={480} c="#1d3044" />
        <Pino x={1880} y={1000} h={700} c="#17283a" />
      </Capa>

      {/* el personaje: recorte de papel quieto, un círculo se abre sobre la foto */}
      <div style={{position: "absolute", left: 330, top: 290, width: 500, height: 640, background: "#f3ead4", padding: 18,
        transform: `translate(-60px, 0px) rotate(-4deg) scale(1.08)`,
        clipPath: frame >= iniPers + 40 ? "none" : `circle(${personaje * 470}px at 50% 50%)`,
        boxShadow: "0 25px 45px rgba(0,0,0,0.55)"}}>
        <div style={{width: "100%", height: "100%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 15%", filter: "saturate(0.9) contrast(1.05)"}} />
      </div>

      <Capa i={5}>
        <path d={onda(960, 90, 160, "d")} fill="#0e1a24" />
        {[180, 760, 1200, 1760].map((x) => [-50, -20, 10, 40].map((g) => (
          <path key={x + "" + g} d={`M${x} 1060 Q ${x + g * 2} 930 ${x + g * 3.4} 890`} stroke="#14262f" strokeWidth={16} fill="none" />
        )))}
      </Capa>

      {/* luciérnagas */}
      <svg width={1920} height={1080} style={{position: "absolute", clipPath: diag(pFlies, true)}}>
        {Array.from({length: 26}).map((_, i) => {
          const x = random("lx" + i) * 1920 + Math.sin(frame / 20 + i) * 30, y = 520 + random("ly" + i) * 500 + Math.cos(frame / 26 + i * 2) * 22;
          return <g key={i} opacity={0.4 + 0.6 * Math.abs(Math.sin(frame / 12 + i))}><circle cx={x} cy={y} r={13} fill="#ffdd7a" opacity={0.2} /><circle cx={x} cy={y} r={4} fill="#ffeaa0" /></g>;
        })}
      </svg>

      {/* título y frase final: el texto sube desde una línea oculta */}
      <div style={{position: "absolute", left: 880, top: 250, width: 860, textAlign: "center"}}>
        <div style={{clipPath: pEtiq < 1 ? "inset(0)" : "none"}}>
          <div style={{transform: `translateY(${(1 - pEtiq) * 120}%)`, fontFamily: jost, fontSize: 34, letterSpacing: 8, textTransform: "uppercase", color: "#e8b94f"}}>{P.etiqueta}</div>
        </div>
        <div style={{clipPath: pTit < 1 ? "inset(0)" : "none"}}>
          <div style={{transform: `translateY(${(1 - pTit) * 120}%)`, fontFamily: fraunces, fontWeight: 800, fontSize: P.titulo.length > 16 ? 108 : 140, lineHeight: 1.05, color: "#f6eeda", textShadow: "0 4px 0 #b9a877, 0 16px 22px rgba(0,0,0,0.55)"}}>{P.titulo}</div>
        </div>
      </div>
      <div style={{position: "absolute", left: 620, right: 120, bottom: 55, textAlign: "center", clipPath: pFrase < 1 ? "inset(0)" : "none"}}>
        <div style={{transform: `translateY(${(1 - pFrase) * 120}%)`, fontFamily: fraunces, fontStyle: "italic", fontWeight: 600, fontSize: 56, color: "#ffe9b0", textShadow: "0 4px 14px rgba(0,0,0,0.9)"}}>{P.frase}</div>
      </div>

      {/* textura de cartulina */}
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "overlay", opacity: 0.3}}>
        <filter id="carton"><feTurbulence type="fractalNoise" baseFrequency="0.55" numOctaves={3} seed={5} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width={1920} height={1080} filter="url(#carton)" />
      </svg>
    </AbsoluteFill>
  );
};

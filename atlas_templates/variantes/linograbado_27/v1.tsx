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
  void fps; void k; void spring;

  // ORDEN INVERTIDO (todo termina antes del frame 80):
  // 1) foto enorme al centro -> retrocede  2) sello/firma enorme -> retrocede
  // 3) título a máquina de escribir        4) fondo, taco, rodillos, cinta, marcos
  const p = (a: number, b: number, e: (t: number) => number = Easing.out(Easing.cubic)) =>
    interpolate(frame, [a, b], [0, 1], {...clamp, easing: e});

  const fotoP = p(6, 36);
  const fotoO = interpolate(frame, [0, 5], [0, 1], clamp);
  const firmaP = p(22, 46);
  const firmaO = interpolate(frame, [22, 27], [0, 1], clamp);
  const tipeo = interpolate(frame, [40, 66], [0, 1], clamp);
  const bgA = interpolate(frame, [48, 62], [0, 1], clamp);
  const bgB = interpolate(frame, [54, 76], [0, 1], clamp);
  const negro = interpolate(frame, [48, 64], [0, 1], clamp);
  const rojo = interpolate(frame, [58, 78], [0, 1], clamp);
  const cinta = p(56, 78);
  const numO = interpolate(frame, [70, 80], [0, 1], clamp);

  const pop = (cx: number, cy: number, pr: number, amp: number) =>
    `translate(${(1 - pr) * (700 - cx)} ${(1 - pr) * (410 - cy)}) translate(${cx} ${cy}) scale(${1 + (1 - pr) * amp}) translate(${-cx} ${-cy})`;

  // título en líneas (mismo reparto que el original)
  const lineas = P.titulo.toUpperCase().split(" ").reduce((l: string[], w) => { const u = l[l.length - 1]; if (u !== undefined && (u + " " + w).length <= 16) l[l.length - 1] = u + " " + w; else l.push(w); return l; }, []);
  const maxLen = Math.max(1, ...lineas.map((l) => l.length));
  const baseFs = P.titulo.length > 20 ? 58 : 84;
  const tituloFs = Math.min(lineas.length > 4 ? 44 : baseFs, Math.floor((610 / maxLen - 4) / 0.4));
  const totalCh = lineas.reduce((a, l) => a + l.length, 0);
  const typed = Math.floor(tipeo * totalCh);
  const firmaFs = Math.max(16, Math.min(30, Math.floor(((560 / Math.max(1, P.firma.length)) - 3) / 0.5)));
  const bajadaFs = P.bajada.length > 60 ? 36 : P.bajada.length > 40 ? 44 : 52;

  // gubiada: lente afilada en las puntas
  const gubia = (x: number, y: number, l: number, g: number, ang: number, c: string, key: string) => <path key={key} d={`M0 0 Q${l / 2} ${-g} ${l} 0 Q${l / 2} ${g} 0 0Z`} fill={c} transform={`translate(${x} ${y}) rotate(${ang})`} />;

  // modo: "anim" = hoja animada; "full" = estado final; "fondo" = solo fondo (taco)
  const estampa = (modo: "anim" | "full" | "fondo") => {
    const an = modo === "anim";
    const fondoOnly = modo === "fondo";
    const oA = an ? bgA : 1;
    const oB = an ? bgB : 1;
    const fT = an ? pop(1010, 415, fotoP, 1.1) : undefined;
    const fO = an ? fotoO : 1;
    const sT = an ? pop(380, 458, firmaP, 2.2) : undefined;
    const sO = an ? firmaO : 1;
    const nCh = an ? typed : totalCh;
    let resto = nCh;
    return (
      <svg width={W} height={H} style={{display: "block", overflow: "visible"}}>
        <defs><filter id="tinta" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves={3} result="n" /><feDisplacementMap in="SourceGraphic" in2="n" scale={9} /></filter>
          <filter id="tinte"><feColorMatrix type="saturate" values="0" /><feComponentTransfer><feFuncR type="discrete" tableValues="0.08 0.08 0.35 0.75 0.94" /><feFuncG type="discrete" tableValues="0.07 0.07 0.31 0.68 0.9" /><feFuncB type="discrete" tableValues="0.06 0.06 0.27 0.56 0.81" /></feComponentTransfer></filter></defs>
        <rect width={W} height={H} fill={PAPEL} opacity={oA} />
        <g filter="url(#tinta)" opacity={oB}>
          <rect x={40} y={40} width={W - 80} height={H - 80} fill="#141210" />
          <circle cx={1010} cy={330} r={300} fill={ROJO} />
          {Array.from({length: 44}).map((_, i) => gubia(1010, 330, 330 + random("l" + i) * 200, 9, (i / 44) * 360, PAPEL, "s" + i))}
          {Array.from({length: 130}).map((_, i) => gubia(60 + (i % 10) * 76 + random("a" + i) * 30, 500 + Math.floor(i / 10) * 22 + Math.sin(i) * 8, 56, 6, Math.sin(i * 0.7) * 12, PAPEL, "o" + i))}
          <rect x={720} y={90} width={580} height={650} fill={PAPEL} />
        </g>
        {!fondoOnly && <>
          <image href={staticFile(P.foto)} x={742} y={112} width={536} height={606} preserveAspectRatio="xMidYMin slice" filter="url(#tinte)" transform={fT} opacity={fO} />
          <text x={90} y={170} fontFamily={anton} fontSize={tituloFs} letterSpacing={4} fill={PAPEL}>{lineas.map((l, i) => { const n = Math.max(0, Math.min(l.length, resto)); resto -= l.length; return <tspan key={i} x={90} dy={i ? "1.15em" : 0}>{l.slice(0, n)}</tspan>; })}</text>
          <g transform={sT} opacity={sO}>
            <rect x={90} y={430} width={580} height={56} fill={ROJO} />
            <text x={380} y={468} textAnchor="middle" fontFamily={anton} fontSize={firmaFs} letterSpacing={3} fill={PAPEL}>{P.firma.toUpperCase()}</text>
          </g>
        </>}
      </svg>
    );
  };
  const rodillo = (t: number, c: string) => t > 0 && t < 1 && <div style={{position: "absolute", left: t * (W + 160) - 160, top: -30, width: 130, height: H + 60, borderRadius: 60, background: `linear-gradient(90deg, ${c}, #777 45%, ${c})`, boxShadow: "0 20px 40px #000a"}} />;

  return (
    <AbsoluteFill style={{overflow: "hidden"}}>
      <div style={{position: "absolute", inset: 0, background: "radial-gradient(circle at 50% 40%, #4a3526, #1c130d)", opacity: bgA}} />
      <div style={{position: "absolute", left: 260, top: 180, width: W, height: H, perspective: 2400}}>
        {/* taco de linóleo: imagen espejada (aparece de último) */}
        <div style={{position: "absolute", inset: 0, background: "#8a6f5c", transform: "scaleX(-1)", boxShadow: "0 30px 60px #000c", opacity: bgA}}>
          <div style={{position: "absolute", inset: 0, clipPath: `inset(0 0 0 ${100 - negro * 100}%)`, opacity: 0.9}}>{estampa("fondo")}</div>
        </div>
        {rodillo(negro, "#111")}{rodillo(rojo, ROJO)}
        {/* la hoja: foto, sello y título primero; fondo después */}
        <div style={{position: "absolute", inset: 0, transformStyle: "preserve-3d", transform: `translateY(0px) translateZ(0px) rotateY(0deg)`}}>
          <div style={{position: "absolute", inset: 0, backfaceVisibility: "hidden"}}>{estampa("anim")}</div>
          <div style={{position: "absolute", inset: 0, backfaceVisibility: "hidden", transform: "rotateY(180deg)", background: PAPEL}}><div style={{opacity: 0.14, transform: "scaleX(-1)"}}>{estampa("full")}</div></div>
        </div>
      </div>
      <div style={{position: "absolute", left: 90, top: 40, maxWidth: 1700, transform: `translateX(${(1 - cinta) * -1400}px) rotate(-2deg)`, opacity: interpolate(frame, [56, 62], [0, 1], clamp), background: PAPEL, padding: "10px 40px", fontFamily: caveat, fontSize: bajadaFs, color: "#2a2118"}}>{P.bajada}</div>
      <div style={{position: "absolute", right: 90, top: 1020, fontFamily: caveat, fontSize: 40, color: PAPEL, opacity: numO}}>3/20</div>
    </AbsoluteFill>
  );
};

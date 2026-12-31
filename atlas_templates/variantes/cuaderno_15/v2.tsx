import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, Img, staticFile} from "remotion";
import {loadFont as loadKalam} from "@remotion/google-fonts/Kalam";
import {loadFont as loadIndie} from "@remotion/google-fonts/IndieFlower";

const kalam = loadKalam("normal", {weights: ["400", "700"], subsets: ["latin"]}).fontFamily;
const indie = loadIndie("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;

export type Cuaderno15Props = {
  titulo: string;
  items: string[];   // máx. 6
  ganador: number;   // índice del ítem que se resalta
  nota: string;      // nota roja del remate
  foto?: string;     // foto del personaje (polaroid a la derecha)
};

const AZUL = "#1f3a93";
const ROJO = "#c0282d";
const X = 330;        // margen izquierdo del texto (coordenadas de la hoja)
const Y0 = 360;       // base del primer renglón de la lista
const PASO = 100;     // separación entre renglones
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

type Dir = [number, number];
const IZQ: Dir = [-1, 0];
const DER: Dir = [1, 0];
const ARR: Dir = [0, -1];
const ABA: Dir = [0, 1];

// nube: arcos hacia afuera sobre una elipse, empezando por la izquierda
const nubePath = (cx: number, cy: number, rx: number, ry: number, n = 14) => {
  const pt = (i: number, k = 1) => {
    const a = (i / n) * Math.PI * 2 - Math.PI;
    return `${cx + Math.cos(a) * rx * k} ${cy + Math.sin(a) * ry * k}`;
  };
  let d = `M${pt(0)}`;
  for (let i = 0; i < n; i++) d += ` Q ${pt(i + 0.5, 1.3)} ${pt(i + 1)}`;
  return d;
};

export const Cuaderno15: React.FC<Cuaderno15Props> = ({titulo, items, ganador, nota, foto}) => {
  const frame = useCurrentFrame();
  const {durationInFrames: D} = useVideoConfig();
  const t = (a: number, b: number) =>
    interpolate(frame, [a, b], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});

  const lista = items.slice(0, 6);
  const n = lista.length;
  const palabras = titulo.split(/\s+/).filter(Boolean);
  const w = Math.max(1, palabras.length);

  // ---- calendario: una pieza por turno, bien separadas ----
  const kFoto = 1;
  const kTitulo = foto ? 2 : 1;
  const kItems = kTitulo + w;
  const kResalta = kItems + n;
  const kNube = kResalta + 1;
  const kNota = kNube + 1;
  const total = kNota + 1;
  const S = Math.max(6, Math.min(22, Math.floor((D * 0.85) / total)));
  const dur = Math.max(5, Math.min(10, S - 2));
  const inicioDe = (k: number) => k * S + 4;

  // entrada: viaja acelerando desde un borde y frena en seco con un golpe corto
  const pieza = (k: number, dir: Dir, dist: number, amp = 18) => {
    const f = frame - inicioDe(k);
    const p = interpolate(f, [0, dur], [1, 0], {...clamp, easing: Easing.in(Easing.cubic)});
    const kick = interpolate(f, [dur, dur + 2, dur + 6], [0, 1, 0], clamp) * amp;
    const off = dist * p - kick;
    return {x: dir[0] * off, y: dir[1] * off, v: f >= 0};
  };

  // ---- tamaños (se reducen solo si no caben con 5 % de margen) ----
  const largo = Math.max(1, ...lista.map((s) => s.length + 2));
  const fs = foto
    ? Math.max(40, Math.min(72, 780 / (largo * 0.46)))
    : Math.max(36, Math.min(72, 1000 / (largo * 0.5)));
  const tfs = Math.max(40, Math.min(92, 1380 / (Math.max(1, titulo.length) * 0.5)));
  const ancho = (s: string, px: number) => Math.min(foto ? 800 : 1000, s.length * px * 0.5);
  const anchoT = Math.min(1380, titulo.length * tfs * 0.5);
  const gy = Y0 + ganador * PASO;
  const gw = ancho(lista[ganador] ?? "", fs);

  // nota roja: posición final y tamaño que cabe
  const nx = foto ? X + 300 : Math.min(1420, X + gw + 270);
  const ny = foto ? Math.min(Y0 + n * PASO + 70, 945) : gy;
  const half = Math.max(80, Math.min(nx - 300, 1710 - nx));
  const nfs = Math.max(40, Math.min(96, (half * 1.8) / (Math.max(1, nota.length) * 0.5)));

  // ---- piezas ----
  const hoja = pieza(0, ABA, 1300, 24);
  const polaroid = pieza(kFoto, DER, 1900, 22);
  const pTit = palabras.map((_, j) => pieza(kTitulo + j, ARR, 700, 14));
  const dirItems: Dir[] = [IZQ, DER, ABA, ARR, IZQ, DER];
  const pItems = lista.map((_, i) => {
    const d = dirItems[i % dirItems.length];
    return pieza(kItems + i, d, d[0] !== 0 ? 1900 : 1300, 16);
  });
  const resalta = pieza(kResalta, DER, 1900, 20);
  const nube = pieza(kNube, ARR, 1300, 20);
  const sello = pieza(kNota, IZQ, 1900, 22);

  const finTitulo = inicioDe(kTitulo + w - 1) + dur;
  const subrayado = t(finTitulo, finTitulo + 10);
  const finNota = inicioDe(kNota) + dur + 2;
  const raya1 = t(finNota, finNota + 8);
  const raya2 = t(finNota + 6, finNota + 14);

  // la birome empuja el resaltador y se retira cuando llega la nube
  const temblor = Math.sin(frame * 1.7) * 4;
  const penVisible = frame >= inicioDe(kResalta) && frame < inicioDe(kNube);
  const px = X + gw + 25 + resalta.x;
  const py = gy - 20 + resalta.y;

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 40% 30%, #3a302a, #15110f)"}}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <defs>
          <filter id="tinta" x="-10%" y="-20%" width="120%" height="140%">
            <feTurbulence type="fractalNoise" baseFrequency="0.04 0.12" numOctaves={2} seed={4} result="n" />
            <feDisplacementMap in="SourceGraphic" in2="n" scale={4} />
          </filter>
          <filter id="papel">
            <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves={3} seed={2} />
            <feColorMatrix type="saturate" values="0" />
            <feComponentTransfer><feFuncA type="linear" slope="0.09" /></feComponentTransfer>
          </filter>
        </defs>

        <g transform="rotate(-1.4 960 540)">
          <g opacity={hoja.v ? 1 : 0} transform={`translate(${hoja.x} ${hoja.y})`}>
            <rect x={172} y={52} width={1600} height={1010} rx={10} fill="#000" opacity={0.35} />
            <rect x={160} y={35} width={1600} height={1010} rx={10} fill="#fbf9f1" />
            <rect x={160} y={35} width={1600} height={1010} filter="url(#papel)" />
            {Array.from({length: 17}).map((_, i) => (
              <line key={i} x1={160} x2={1760} y1={115 + i * 55 - 5} y2={115 + i * 55 - 5} stroke="#9cc7e4" strokeWidth={2} />
            ))}
            <line x1={285} x2={285} y1={35} y2={1045} stroke="#e58a8a" strokeWidth={3} />
            <line x1={295} x2={295} y1={35} y2={1045} stroke="#e58a8a" strokeWidth={2} />
            {Array.from({length: 9}).map((_, i) => (
              <circle key={i} cx={212} cy={110 + i * 108} r={20} fill="#221c19" />
            ))}
          </g>

          {/* Resaltador */}
          <path d={`M${X - 15} ${gy - 52} L${X + gw * 0.5} ${gy - 58} L${X + gw + 25} ${gy - 48} L${X + gw + 12} ${gy + 14} L${X + gw * 0.4} ${gy + 8} L${X - 8} ${gy + 16} Z`}
            fill="#ffe600" opacity={resalta.v ? 0.55 : 0} transform={`translate(${resalta.x} ${resalta.y})`}
            style={{mixBlendMode: "multiply"}} />

          <g filter="url(#tinta)">
            <text x={X} y={215} fontFamily={kalam} fontWeight={700} fontSize={tfs} fill={AZUL}>
              {palabras.map((p, j) => {
                const prev = j > 0 ? pTit[j - 1].y : 0;
                return (
                  <tspan key={j} dy={pTit[j].y - prev} fillOpacity={pTit[j].v ? 1 : 0}>
                    {p}{j < palabras.length - 1 ? " " : ""}
                  </tspan>
                );
              })}
            </text>
            <path d={`M${X} 248 Q ${X + anchoT / 2} 232 ${X + anchoT + 30} 244`}
              stroke={AZUL} strokeWidth={6} fill="none" strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - subrayado} />
            {lista.map((s, i) => (
              <g key={i} opacity={pItems[i].v ? 1 : 0} transform={`translate(${pItems[i].x} ${pItems[i].y})`}>
                <text x={X} y={Y0 + i * PASO} fontFamily={kalam} fontSize={fs} fill={AZUL}>{`• ${s}`}</text>
              </g>
            ))}
            <g opacity={nube.v ? 1 : 0} transform={`translate(${nube.x} ${nube.y})`}>
              <path d={nubePath(X + gw / 2 + 5, gy - 22, gw / 2 + 62, 58)} fill="none" stroke={AZUL} strokeWidth={6}
                strokeLinejoin="round" />
            </g>
            <g opacity={sello.v ? 1 : 0} transform={`translate(${sello.x} ${sello.y})`}>
              <g transform={`translate(${nx} ${ny}) rotate(-8)`}>
                <text textAnchor="middle" y={-10} fontFamily={indie} fontSize={nfs} fill={ROJO}>{nota}</text>
                <line x1={-150} x2={150} y1={20} y2={14} stroke={ROJO} strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - raya1} />
                <line x1={-135} x2={140} y1={38} y2={32} stroke={ROJO} strokeWidth={5} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - raya2} />
              </g>
            </g>
          </g>

          {/* Birome */}
          <g opacity={penVisible ? 1 : 0} transform={`translate(${px} ${py + temblor}) rotate(38)`}>
            <path d="M0 0 L-9 -34 L9 -34 Z" fill="#bfc3c9" />
            <rect x={-15} y={-330} width={30} height={298} rx={8} fill={AZUL} />
            <rect x={-15} y={-355} width={30} height={32} rx={8} fill="#11235c" />
            <rect x={15} y={-345} width={8} height={130} rx={4} fill="#cfd3da" />
          </g>
        </g>
      </svg>
      {foto ? (
        <div style={{position: "absolute", left: 1210, top: 270, width: 440, padding: "18px 18px 70px", background: "#fff",
          opacity: polaroid.v ? 1 : 0,
          boxShadow: "0 18px 40px rgba(0,0,0,0.35)", transform: `translate(${polaroid.x}px, ${polaroid.y}px) rotate(3deg)`}}>
          <Img src={staticFile(foto)} style={{width: "100%", height: 500, objectFit: "cover", objectPosition: "50% 20%"}} />
          <div style={{position: "absolute", left: 160, top: -28, width: 160, height: 56, background: "rgba(240,220,150,0.8)", transform: "rotate(-4deg)"}} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

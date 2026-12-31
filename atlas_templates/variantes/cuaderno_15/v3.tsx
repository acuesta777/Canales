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
  const {fps, durationInFrames: D} = useVideoConfig();
  const t = (a: number, b: number) =>
    interpolate(frame, [a, b], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});

  const barrido = t(0, 30); // barrido diagonal que destapa la hoja
  const lista = items.slice(0, 6);
  const n = lista.length;
  const inicio = 45;
  const finLista = Math.round(D * 0.58);
  const cada = (finLista - inicio) / Math.max(n, 1);
  const r = finLista + 8;                       // arranque del remate
  const resalta = t(r, r + 22);
  const nube = t(r + 22, r + 55);
  const selloRaw = spring({frame: frame - (r + 55), fps, config: {damping: 28, stiffness: 120}});
  const sello = Math.min(1, Math.max(0, selloRaw));
  const raya1 = t(r + 68, r + 78);
  const raya2 = t(r + 76, r + 86);
  const fotoR = t(18, 58);

  // con foto, la lista se achica para dejarle la columna derecha
  const largo = Math.max(1, ...lista.map((s) => s.length + 2));
  const fs = foto
    ? Math.max(40, Math.min(72, 780 / (largo * 0.46)))
    : Math.min(72, 1400 / (largo * 0.5));
  const fsT = Math.min(92, 1400 / (Math.max(1, titulo.length) * 0.52));
  const ancho = (s: string, px: number) => Math.min(foto ? 800 : 1300, s.length * px * 0.5);
  const gy = Y0 + ganador * PASO;
  const gw = ancho(lista[ganador] ?? "", fs);

  const selloX = foto ? X + 300 : Math.min(1420, X + gw + 270);
  const selloY = foto ? Y0 + n * PASO + 70 : gy;
  const semi = Math.max(60, Math.min(selloX - 96, 1824 - selloX));
  const fsN = Math.min(96, (2 * semi) / (Math.max(1, nota.length) * 0.52));

  // Punta de la birome: sigue lo que se está escribiendo / trazando
  let px = X, py = 215;
  if (frame < inicio) {
    px = X + ancho(titulo, fsT) * t(12, 34);
    if (frame >= 34) { px = X + ancho(titulo, fsT) * t(34, 44); py = 245; }
  } else if (frame < finLista) {
    const i = Math.min(n - 1, Math.floor((frame - inicio) / cada));
    const p = t(inicio + i * cada, inicio + i * cada + cada * 0.75);
    px = X + ancho(lista[i], fs) * p;
    py = Y0 + i * PASO - 10;
  } else {
    const a = nube * Math.PI * 2 - Math.PI;
    px = X + gw / 2 + Math.cos(a) * (gw / 2 + 70);
    py = gy - 22 + Math.sin(a) * 66;
  }
  const temblor = Math.sin(frame * 1.7) * 4;

  const sx = interpolate(barrido, [0, 1], [-800, 2000]);
  const tituloP = t(12, 34);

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
          <clipPath id="cp"><polygon points={`0,0 ${sx + 800},0 ${sx},1080 0,1080`} /></clipPath>
          <clipPath id="cs"><circle cx={0} cy={-40} r={sello * 800} /></clipPath>
          <clipPath id="ct"><rect x={X - 20} y={110} width={ancho(titulo, fsT) + 120} height={150} /></clipPath>
          {lista.map((s, i) => (
            <clipPath key={i} id={`c${i}`}>
              <rect x={X - 20} y={Y0 + i * PASO - 80} height={110} width={ancho(s, fs) + 120} />
            </clipPath>
          ))}
        </defs>

        <g clipPath={barrido < 1 ? "url(#cp)" : undefined}>
        <g transform={`rotate(-1.4 960 540)`}>
          <rect x={172} y={52} width={1600} height={1010} rx={10} fill="#000" opacity={0.35} />
          <rect x={160} y={35} width={1600} height={1010} rx={10} fill="#fbf9f1" />
          <rect x={160} y={35} width={1600} height={1010} filter="url(#papel)" />
          {Array.from({length: 17}).map((_, i) => (
            <line key={i} x1={160} x2={1760} y1={115 + i * 55 - 5} y2={115 + i * 55 - 5} stroke="#9cc7e4" strokeWidth={2}
              pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(6 + i * 1.5, 24 + i * 1.5)} />
          ))}
          <line x1={285} x2={285} y1={35} y2={1045} stroke="#e58a8a" strokeWidth={3}
            pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(10, 34)} />
          <line x1={295} x2={295} y1={35} y2={1045} stroke="#e58a8a" strokeWidth={2}
            pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(14, 38)} />
          {Array.from({length: 9}).map((_, i) => (
            <circle key={i} cx={212} cy={110 + i * 108} r={20} fill="#221c19" />
          ))}

          {/* Resaltador */}
          <path d={`M${X - 15} ${gy - 52} L${X + gw * 0.5} ${gy - 58} L${X + gw + 25} ${gy - 48} L${X + gw + 12} ${gy + 14} L${X + gw * 0.4} ${gy + 8} L${X - 8} ${gy + 16} Z`}
            fill="#ffe600" opacity={0.55} style={{mixBlendMode: "multiply", clipPath: `inset(0 ${(1 - resalta) * 100}% 0 0)`}} />

          <g filter="url(#tinta)">
            <g clipPath="url(#ct)">
              <text x={X} y={215} transform={`translate(0 ${(1 - tituloP) * 120})`} fontFamily={kalam} fontWeight={700} fontSize={fsT} fill={AZUL}>{titulo}</text>
            </g>
            <path d={`M${X} 248 Q ${X + ancho(titulo, fsT) / 2} 232 ${X + ancho(titulo, fsT) + 30} 244`}
              stroke={AZUL} strokeWidth={6} fill="none" strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(34, 44)} />
            {lista.map((s, i) => {
              const p = t(inicio + i * cada, inicio + i * cada + cada * 0.75);
              return (
                <g key={i} clipPath={`url(#c${i})`}>
                  <text x={X} y={Y0 + i * PASO} transform={`translate(0 ${(1 - p) * 110})`} fontFamily={kalam} fontSize={fs} fill={AZUL}>{`• ${s}`}</text>
                </g>
              );
            })}
            <path d={nubePath(X + gw / 2 + 5, gy - 22, gw / 2 + 62, 58)} fill="none" stroke={AZUL} strokeWidth={6}
              strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - nube} opacity={nube > 0 ? 1 : 0} />
            <g opacity={frame >= r + 55 ? 1 : 0}
              transform={`translate(${selloX} ${selloY}) rotate(-8)`}>
              <g clipPath={sello < 0.999 ? "url(#cs)" : undefined}>
                <text textAnchor="middle" y={-10} fontFamily={indie} fontSize={fsN} fill={ROJO}>{nota}</text>
                <line x1={-150} x2={150} y1={20} y2={14} stroke={ROJO} strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - raya1} />
                <line x1={-135} x2={140} y1={38} y2={32} stroke={ROJO} strokeWidth={5} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - raya2} />
              </g>
            </g>
          </g>

          {/* Birome */}
          <g opacity={frame > 10 && frame < r + 58 ? 1 : 0} transform={`translate(${px} ${py + temblor}) rotate(38)`}>
            <path d="M0 0 L-9 -34 L9 -34 Z" fill="#bfc3c9" />
            <rect x={-15} y={-330} width={30} height={298} rx={8} fill={AZUL} />
            <rect x={-15} y={-355} width={30} height={32} rx={8} fill="#11235c" />
            <rect x={15} y={-345} width={8} height={130} rx={4} fill="#cfd3da" />
          </g>
        </g>
        </g>
      </svg>
      {foto ? (
        <div style={{position: "absolute", left: 1210, top: 270, width: 440, padding: "18px 18px 70px", background: "#fff",
          boxShadow: "0 18px 40px rgba(0,0,0,0.35)", transform: `rotate(3deg)`,
          clipPath: fotoR < 1 ? `circle(${fotoR * 130}% at 50% 45%)` : "none"}}>
          <Img src={staticFile(foto)} style={{width: "100%", height: 500, objectFit: "cover", objectPosition: "50% 20%"}} />
          <div style={{position: "absolute", left: 160, top: -28, width: 160, height: 56, background: "rgba(240,220,150,0.8)", transform: "rotate(-4deg)"}} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, Img, staticFile} from "remotion";
import {loadFont as loadAnton} from "@remotion/google-fonts/Anton";
import {loadFont as loadArchivo} from "@remotion/google-fonts/ArchivoBlack";
import {loadFont as loadMono} from "@remotion/google-fonts/SpaceMono";

const anton = loadAnton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const archivo = loadArchivo("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const mono = loadMono("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;

export type Tipografia10Props = {
  titulo: string;      // rótulo del marco
  claves: string[];    // palabras que golpean, máx. 4
  foto?: string;       // foto del personaje
  lineas: string[];    // la frase completa partida en renglones, máx. 4
};

const CREMA = "#F1EADB", TERRA = "#C4552E", NEGRO = "#111010";
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
// ancho aproximado de Anton: 0,5 em por letra
const cabe = (s: string, max: number, ancho: number) => Math.min(max, Math.floor(ancho / (Math.max(s.length, 1) * 0.52)));

export const Tipografia10: React.FC<Tipografia10Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const claves = P.claves.slice(0, 4);
  const finClaves = Math.round(D * 0.48);
  const cada = finClaves / Math.max(claves.length, 1);
  const finLista = Math.round(D * 0.78);

  // escena actual: cada palabra, la frase y el remate; el fondo cambia con corte seco
  const enClaves = frame < finClaves;
  const i = Math.min(claves.length - 1, Math.floor(frame / cada));
  const escena = enClaves ? i : frame < finLista ? claves.length : claves.length + 1;
  const bg = [CREMA, TERRA, NEGRO][escena % 3];
  const tinta = bg === CREMA ? NEGRO : CREMA;
  const acento = bg === TERRA ? NEGRO : TERRA;
  const desde = enClaves ? Math.round(i * cada) : frame < finLista ? finClaves : finLista;

  // golpe: escala 3 -> 1 con blur y sacudón de 6 frames al impactar
  const golpe = spring({frame: frame - desde, fps, config: {damping: 16, stiffness: 220, mass: 0.7}});
  const escala = 3 - 2 * golpe;
  const blur = Math.max(0, (1 - golpe) * 14);
  const t = frame - desde - 6;
  const sacude = t >= 0 && t < 6 ? Math.sin(t * 2.6) * (6 - t) * 3 : 0;

  // remate: la palabra llena la pantalla y se reduce a un punto
  const ultima = claves[claves.length - 1] ?? "";
  const reduce = interpolate(frame, [finLista + 10, finLista + 28], [1, 0], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const lineas = P.lineas.slice(0, 4);
  const tam = Math.min(...lineas.map((l) => cabe(l, 150, P.foto ? 1100 : 1550)));
  const altoLinea = tam * 1.22;
  const y0 = 540 - (lineas.length * altoLinea) / 2;

  const seg = Math.floor(frame / fps), ff = frame % fps;

  return (
    <AbsoluteFill style={{background: bg, color: tinta, overflow: "hidden"}}>
      <AbsoluteFill style={{right: P.foto ? 600 : 0, width: "auto", transform: `translate(${sacude}px, ${sacude * 0.6}px)`}}>
        {enClaves && (
          <>
            {/* copia en contorno gigante detrás */}
            <div style={{position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: anton, fontSize: cabe(claves[i], 800, 2400), textTransform: "uppercase", color: "transparent", WebkitTextStroke: `3px ${tinta}`, opacity: 0.14, whiteSpace: "nowrap"}}>{claves[i]}</div>
            <div style={{position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: i % 2 ? archivo : anton, fontSize: cabe(claves[i], 380, P.foto ? 1100 : i % 2 ? 1200 : 1600), textTransform: "uppercase", transform: `scale(${escala})`, filter: `blur(${blur}px)`, whiteSpace: "nowrap"}}>{claves[i]}</div>
          </>
        )}

        {/* la frase sube dentro de máscaras y una barra la subraya */}
        {!enClaves && lineas.map((l, k) => {
          const ini = finClaves + k * 7;
          const sube = spring({frame: frame - ini, fps, config: {damping: 18, stiffness: 140}});
          const barra = interpolate(frame, [ini + 14, ini + 24], [0, 1], clamp);
          return (
            <div key={k} style={{position: "absolute", left: P.foto ? 130 : 180, top: y0 + k * altoLinea, height: altoLinea, overflow: "hidden", opacity: frame < finLista ? 1 : 1 - interpolate(frame, [finLista, finLista + 8], [0, 0.85], clamp)}}>
              <div style={{fontFamily: anton, fontSize: tam, lineHeight: 1.1, textTransform: "uppercase", whiteSpace: "nowrap", transform: `translateY(${(1 - sube) * altoLinea}px)`}}>{l}</div>
              <div style={{position: "absolute", left: 0, bottom: 2, height: 10, width: "100%", background: acento, transformOrigin: "left", transform: `scaleX(${barra})`}} />
            </div>
          );
        })}

        {frame >= finLista && (
          <>
            <div style={{position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: anton, fontSize: cabe(ultima, 620, P.foto ? 1150 : 1750), textTransform: "uppercase", color: acento, transform: `scale(${escala * reduce})`, filter: `blur(${blur}px)`, whiteSpace: "nowrap"}}>{ultima}</div>
            {/* el punto queda como final de la frase */}
            <div style={{position: "absolute", left: (P.foto ? 130 : 180) + Math.min(1550, lineas[lineas.length - 1].length * tam * 0.47) + 24, top: y0 + lineas.length * altoLinea - altoLinea * 0.32, width: 34, height: 34, borderRadius: "50%", background: TERRA, transform: `scale(${1 - reduce})`}} />
          </>
        )}
      </AbsoluteFill>

      {P.foto ? (
        <div style={{position: "absolute", left: 1340, top: 230, padding: 14, background: "#fff", boxShadow: "0 18px 40px rgba(0,0,0,0.4)", transform: `rotate(2deg) scale(${spring({frame: frame - 8, fps, config: {damping: 14}})})`}}>
          <Img src={staticFile(P.foto)} style={{display: "block", width: 470, height: 590, objectFit: "cover", objectPosition: "50% 20%"}} />
        </div>
      ) : null}
      {/* marco editorial fijo */}
      <div style={{position: "absolute", left: 70, top: 55, right: 70, display: "flex", justifyContent: "space-between", fontFamily: mono, fontSize: 24, letterSpacing: 3, textTransform: "uppercase"}}>
        <span>{P.titulo}</span>
      </div>
      <div style={{position: "absolute", left: 70, bottom: 55, fontFamily: mono, fontSize: 24}}>00:{String(seg).padStart(2, "0")}:{String(ff).padStart(2, "0")}</div>
      <div style={{position: "absolute", left: 300, right: 70, bottom: 66, height: 4, background: `${tinta}33`}}>
        <div style={{height: 4, width: `${(100 * frame) / (D - 1)}%`, background: acento}} />
      </div>
      <svg width={1920} height={1080} style={{position: "absolute"}}>
        {[[30, 30], [1890, 30], [30, 1050], [1890, 1050]].map(([x, y]) => (
          <g key={`${x}-${y}`} stroke={tinta} strokeWidth={2} fill="none">
            <path d={`M${x - 16} ${y} H${x + 16} M${x} ${y - 16} V${y + 16}`} /><circle cx={x} cy={y} r={8} />
          </g>
        ))}
        <filter id="grano">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={frame % 6} />
          <feColorMatrix type="saturate" values="0" />
        </filter>
        <rect width={1920} height={1080} filter="url(#grano)" opacity={0.12} style={{mixBlendMode: bg === NEGRO ? "screen" : "multiply"}} />
      </svg>
    </AbsoluteFill>
  );
};

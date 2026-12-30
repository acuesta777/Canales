import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadAnton} from "@remotion/google-fonts/Anton";
import {loadFont as loadBungee} from "@remotion/google-fonts/Bungee";
import {loadFont as loadHand} from "@remotion/google-fonts/PatrickHand";

const anton = loadAnton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const bungee = loadBungee("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const hand = loadHand("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;

export type Manga23Props = {
  titulo: string;    // título del capítulo
  fotos: string[];   // archivos en public/
  cartela: string;   // lo que se oye
  dialogo: string;   // globo, corto
  grito: string;     // onomatopeya del remate
};

const PAPEL = "#fbf8f1", TINTA = "#111";
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
// viñetas con cortes diagonales: [x, y, w, h, polígono en %]
const VINETAS: [number, number, number, number, string][] = [
  [60, 180, 1090, 470, "0 0, 100% 0, 92% 100%, 0 100%"],
  [1110, 180, 750, 470, "12% 0, 100% 0, 100% 100%, 0 100%"],
  [60, 670, 1800, 350, "0 0, 100% 0, 100% 100%, 0 100%"],
];

export const Manga23: React.FC<Manga23Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const foto = (i: number) => staticFile(P.fotos[i % P.fotos.length]);
  const zoomF = Math.round(D * 0.46), remate = Math.round(D * 0.6);
  const salta = (desde: number) => spring({frame: frame - desde, fps, config: {damping: 11, stiffness: 160}});

  // líneas cinéticas: cambian cada 2 frames
  const Lineas = ({cx, cy, color, n = 90}: {cx: number; cy: number; color: string; n?: number}) => {
    const sem = Math.floor(frame / 2);
    return (
      <svg width={1920} height={1080} style={{position: "absolute", left: 0, top: 0}}>
        {Array.from({length: n}).map((_, i) => {
          const a = (i / n) * Math.PI * 2 + random(`a${sem}-${i}`) * 0.05;
          const r = 380 + random(`r${sem}-${i}`) * 420, L = 2300, g = 0.006 + random(`g${i}`) * 0.012;
          return <polygon key={i} fill={color} points={`${cx + Math.cos(a) * r},${cy + Math.sin(a) * r} ${cx + Math.cos(a - g) * L},${cy + Math.sin(a - g) * L} ${cx + Math.cos(a + g) * L},${cy + Math.sin(a + g) * L}`} />;
        })}
      </svg>
    );
  };

  const Trama = ({op = 0.35}: {op?: number}) => (
    <div style={{position: "absolute", inset: 0, backgroundImage: "radial-gradient(#111 28%, transparent 30%)", backgroundSize: "12px 12px", transform: "rotate(45deg) scale(1.6)", opacity: op, mixBlendMode: "multiply", WebkitMaskImage: "linear-gradient(135deg, transparent 35%, #000 100%)"}} />
  );

  // zoom dramático a la segunda viñeta
  const z = interpolate(frame, [zoomF, remate], [0, 1], {...clamp, easing: Easing.in(Easing.poly(4))});
  const titulo = salta(2);
  const flash = frame >= remate && frame < remate + 3;
  const sacude = frame >= remate && frame < remate + 14 ? Math.sin(frame * 3) * (remate + 14 - frame) * 2 : 0;
  const grito = salta(remate + 4);

  return (
    <AbsoluteFill style={{background: PAPEL, overflow: "hidden"}}>
      {frame < remate ? (
        <AbsoluteFill style={{transformOrigin: "1485px 415px", transform: `scale(${1 + z * 1.6})`}}>
          <div style={{position: "absolute", left: 60, top: 40, fontFamily: anton, fontSize: 96, color: TINTA, textTransform: "uppercase", transform: `translateY(${(1 - titulo) * -200}px)`}}>{P.titulo}</div>
          {VINETAS.map(([x, y, w, h, poli], i) => {
            const desde = 8 + i * Math.round(D * 0.11);
            if (frame < desde) return null;
            const s = salta(desde);
            return (
              <div key={i} style={{position: "absolute", left: x, top: y, width: w, height: h, background: TINTA, clipPath: `polygon(${poli})`, transform: `scale(${1.12 - 0.12 * s})`}}>
                <div style={{position: "absolute", inset: 8, clipPath: `polygon(${poli})`, overflow: "hidden", background: PAPEL}}>
                  <Img src={foto(i)} style={{width: i === 2 ? "36%" : "100%", marginLeft: i === 2 ? "62%" : 0, height: "100%", objectFit: "cover", objectPosition: i === 2 ? "50% 40%" : i === 0 ? "50% 4%" : "50% 20%", filter: "grayscale(1) contrast(1.35) brightness(1.05)"}} />
                  <Trama />
                </div>
              </div>
            );
          })}
          {/* globo de diálogo ovalado */}
          {P.dialogo ? (<div style={{position: "absolute", left: 90, top: 210, transform: `scale(${salta(Math.round(D * 0.2))})`, background: "#fff", border: `6px solid ${TINTA}`, borderRadius: "50%", padding: "30px 46px", fontFamily: hand, fontSize: 46, color: TINTA, maxWidth: 420, textAlign: "center", lineHeight: 1.05}}>{P.dialogo}</div>) : null}
          {/* cartela */}
          <div style={{position: "absolute", left: 110, bottom: 90, maxWidth: 940, opacity: interpolate(frame, [Math.round(D * 0.34), Math.round(D * 0.34) + 8], [0, 1], clamp), background: PAPEL, border: `5px solid ${TINTA}`, padding: "14px 26px", fontFamily: anton, fontSize: 44, color: TINTA, textTransform: "uppercase"}}>{P.cartela}</div>
        </AbsoluteFill>
      ) : (
        <AbsoluteFill style={{transform: `translate(${sacude}px, ${sacude * 0.6}px)`}}>
          {/* splash a toda página */}
          <Img src={foto(3)} style={{width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 18%", filter: "grayscale(1) contrast(1.5)", transform: `scale(${interpolate(frame, [remate, D], [1.12, 1.22], clamp)})`}} />
          <Trama op={0.45} />
          <Lineas cx={960} cy={500} color={TINTA} />
          {P.grito ? (<div style={{position: "absolute", left: 0, right: 0, bottom: 250, textAlign: "center", fontFamily: bungee, fontSize: Math.min(230, Math.floor(1600 / (P.grito.length * 0.8))), color: "#fff", WebkitTextStroke: "26px #111", paintOrder: "stroke fill", transform: `scale(${2.2 - 1.2 * grito}) rotate(-6deg)`}}>{P.grito}</div>) : null}
          <div style={{position: "absolute", left: 160, right: 160, bottom: 60, opacity: interpolate(frame, [remate + 14, remate + 22], [0, 1], clamp), background: PAPEL, border: `6px solid ${TINTA}`, padding: "18px 30px", textAlign: "center", fontFamily: anton, fontSize: 52, color: TINTA, textTransform: "uppercase"}}>{P.cartela}</div>
        </AbsoluteFill>
      )}
      {flash && <AbsoluteFill style={{background: "#fff", mixBlendMode: "difference"}} />}
    </AbsoluteFill>
  );
};

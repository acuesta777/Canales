// Fotos del personaje: 4 diseños que rotan. El marco toma la forma de la foto (sin franjas ni cabezas cortadas).
import React from "react";
import {AbsoluteFill, Easing, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";

export type Foto = {src: string; w: number; h: number};
const FONDOS = ["#7c1f24", "#14304f", "#1f4a38", "#17161a", "#5a3a14"];
const suave = {extrapolateRight: "clamp", easing: Easing.inOut(Easing.sin)} as const;

const caja = (f: Foto, maxW: number, maxH: number) => {
  const k = Math.min(maxW / f.w, maxH / f.h);
  return {width: f.w * k, height: f.h * k};
};

const Desenfoque: React.FC<{foto: Foto; t: number}> = ({foto, t}) => (
  <Img src={staticFile(foto.src)} style={{width: "100%", height: "100%", objectFit: "cover", filter: "blur(45px) brightness(.45) saturate(1.2)", scale: String(1.2 + t * 0.08)}} />
);

const Cuadricula: React.FC<{color: string}> = ({color}) => (
  <AbsoluteFill style={{backgroundColor: color, backgroundImage: "linear-gradient(#ffffff1c 2px, transparent 2px), linear-gradient(90deg, #ffffff1c 2px, transparent 2px)", backgroundSize: "70px 70px"}} />
);

const Copia: React.FC<{foto: Foto; maxW: number; maxH: number; gris: boolean; borde?: string; estilo?: React.CSSProperties}> = ({foto, maxW, maxH, gris, borde = "16px 16px 16px 16px", estilo}) => (
  <div style={{background: "#f4f1e8", padding: borde, boxShadow: "0 35px 80px #000a", ...estilo}}>
    <Img src={staticFile(foto.src)} style={{...caja(foto, maxW, maxH), display: "block", filter: gris ? "grayscale(1) contrast(1.12)" : "contrast(1.05)"}} />
  </div>
);

export const FotoRotativa: React.FC<{fotos: Foto[]; k: number}> = ({fotos, k}) => {
  const f = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = interpolate(f, [0, durationInFrames], [0, 1], suave);
  const entra = (d = 0) => spring({frame: f - d, fps, config: {damping: 15}});
  const [a, b = fotos[0]] = fotos;
  const gris = k % 2 === 1;
  const lado = k % 8 < 4 ? 1 : -1;
  const color = FONDOS[k % FONDOS.length];
  const centro: React.CSSProperties = {justifyContent: "center", alignItems: "center"};

  if (k % 4 === 0) // copia impresa inclinada sobre la misma foto desenfocada
    return (
      <AbsoluteFill style={{background: "#000"}}>
        <Desenfoque foto={a} t={t} />
        <AbsoluteFill style={centro}>
          <Copia foto={a} maxW={1400} maxH={900} gris={gris} estilo={{rotate: `${lado * (3 - t * 2)}deg`, scale: String(0.96 + t * 0.07), translate: `0 ${(1 - entra()) * 900}px`}} />
        </AbsoluteFill>
      </AbsoluteFill>
    );
  if (k % 4 === 1) // polaroid que cae sobre cuadrícula de color
    return (
      <AbsoluteFill>
        <Cuadricula color={color} />
        <AbsoluteFill style={centro}>
          <Copia foto={a} maxW={1200} maxH={780} gris={gris} borde="26px 26px 110px 26px" estilo={{rotate: `${lado * interpolate(entra(), [0, 1], [-14, -3])}deg`, scale: String(interpolate(entra(), [0, 1], [1.5, 1]) + t * 0.05)}} />
        </AbsoluteFill>
      </AbsoluteFill>
    );
  if (k % 4 === 2) // dos fotos superpuestas
    return (
      <AbsoluteFill>
        <Cuadricula color={color} />
        <AbsoluteFill style={{...centro, flexDirection: "row", scale: String(1 + t * 0.05)}}>
          <Copia foto={a} maxW={850} maxH={820} gris={gris} estilo={{rotate: "-5deg", translate: `${(1 - entra()) * -1200}px ${-30 + t * 20}px`, marginRight: -40}} />
          <Copia foto={b} maxW={850} maxH={820} gris={!gris} estilo={{rotate: "4deg", translate: `${(1 - entra(10)) * 1200}px ${50 - t * 20}px`}} />
        </AbsoluteFill>
      </AbsoluteFill>
    );
  return ( // paralaje: fondo y foto se mueven en sentidos opuestos
    <AbsoluteFill style={{background: "#000"}}>
      <AbsoluteFill style={{translate: `${lado * (60 - t * 120)}px 0`}}><Desenfoque foto={a} t={t} /></AbsoluteFill>
      <AbsoluteFill style={{justifyContent: "center", alignItems: lado > 0 ? "flex-end" : "flex-start", padding: "0 150px"}}>
        <Copia foto={a} maxW={1150} maxH={920} gris={gris} borde="4px" estilo={{translate: `${lado * ((1 - entra()) * 1400 + t * -90)}px 0`}} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

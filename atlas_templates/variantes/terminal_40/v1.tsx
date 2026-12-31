import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/VT323";

const vt = loadFont("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Terminal40Props = {titulo: string; lineas: string[]; final: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const F = "#3dff74";

export const Terminal40: React.FC<Terminal40Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D, width, height} = useVideoConfig();
  const panelW = width - 92;
  const panelH = height - 92;

  // ORDEN INVERTIDO (todo termina en el frame 80 como máximo):
  // 0-28 sello final enorme al centro y retrocede | 18-54 foto enorme y retrocede
  // 30-80 títulos a máquina de escribir | 54-80 fondo, marco, barra y efectos

  // Sello final
  const finalLen = Math.max(1, P.final.length);
  const fsFinal = Math.min(96, Math.floor(1500 / (finalLen * 0.42)));
  const wFinal = finalLen * fsFinal * 0.42 + 72;
  const hFinal = fsFinal * 1.0;
  const sBig = Math.max(1, Math.min(2.4, (panelW * 0.9) / wFinal));
  const spStamp = spring({frame: frame - 10, fps, durationInFrames: 18, config: {damping: 14}});
  const popStamp = interpolate(frame, [0, 6], [0.5, 1], clamp);
  const stampScale = (sBig + (1 - sBig) * spStamp) * popStamp;
  const stampTx = ((panelW - wFinal * sBig) / 2 - 80) * (1 - spStamp);
  const stampTy = -(panelH / 2 - 60 - hFinal / 2) * (1 - spStamp);

  // Foto
  const spFoto = spring({frame: frame - 34, fps, durationInFrames: 20, config: {damping: 14}});
  const fotoBig = 1.5;
  const fotoScale = (fotoBig + (1 - fotoBig) * spFoto) * interpolate(frame, [18, 24], [0.6, 1], clamp);
  const fotoTx = (panelW / 2 - (1220 + 260)) * (1 - spFoto);
  const fotoTy = (panelH / 2 - (140 + 320)) * (1 - spFoto);

  // Texto a máquina de escribir (el resto va invisible para que el layout no salte)
  const tipea = (t: string, desde: number, dur: number, cursor = false) => {
    const n = Math.floor(interpolate(frame, [desde, desde + dur], [0, t.length], clamp));
    return (
      <>
        <span>{t.slice(0, n)}</span>
        {cursor ? <span style={{opacity: frame >= desde && frame % 16 < 9 ? 1 : 0}}>█</span> : null}
        <span style={{opacity: 0}}>{t.slice(n)}</span>
      </>
    );
  };
  const nLin = Math.max(1, P.lineas.length);
  const slot = 32 / nLin;
  const prog = interpolate(frame, [58, 80], [0, 1], clamp);

  // Fondo y marcos al final
  const fondoOn = frame >= 54 ? 1 : 0;
  const prende = interpolate(frame, [54, 72], [0.004, 1], clamp);
  const barra = interpolate(frame, [60, 74], [0, 1], clamp);
  const tarde = interpolate(frame, [66, 78], [0, 1], clamp);

  const glow = `0 0 3px ${F}, 0 0 12px ${F}, 0 0 28px #0a8f3a`;
  const titleSize = P.titulo.length > 52 ? 64 : P.titulo.length > 26 ? 82 : 104;

  return (
    <AbsoluteFill style={{background: "#0c0d0c", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${interpolate(frame, [0, D], [1, 1.07])})`}}>
        {/* fondo + marco: aparecen de últimos */}
        <div style={{position: "absolute", inset: 46, borderRadius: 56, background: "#021006", boxShadow: "0 0 0 26px #22251f, inset 0 0 140px #000", transform: `scaleY(${prende})`, opacity: fondoOn}} />
        <div style={{position: "absolute", inset: 46, borderRadius: 56, overflow: "hidden"}}>
          <div style={{position: "absolute", left: 0, top: 0, right: 0, padding: "10px 50px", background: F, color: "#021006", fontFamily: vt, fontSize: 40, transform: `translateY(${-100 * (1 - barra)}%)`}}>SISTEMA ARCHIVO 1.0 &nbsp;&nbsp; EN LÍNEA</div>
          <div style={{position: "absolute", left: 80, top: 110, width: 1080, fontFamily: vt, color: F, textShadow: glow}}>
            <div style={{fontSize: titleSize, lineHeight: 1.05}}>{tipea(P.titulo, 30, 24, true)}</div>
            <div style={{marginTop: 40, fontSize: 46, lineHeight: 1.5}}>
              {P.lineas.map((l, i) => <div key={i}>{tipea("> " + l, 46 + i * slot, slot)}</div>)}
              <div style={{marginTop: 24, opacity: frame >= 56 ? 1 : 0}}>[{"#".repeat(Math.round(prog * 24))}{".".repeat(24 - Math.round(prog * 24))}] {Math.round(prog * 100)}%</div>
            </div>
          </div>
          {/* foto en fósforo verde: enorme al centro y retrocede */}
          <div style={{position: "absolute", left: 1220, top: 140, width: 520, height: 640, border: `4px solid ${F}`, background: "#000", opacity: frame >= 18 ? 1 : 0, transform: `translate(${fotoTx}px, ${fotoTy}px) scale(${fotoScale})`, transformOrigin: "center"}}>
            <div style={{width: "100%", height: "100%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "grayscale(1) contrast(1.3)"}} />
            <div style={{position: "absolute", inset: 0, background: F, mixBlendMode: "multiply"}} />
          </div>
          {/* sello final: primero, enorme en el centro, luego retrocede */}
          <div style={{position: "absolute", left: 80, bottom: 60, transform: `translate(${stampTx}px, ${stampTy}px) scale(${stampScale})`, transformOrigin: "left center", opacity: 1, background: F, color: "#021006", fontFamily: vt, fontSize: fsFinal, padding: "0 36px", whiteSpace: "nowrap"}}>{P.final}</div>
          <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #000a 3px 6px)", opacity: tarde}} />
          <div style={{position: "absolute", left: 0, right: 0, height: 140, top: ((frame * 8) % 1300) - 160, background: "linear-gradient(transparent, #3dff7422, transparent)", opacity: tarde}} />
          <svg width="100%" height="100%" style={{position: "absolute", opacity: 0.1 * tarde, mixBlendMode: "screen"}}><filter id="r"><feTurbulence baseFrequency="0.8" seed={frame} /></filter><rect width="100%" height="100%" filter="url(#r)" /></svg>
          <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000d 100%), linear-gradient(120deg, #ffffff12, transparent 35%)", opacity: tarde}} />
          <AbsoluteFill style={{background: F, opacity: interpolate(frame, [30, 34, 42], [0, 0.45, 0], clamp) + random("p" + frame) * 0.025}} />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

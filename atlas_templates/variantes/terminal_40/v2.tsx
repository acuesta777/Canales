import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont} from "@remotion/google-fonts/VT323";

const vt = loadFont("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Terminal40Props = {titulo: string; lineas: string[]; final: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const F = "#3dff74";

export const Terminal40: React.FC<Terminal40Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const tipea = (t: string, desde: number, v = 2) => t.slice(0, Math.max(0, Math.floor((frame - desde) * v)));
  // golpe seco: resorte rígido, casi sin rebote
  const hit = (start: number) =>
    spring({frame: frame - start * k, fps, config: {damping: 28, stiffness: 420, mass: 0.6}});

  const tHeader = 2;
  const tTitle = 10;
  const palabras = P.titulo.split(" ");
  const tPhoto = 10 + palabras.length * 5 + 12;
  const tLines = tPhoto + 20;
  const tProg = tLines + 12 + P.lineas.length * 10;
  const tFinal = tProg + 36;

  const header = hit(tHeader);
  const photo = hit(tPhoto);
  const lines = hit(tLines);
  const progIn = hit(tProg);
  const fin = hit(tFinal);

  const prog = interpolate(frame, [(tProg + 6) * k, (tProg + 32) * k], [0, 1], clamp);
  const glow = `0 0 3px ${F}, 0 0 12px ${F}, 0 0 28px #0a8f3a`;
  const tF = tFinal * k;

  return (
    <AbsoluteFill style={{background: "#0c0d0c", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${interpolate(frame, [0, D], [1, 1.07])})`}}>
        <div style={{position: "absolute", inset: 46, borderRadius: 56, background: "#021006", overflow: "hidden", boxShadow: "0 0 0 26px #22251f, inset 0 0 140px #000"}}>
          {/* cabecera: cae desde arriba */}
          <div style={{position: "absolute", left: 0, top: 0, right: 0, padding: "10px 50px", background: F, color: "#021006", fontFamily: vt, fontSize: 40, transform: `translateY(${(1 - header) * -200}px)`, opacity: frame >= tHeader * k ? 1 : 0}}>SISTEMA ARCHIVO 1.0 &nbsp;&nbsp; EN LÍNEA</div>
          <div style={{position: "absolute", left: 80, top: 110, width: 1080, fontFamily: vt, color: F, textShadow: glow}}>
            {/* título: palabra por palabra cayendo */}
            <div style={{fontSize: P.titulo.length > 26 ? 82 : 104, lineHeight: 1.05}}>
              {palabras.map((w, i) => {
                const s = hit(tTitle + i * 5);
                return (
                  <React.Fragment key={i}>
                    <span style={{display: "inline-block", transform: `translateY(${(1 - s) * -420}px)`, opacity: frame >= (tTitle + i * 5) * k ? 1 : 0}}>{w}</span>
                    {i < palabras.length - 1 ? " " : null}
                  </React.Fragment>
                );
              })}
              <span style={{opacity: frame >= tTitle * k && frame % 16 < 9 ? 1 : 0}}>█</span>
            </div>
            <div style={{marginTop: 40, fontSize: 46, lineHeight: 1.5}}>
              {/* líneas: entran desde el borde izquierdo */}
              <div style={{transform: `translateX(${(1 - lines) * -1400}px)`, opacity: frame >= tLines * k ? 1 : 0}}>
                {P.lineas.map((l, i) => <div key={i}>{tipea("> " + l, (tLines + 8 + i * 10) * k)}</div>)}
              </div>
              {/* progreso: sube desde el borde inferior */}
              <div style={{marginTop: 24, transform: `translateY(${(1 - progIn) * 1100}px)`, opacity: frame >= tProg * k ? 1 : 0}}>[{"#".repeat(Math.round(prog * 24))}{".".repeat(24 - Math.round(prog * 24))}] {Math.round(prog * 100)}%</div>
            </div>
          </div>
          {/* foto en fósforo verde: entra desde el borde derecho */}
          <div style={{position: "absolute", left: 1220, top: 140, width: 520, height: 640, border: `4px solid ${F}`, background: "#000", transform: `translateX(${(1 - photo) * 1000}px)`, opacity: frame >= tPhoto * k ? 1 : 0}}>
            <div style={{width: "100%", height: "100%", backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: "grayscale(1) contrast(1.3)", clipPath: `inset(0 0 ${100 - interpolate(frame, [(tPhoto + 4) * k, (tPhoto + 20) * k], [0, 100], clamp)}% 0)`}} />
            <div style={{position: "absolute", inset: 0, background: F, mixBlendMode: "multiply"}} />
          </div>
          {/* final: golpe desde abajo-izquierda */}
          <div style={{position: "absolute", left: 80, bottom: 60, transform: `translate(${(1 - fin) * -1500}px, ${(1 - fin) * 500}px)`, opacity: frame > tF && (frame % 6 < 4 || frame > tF + 14 * k) ? 1 : 0, background: F, color: "#021006", fontFamily: vt, fontSize: 96, padding: "0 36px"}}>{P.final}</div>
          <AbsoluteFill style={{background: "repeating-linear-gradient(transparent 0 3px, #000a 3px 6px)"}} />
          <div style={{position: "absolute", left: 0, right: 0, height: 140, top: ((frame * 8) % 1300) - 160, background: "linear-gradient(transparent, #3dff7422, transparent)"}} />
          <svg width="100%" height="100%" style={{position: "absolute", opacity: 0.1, mixBlendMode: "screen"}}><filter id="r"><feTurbulence baseFrequency="0.8" seed={frame} /></filter><rect width="100%" height="100%" filter="url(#r)" /></svg>
          <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 55%, #000d 100%), linear-gradient(120deg, #ffffff12, transparent 35%)"}} />
          <AbsoluteFill style={{background: F, opacity: interpolate(frame, [tF - 4 * k, tF, tF + 6 * k], [0, 0.45, 0], clamp) + random("p" + frame) * 0.025}} />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

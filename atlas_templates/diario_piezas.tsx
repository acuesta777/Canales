// Diario antiguo por piezas: el formato es fijo; cada plano combina entrada, disposición, texto, cámara y remate.
import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont} from "@remotion/google-fonts/PlayfairDisplay";

const serif = loadFont("normal", {weights: ["700", "900"], subsets: ["latin"]}).fontFamily;
const TINTA = "#1d160e", ROJO = "#9e1b14", W = 1640, H = 880;

export type Props = {titular: string; cabecera: string; foto: string; entrada: number; disposicion: number; texto: number; camara: number; remate: number};

export const MetroComp: React.FC<Props> = (p) => {
  const f = useCurrentFrame();
  const {fps, durationInFrames: n} = useVideoConfig();
  const t = f / n;
  const s = spring({frame: f, fps, config: {damping: 15, mass: 0.9}});
  const u = 1 - s;
  const entrada = [
    `rotate(${u * 540}deg) scale(${s})`,
    `translateX(${u * 2000}px) rotate(${u * 8}deg)`,
    `translateY(${-u * 1300}px)`,
    `translateX(${-u * 2000}px) rotate(${-u * 8}deg)`,
    `translateY(${u * 1300}px) rotate(${u * 5}deg)`,
    `scale(${0.15 + 0.85 * s})`,
    `scaleY(${Math.max(0.02, s)})`,
  ][p.entrada % 7];
  const k = interpolate(t, [0, 1], [0, 1], {easing: Easing.inOut(Easing.quad)});
  const camara = [`scale(${1 + 0.07 * k})`, `translateX(${30 - 60 * k}px) scale(1.04)`, `scale(${1.09 - 0.08 * k})`][p.camara % 3];

  // el texto termina de aparecer antes del 55 % del plano
  const a = fps * 0.55, b = Math.max(a + 10, n * 0.55);
  const av = interpolate(f, [a, b], [0, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"});
  const d = p.disposicion % 5;
  const columna = d === 0 || d === 2;
  const largo = p.titular.length;
  const tam = columna ? (largo > 22 ? 100 : 120) : d === 4 ? 140 : largo > 24 ? 96 : 116;
  const palabras = p.titular.split(" ");
  const golpe = spring({frame: f - a, fps, config: {damping: 11}});
  let i = 0;
  const titulo = (
    <div style={{fontFamily: serif, fontWeight: 900, fontSize: tam, lineHeight: 1.08, color: TINTA, textAlign: "center",
      clipPath: p.texto % 4 === 2 ? `inset(-10% ${100 - av * 100}% -10% 0)` : undefined,
      transform: p.texto % 4 === 3 ? `scale(${2.2 - 1.2 * golpe})` : undefined, opacity: p.texto % 4 === 3 ? Math.min(1, golpe) : 1}}>
      {palabras.map((w, j) => (
        <React.Fragment key={j}>
          <span style={{display: "inline-block", opacity: p.texto % 4 === 0 ? (av * palabras.length >= j + 0.3 ? 1 : 0) : 1,
            transform: p.texto % 4 === 0 ? `scale(${interpolate(av * palabras.length - j, [0.3, 1], [1.5, 1], {extrapolateLeft: "clamp", extrapolateRight: "clamp"})})` : undefined}}>
            {w.split("").map((c, q) => {
              const visto = p.texto % 4 !== 1 || av * largo > i++;
              return <span key={q} style={{opacity: visto ? 1 : 0}}>{c}</span>;
            })}
          </span>{" "}
        </React.Fragment>
      ))}
      <div style={{height: 9, background: ROJO, width: `${p.remate % 2 === 1 ? interpolate(t, [0.6, 0.8], [0, 80], {extrapolateLeft: "clamp", extrapolateRight: "clamp"}) : 0}%`, margin: "14px auto 0"}} />
    </div>
  );
  const sello = spring({frame: f - n * 0.65, fps, config: {damping: 10}});
  const foto = (estilo: React.CSSProperties) => (
    <div style={{position: "relative", border: `4px solid ${TINTA}`, padding: 8, minWidth: 0, minHeight: 0, ...estilo}}>
      <Img src={staticFile(p.foto)} style={{width: "100%", height: "100%", objectFit: "contain", filter: "grayscale(1) sepia(0.35) contrast(1.05)"}} />
      {p.remate % 2 === 0 && (
        <div style={{position: "absolute", right: -30, bottom: -26, border: `7px solid ${ROJO}`, color: ROJO, fontFamily: serif, fontWeight: 900,
          fontSize: 46, padding: "6px 22px", background: "rgba(232,214,166,.85)", opacity: Math.min(1, sello),
          transform: `rotate(-9deg) scale(${2.4 - 1.4 * sello})`}}>EXCLUSIVA</div>
      )}
    </div>
  );
  const centro = (estilo: React.CSSProperties) => <div style={{display: "flex", alignItems: "center", justifyContent: "center", minWidth: 0, ...estilo}}>{titulo}</div>;
  const cuerpo = [
    <>{foto({flex: 1})}{centro({flex: 1})}</>,
    <>{centro({})}{foto({flex: 1})}</>,
    <>{centro({flex: 1})}{foto({width: 560})}</>,
    <>{foto({flex: 1})}{centro({})}</>,
    <>{centro({flex: 1})}{foto({alignSelf: "flex-end", width: 500, height: 320})}</>,
  ][d];

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 50% 40%, #5a3a1e, #1c1008 75%)", alignItems: "center", justifyContent: "center"}}>
      <div style={{transform: camara}}>
        <div style={{width: W, height: H, transform: entrada, background: "radial-gradient(circle at 45% 45%, #efdfb2, #cfae6e)",
          boxShadow: "0 30px 70px rgba(0,0,0,.6)", padding: "34px 60px 50px", boxSizing: "border-box", display: "flex", flexDirection: "column"}}>
          <div style={{fontFamily: serif, fontWeight: 900, fontSize: 72, textAlign: "center", color: TINTA, textTransform: "uppercase",
            borderTop: `5px solid ${TINTA}`, borderBottom: `5px solid ${TINTA}`, padding: "6px 0", letterSpacing: 4}}>{p.cabecera}</div>
          <div style={{flex: 1, minHeight: 0, display: "flex", gap: 46, marginTop: 36, flexDirection: columna || d === 4 ? "row" : "column"}}>{cuerpo}</div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

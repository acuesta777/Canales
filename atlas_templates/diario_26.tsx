// Prompt Atlas #26 — Diario Antiguo (prompt REAL del Atlas, sin inventar nada)
// Plantilla dinámica: todo el contenido entra por props (Periodico26Props). NO tocar filtros/springs.

import {
  AbsoluteFill,
  useCurrentFrame,
  interpolate,
  spring,
  useVideoConfig,
} from "remotion";
import React from "react";
import { Img, staticFile } from "remotion";

const PaperFilter = () => (
  <svg width="0" height="0" style={{ position: "absolute" }}>
    <defs>
      <filter id="paper" x="0%" y="0%" width="100%" height="100%">
        <feTurbulence type="fractalNoise" baseFrequency="0.65 0.012" numOctaves="3" seed="2" result="noise" />
        <feColorMatrix type="saturate" values="0" in="noise" result="grayNoise" />
        <feBlend in="SourceGraphic" in2="grayNoise" mode="multiply" result="blended" />
        <feComponentTransfer in="blended">
          <feFuncR type="linear" slope="0.95" intercept="0.05" />
          <feFuncG type="linear" slope="0.93" intercept="0.05" />
          <feFuncB type="linear" slope="0.80" intercept="0.05" />
        </feComponentTransfer>
      </filter>
      <filter id="inkBleed" x="-5%" y="-5%" width="110%" height="110%">
        <feTurbulence type="turbulence" baseFrequency="0.04" numOctaves="2" seed="5" result="turbulence" />
        <feDisplacementMap in="SourceGraphic" in2="turbulence" scale="2" xChannelSelector="R" yChannelSelector="G" />
      </filter>
      <filter id="selloInk">
        <feTurbulence type="fractalNoise" baseFrequency="0.5" numOctaves="2" seed="8" result="noise" />
        <feDisplacementMap in="SourceGraphic" in2="noise" scale="3" xChannelSelector="R" yChannelSelector="G" result="d" />
        <feGaussianBlur in="d" stdDeviation="0.4" />
      </filter>
    </defs>
  </svg>
);

export type Periodico26Props = {
  diario: string; lema: string; fecha: string; edicion: string; clima: string; folio: string;
  titular: string; bajada: string; col1: string; col3: string;
  aviso1: string; aviso2: string; foto: string; pieFoto: string; posFoto: string;
};

export const Periodico26: React.FC<Periodico26Props> = (P) => {
  const frame = useCurrentFrame();
  const D = (P as {diseno?: number}).diseno ?? 0;   // dónde va cada cosa
  const { fps } = useVideoConfig();

  // Página entra girando y creciendo desde el centro con spring
  const pageSpring = spring({ frame, fps, config: { damping: 14, stiffness: 80 } });
  const pageScale = interpolate(pageSpring, [0, 1], [0.1, 1]);
  const pageRotate = interpolate(pageSpring, [0, 1], [-12, 0]);

  // Dos copias fantasma — desenfoque de movimiento
  const g1 = spring({ frame: Math.max(0, frame - 3), fps, config: { damping: 14, stiffness: 80 } });
  const g2 = spring({ frame: Math.max(0, frame - 6), fps, config: { damping: 14, stiffness: 80 } });

  // El titular rebota al aterrizar
  const titularBounce = spring({ frame: Math.max(0, frame - 20), fps, config: { damping: 5, stiffness: 350 } });

  // Push-in lento Ken Burns en la foto
  const photoKB = interpolate(frame, [0, 450], [1.0, 1.1], { extrapolateRight: "clamp" });
  const photoX  = interpolate(frame, [0, 450], [0, -15],  { extrapolateRight: "clamp" });

  // Polvo en el haz de luz
  const dustOpacity = interpolate(frame, [15, 60, 300, 450], [0, 0.7, 0.5, 0.3], { extrapolateRight: "clamp" });

  // Remate frame ~100: sello "EDICIÓN ESPECIAL" rojo, escala 2.6 → 1, sacudida, polvillo
  const selloSpring = spring({ frame: Math.max(0, frame - 100), fps, config: { damping: 4, stiffness: 500 }, from: 2.6, to: 1 });
  const selloOpacity = interpolate(frame, [100, 110], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const selloShake = (frame > 108 && frame < 130)
    ? Math.sin((frame - 108) * 1.8) * interpolate(frame, [108, 130], [4, 0], { extrapolateRight: "clamp" })
    : 0;
  const polvillo = frame > 108 ? interpolate(frame, [108, 145], [1, 0], { extrapolateRight: "clamp" }) : 0;

  const colsVisible = interpolate(frame, [30, 55], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ background: "#2a1800", overflow: "hidden" }}>
      <PaperFilter />

      {/* Mesa de madera oscura con luz cálida central */}
      <AbsoluteFill style={{
        background: "radial-gradient(ellipse 70% 60% at 50% 48%, #3d2010 0%, #1a0a02 70%)",
      }} />
      <AbsoluteFill style={{
        background: "radial-gradient(ellipse 60% 50% at 50% 48%, rgba(255,210,100,0.22) 0%, transparent 70%)",
      }} />

      {/* Polvo en el haz de luz */}
      <AbsoluteFill style={{
        background: "radial-gradient(ellipse 30% 60% at 50% 10%, rgba(255,220,130,0.14) 0%, transparent 60%)",
        opacity: dustOpacity,
      }} />

      {/* Ghost 2 */}
      <AbsoluteFill style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{
          width: 1540, height: 860,
          background: "#F0E5B8",
          borderRadius: 3,
          opacity: 0.07,
          transform: `scale(${interpolate(g2, [0,1],[0.1,1])}) rotate(${interpolate(g2,[0,1],[-12,0])}deg)`,
        }} />
      </AbsoluteFill>

      {/* Ghost 1 */}
      <AbsoluteFill style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{
          width: 1540, height: 860,
          background: "#F0E5B8",
          borderRadius: 3,
          opacity: 0.13,
          transform: `scale(${interpolate(g1,[0,1],[0.1,1])}) rotate(${interpolate(g1,[0,1],[-12,0])}deg)`,
        }} />
      </AbsoluteFill>

      {/* ═══ PÁGINA ═══ */}
      <AbsoluteFill style={{ display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{
          width: 1540, height: 860,
          transform: `scale(${pageScale}) rotate(${pageRotate}deg)`,
          transformOrigin: "center center",
          position: "relative", overflow: "hidden",
          filter: "url(#paper)",
          borderRadius: 3,
          boxShadow: "0 30px 80px rgba(0,0,0,0.9)",
        }}>
          {/* Papel amarillento */}
          <div style={{ position: "absolute", inset: 0, background: "linear-gradient(135deg, #F5EDCC 0%, #EDE0A8 35%, #E6D690 55%, #EEE2B0 80%, #F2EBC8 100%)" }} />

          {/* Manchas de humedad */}
          <div style={{ position: "absolute", left: 820, top: 390, width: 260, height: 190, borderRadius: "60% 40% 50% 50%", background: "radial-gradient(ellipse, rgba(140,90,20,0.14) 0%, transparent 70%)", mixBlendMode: "multiply" }} />
          <div style={{ position: "absolute", left: 110, top: 590, width: 170, height: 120, borderRadius: "50%", background: "radial-gradient(ellipse, rgba(100,60,10,0.10) 0%, transparent 70%)", mixBlendMode: "multiply" }} />

          {/* Aureola de café */}
          <div style={{ position: "absolute", right: 170, bottom: 80, width: 150, height: 110, borderRadius: "50%", boxShadow: "0 0 0 8px rgba(100,60,10,0.12), 0 0 0 20px rgba(100,60,10,0.06)" }} />

          {/* Pliegue horizontal */}
          <div style={{ position: "absolute", top: 428, left: 0, right: 0, height: 1, background: "rgba(80,50,10,0.18)" }} />

          {/* Bordes tostados */}
          <div style={{ position: "absolute", inset: 0, background: "radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(90,50,5,0.4) 100%)", mixBlendMode: "multiply" }} />

          {/* ── CABECERA ── */}
          <div style={{ position: "absolute", top: 12, left: 20, right: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "Arial, sans-serif", fontSize: 13, color: "#2a1a00", marginBottom: 3 }}>
              <span>{P.clima}</span>
              <span>{P.folio}</span>
            </div>
            <div style={{ height: 3, background: "#1a0a00" }} />
            <div style={{ height: 1, background: "#1a0a00", marginTop: 2, marginBottom: 4 }} />
            {/* Nombre diario — Playfair 900 comprimido */}
            <div style={{ textAlign: "center", fontFamily: "Impact, 'Arial Black', serif", fontSize: 76, fontWeight: 900, color: "#1a0a00", letterSpacing: "-2px", lineHeight: 1, filter: "url(#inkBleed)" }}>
              {P.diario}
            </div>
            <div style={{ textAlign: "center", fontFamily: "Georgia, serif", fontSize: 15, fontStyle: "italic", color: "#2a1a00", marginTop: 2 }}>
              {P.lema}
            </div>
            <div style={{ height: 3, background: "#1a0a00", marginTop: 4 }} />
            <div style={{ height: 1, background: "#1a0a00", marginTop: 2, marginBottom: 4 }} />
            <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "Arial, sans-serif", fontSize: 13, color: "#2a1a00" }}>
              <span>{P.fecha}</span>
              <span>{P.edicion}</span>
            </div>
          </div>

          {/* Filete bajo cabecera */}
          <div style={{ position: "absolute", top: 182, left: 20, right: 20, height: 2, background: "#1a0a00" }} />

          {/* ── TITULAR — rebota al aterrizar ── */}
          <div style={{
            position: "absolute", top: 190, left: 20, right: 20,
            textAlign: "center",
            fontFamily: "Impact, 'Arial Black', serif",
            fontSize: Math.min(110, Math.floor(1480 / (P.titular.length * 0.49))), fontWeight: 900, color: "#1a0a00",
            whiteSpace: "nowrap",
            lineHeight: 0.88, letterSpacing: "-2px",
            transform: `scaleY(${titularBounce})`,
            transformOrigin: "top center",
            filter: "url(#inkBleed)",
          }}>
            {P.titular}
          </div>

          {/* Bajada en itálica — Oswald para datos */}
          <div style={{
            position: "absolute", top: 318, left: 20, right: 20,
            textAlign: "center",
            fontFamily: "Georgia, serif", fontSize: 23, fontStyle: "italic", color: "#2a1a00",
            opacity: colsVisible,
          }}>
            {P.bajada}
          </div>

          <div style={{ position: "absolute", top: 352, left: 20, right: 20, height: 1, background: "#1a0a00", opacity: 0.4 }} />

          {/* ── 3 COLUMNAS ── */}
          <div style={{ position: "absolute", top: 362, left: 20, right: 20, bottom: 20, display: "flex", gap: 18, opacity: colsVisible }}>

            {/* Col 1 — rects de texto simulado */}
            <div style={{ flex: 1, borderRight: "1px solid rgba(42,26,0,0.3)", paddingRight: 14, order: [1, 2, 1, 1, 3][D], display: D === 3 ? "none" : "block" }}>
              <div style={{ fontFamily: "Georgia, serif", fontSize: 14, color: "#2a1a00", lineHeight: 1.55, textAlign: "justify" }}>
                {P.col1}
              </div>
              {[90,80,88,75,82,70].map((w,i) => (
                <div key={i} style={{ height: 9, background: "#555", borderRadius: 1, marginTop: 7, width: `${w}%`, opacity: 0.22 }} />
              ))}
              {/* Aviso comercial con marco doble */}
              <div style={{ marginTop: 14, border: "2px solid #2a1a00", padding: 6 }}>
                <div style={{ border: "1px solid #2a1a00", padding: 5, textAlign: "center" }}>
                  <div style={{ fontFamily: "Arial, sans-serif", fontSize: 13, fontWeight: 700, color: "#1a0a00" }}>{P.aviso1}</div>
                  <div style={{ fontFamily: "Arial, sans-serif", fontSize: 11, color: "#555", fontStyle: "italic" }}>{P.aviso2}</div>
                </div>
              </div>
            </div>

            {/* Col 2 — foto en semitono + Ken Burns */}
            <div style={{ flex: [1.5, 1.6, 1.6, 2.1, 2.3][D], borderRight: "1px solid rgba(42,26,0,0.3)", paddingRight: 14, order: [2, 1, 3, 2, 1][D] }}>
              <div style={{ width: "100%", height: 330, overflow: "hidden", position: "relative", background: "#888" }}>
                <Img src={staticFile(P.foto)} style={{
                  position: "absolute", left: 0, top: 0, width: "100%", height: "100%",
                  objectFit: "cover", objectPosition: P.posFoto,
                  filter: "grayscale(1) contrast(1.35) brightness(1.05)",
                  transform: `scale(${photoKB}) translateX(${photoX}px)`,
                  transformOrigin: "50% 25%",
                }} />
                {/* Pattern de semitono: radialGradient al 50% */}
                <div style={{
                  position: "absolute", inset: 0,
                  backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.75) 1.8px, transparent 1.8px)",
                  backgroundSize: "5px 5px",
                  mixBlendMode: "multiply",
                  transform: `scale(${photoKB}) translateX(${photoX}px)`,
                  transformOrigin: "center center",
                }} />
                <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, background: "rgba(0,0,0,0.65)", padding: "3px 6px", fontFamily: "Arial, sans-serif", fontSize: 11, color: "#ddd", fontStyle: "italic" }}>
                  {P.pieFoto}
                </div>
              </div>
              {[88,80,85,70,76].map((w,i) => (
                <div key={i} style={{ height: 9, background: "#555", borderRadius: 1, marginTop: 7, width: `${w}%`, opacity: 0.22 }} />
              ))}
            </div>

            {/* Col 3 */}
            <div style={{ flex: 1, order: [3, 3, 2, 1, 2][D], display: D === 4 ? "none" : "block" }}>
              <div style={{ fontFamily: "Georgia, serif", fontSize: 14, color: "#2a1a00", lineHeight: 1.55, textAlign: "justify" }}>
                {P.col3}
              </div>
              {[85,78,88,70,80,74].map((w,i) => (
                <div key={i} style={{ height: 9, background: "#555", borderRadius: 1, marginTop: 7, width: `${w}%`, opacity: 0.22 }} />
              ))}
            </div>
          </div>

          {/* ── SELLO "EDICIÓN ESPECIAL" — remate frame ~100 ── */}
          {/* Polvillo */}
          {D === 0 && frame > 108 && [
            { x: 1180, y: 598 }, { x: 1230, y: 578 }, { x: 1150, y: 658 },
            { x: 1270, y: 618 }, { x: 1200, y: 678 }, { x: 1120, y: 608 },
          ].map((p, i) => (
            <div key={i} style={{
              position: "absolute",
              left: p.x + selloShake,
              top: p.y + interpolate(frame, [108, 150], [0, (i % 3 - 1) * 20], { extrapolateRight: "clamp" }),
              width: 5, height: 5, borderRadius: "50%",
              background: "#C4552E",
              opacity: polvillo * 0.5,
            }} />
          ))}

          {/* Sello rojo en multiply, textura de tinta, golpea desde escala 2.6 con sacudida */}
          <div style={{
            position: "absolute", ...[{right: 95, top: 560}, {right: 110, top: 660}, {left: 110, top: 640}, {left: 120, top: 560}, {right: 120, top: 540}][D],
            transform: `scale(${selloSpring}) rotate(-10deg) translateX(${selloShake}px)`,
            transformOrigin: "center center",
            opacity: selloOpacity,
            mixBlendMode: "multiply",
            filter: "url(#selloInk)",
          }}>
            <div style={{
              border: "5px solid #C4552E",
              borderRadius: 4,
              padding: "12px 20px",
              color: "#C4552E",
              fontFamily: "Impact, 'Arial Black', sans-serif",
              fontSize: 34, fontWeight: 900,
              letterSpacing: "4px",
              textAlign: "center",
              lineHeight: 1.1,
            }}>
              EDICIÓN<br />ESPECIAL
            </div>
          </div>

        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

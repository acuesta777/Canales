import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, random} from "remotion";
import {loadFont as loadPacifico} from "@remotion/google-fonts/Pacifico";
import {loadFont as loadMonoton} from "@remotion/google-fonts/Monoton";
import {loadFont as loadRighteous} from "@remotion/google-fonts/Righteous";

const pacifico = loadPacifico("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const monoton = loadMonoton("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
const righteous = loadRighteous("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;
export type Neon34Props = {titulo: string; nombre: string; vertical: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Neon34: React.FC<Neon34Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const boost = interpolate(frame, [84 * k, 90 * k, 104 * k], [1, 1.7, 1.15], clamp);
  const zumbido = 0.92 + Math.sin(frame * 1.3) * 0.04 + random("z" + frame) * 0.06;
  const prende = (desde: number, dur: number = 8) => (frame < desde ? 0 : frame < desde + dur ? (random(`p${desde}-${frame}`) > 0.45 ? 1 : 0.1) : zumbido * boost);
  const push = interpolate(frame, [0, D], [1, 1.07]);
  const lineas: string[] = [];
  P.titulo.split(" ").forEach((w) => { const u = lineas[lineas.length - 1]; if (u !== undefined && (u + " " + w).length <= 17) lineas[lineas.length - 1] = u + " " + w; else lineas.push(w); });
  const tubo = (color: string, on: number, visible: boolean = true): React.CSSProperties => ({
    opacity: visible ? 1 : 0,
    color: on > 0.3 ? "#fff6fb" : "#3a2b33", WebkitTextStroke: `4px ${on > 0.3 ? color : "#3a2b33"}`,
    textShadow: on > 0.3 ? `0 0 ${6 * on}px ${color}, 0 0 ${22 * on}px ${color}, 0 0 ${58 * on}px ${color}` : "none",
  });

  // Orden invertido: foto -> sello vertical -> nombre -> título -> fondo/marcos
  const totalTitulo = lineas.reduce((a, l) => a + l.length, 0);
  const stepT = 28 / Math.max(1, totalTitulo);
  const nombreStep = 18 / Math.max(1, P.nombre.length);
  const bgIn = interpolate(frame, [58, 76], [0, 1], clamp);
  const rainIn = interpolate(frame, [68, 80], [0, 1], clamp);
  const marco = prende(66, 10);
  const marcoVisible = frame >= 66;

  // foto enorme al centro y retrocede a su sitio
  const sp = frame >= 52 ? 1 : spring({frame: frame - 14, fps, durationInFrames: 34, config: {damping: 14}});
  const fotoScale = 1 + 0.6 * (1 - sp);
  const fotoDx = (1 - sp) * -450;
  const fotoDy = (1 - sp) * 40;

  const letrero = (
    <>
      <div style={{position: "absolute", left: 90, top: 150, width: 920, textAlign: "center", fontFamily: pacifico, fontSize: 118, lineHeight: 1.35}}>
        {(() => { let n = 0; return lineas.map((l, i) => <div key={i}>{l.split("").map((c, j) => { const d = 36 + n++ * stepT; return <span key={j} style={tubo("#ff2d8d", prende(d, 6), frame >= d)}>{c}</span>; })}</div>); })()}
      </div>
      <div style={{position: "absolute", left: 90, top: 660, width: 920, textAlign: "center", fontFamily: monoton, fontSize: Math.min(86, Math.floor(920 / (P.nombre.length * 0.95))), textTransform: "uppercase", whiteSpace: "nowrap", letterSpacing: 6}}>
        {P.nombre.split("").map((c, j) => { const d = 22 + j * nombreStep; return <span key={j} style={{...tubo("#22e0ff", j === 2 && frame % 37 > 24 && frame >= d + 8 ? 0 : prende(d, 6), frame >= d), WebkitTextStroke: "1px #22e0ff", whiteSpace: "pre"}}>{c}</span>; })}
      </div>
    </>
  );

  return (
    <AbsoluteFill style={{background: "#0b0709", overflow: "hidden"}}>
      <AbsoluteFill style={{transform: `scale(${push}) translateX(${Math.sin(frame / 50) * 10}px)`}}>
        <svg width={1920} height={1080} style={{position: "absolute", opacity: bgIn}}>
          <defs><pattern id="ladrillo" width={160} height={76} patternUnits="userSpaceOnUse"><rect width={160} height={76} fill="#120c0d" />
            {[[0, 0], [-80, 38], [80, 38]].map(([x, y], i) => <g key={i}><rect x={x + 3} y={y + 3} width={154} height={32} fill="#35191a" /><rect x={x + 3} y={y + 3} width={154} height={3} fill="#5a302c" /></g>)}</pattern>
            <radialGradient id="r"><stop offset="0" stopColor="#ff2d8d" stopOpacity={0.55} /><stop offset="1" stopColor="#ff2d8d" stopOpacity={0} /></radialGradient>
            <radialGradient id="c"><stop offset="0" stopColor="#22e0ff" stopOpacity={0.45} /><stop offset="1" stopColor="#22e0ff" stopOpacity={0} /></radialGradient></defs>
          <rect width={1920} height={900} fill="url(#ladrillo)" />
          <ellipse cx={550} cy={340} rx={720} ry={430} fill="url(#r)" style={{mixBlendMode: "screen"}} opacity={prende(62, 10)} />
          <ellipse cx={550} cy={730} rx={620} ry={220} fill="url(#c)" style={{mixBlendMode: "screen"}} opacity={prende(66, 10)} />
          <rect y={880} width={1920} height={200} fill="#08060a" />
        </svg>
        {letrero}
        <div style={{position: "absolute", inset: 0, transform: "scaleY(-1)", transformOrigin: "50% 880px", opacity: 0.3 * bgIn, filter: "blur(7px)", WebkitMaskImage: "linear-gradient(transparent 55%, #000)"}}>{letrero}</div>
        {/* retrato enmarcado en neón */}
        <div style={{position: "absolute", left: 1140, top: 180, width: 540, height: 640, border: `10px solid ${!marcoVisible ? "transparent" : marco > 0.3 ? "#ffd27a" : "#3a2b22"}`, borderRadius: 30, boxShadow: marcoVisible && marco > 0.3 ? "0 0 30px #ffb02e, 0 0 80px #ffb02e, inset 0 0 30px #ffb02e" : "none", padding: 22, boxSizing: "border-box", transform: `translate(${fotoDx}px, ${fotoDy}px) scale(${fotoScale})`}}>
          <div style={{width: "100%", height: "100%", borderRadius: 14, backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", filter: `brightness(${marcoVisible ? 0.25 + 0.75 * Math.min(1, marco) : 1}) contrast(1.1)`}} />
        </div>
        <div style={{position: "absolute", left: 1730, top: 190, width: 90, textAlign: "center", fontFamily: righteous, fontSize: 70, lineHeight: 1.08, transform: `scale(${1 + Math.max(0, spring({frame: frame - 84 * k, fps, config: {damping: 6}}) - 1) * 0.6})`}}>
          {P.vertical.split("").map((c, i) => { const d = 14 + i * 3; return <div key={i} style={{...tubo("#ffb02e", prende(d, 6), frame >= d), transform: `scale(${interpolate(frame, [d, d + 12], [3, 1], clamp)})`}}>{c}</div>; })}
        </div>
        <svg width={1920} height={1080} style={{position: "absolute", opacity: rainIn}}>
          {Array.from({length: 130}).map((_, i) => { const v = 22 + (i % 3) * 14, x = random("x" + i) * 1960, y = (random("y" + i) * 1080 + frame * v) % 1080; return <path key={i} d={`M${x} ${y}l-6 ${18 + (i % 3) * 12}`} stroke="#bcd8ff" strokeWidth={1 + (i % 3) * 0.6} opacity={0.22 + (i % 3) * 0.08} />; })}
          {Array.from({length: 14}).map((_, i) => { const t = (frame + i * 5) % 18; return <ellipse key={i} cx={random("s" + i + Math.floor((frame + i * 5) / 18)) * 1920} cy={930 + random("t" + i) * 130} rx={t * 2.4} ry={t * 0.6} fill="none" stroke="#bcd8ff" opacity={0.5 - t / 36} />; })}
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

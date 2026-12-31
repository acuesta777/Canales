import React from "react";
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadPlayfair} from "@remotion/google-fonts/PlayfairDisplay";
import {loadFont as loadSerif} from "@remotion/google-fonts/DMSerifDisplay";

const playfair = loadPlayfair("italic", {weights: ["700"], subsets: ["latin"]}).fontFamily;
const serif = loadSerif("normal", {weights: ["400"], subsets: ["latin"]}).fontFamily;

export type Noir35Props = {titulo: string; remate: string; sello: string; foto: string};
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Noir35: React.FC<Noir35Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const F0 = Math.round(130 * k); // parpadeo del foco
  const T0 = 42 * k; // inicio máquina de escribir

  // 1) foto: enorme en el centro y retrocede
  const popFoto = interpolate(frame, [0, 5], [0, 1], clamp);
  const rec = spring({frame: frame - 16 * k, fps, config: {damping: 18, stiffness: 90}});
  const fotoScale = 1 + (1 - rec) * 1.1;
  // 2) sello
  const sello = spring({frame: frame - 34 * k, fps, config: {damping: 9, stiffness: 220}});
  // 3) título letra por letra
  const n = P.titulo.length;
  const chars = Math.floor(interpolate(frame, [T0, T0 + Math.min(n * 1.5, 62 * k)], [0, n], clamp));
  const typed = P.titulo.slice(0, chars);
  const rest = P.titulo.slice(chars);
  const tituloOn = frame >= T0 ? 1 : 0;
  // 4) marcos, detective y fondo al final
  const boxFade = interpolate(frame, [106 * k, 122 * k], [0, 1], clamp);
  const det = spring({frame: frame - 108 * k, fps, config: {damping: 17, stiffness: 55}});
  const bgA = interpolate(frame, [112 * k, 136 * k], [0, 1], clamp);

  const push = interpolate(frame, [0, D], [1, 1.09], {easing: Easing.inOut(Easing.sin)});
  const barre = interpolate(frame, [0, D], [-260, 320]);
  const foco = frame < F0 ? 1 : frame < F0 + 12 ? (random("f" + frame) > 0.45 ? 1 : 0.2) : 1;
  const S0 = Math.round(136 * k);
  const sacude = frame >= S0 && frame < S0 + 10 ? Math.sin(frame * 4) * (S0 + 10 - frame) * 1.6 : 0;
  const flicker = 0.93 + random("b" + Math.floor(frame / 2)) * 0.12;

  const selloSize = Math.min(90, Math.floor(1560 / (Math.max(1, P.sello.length) * 0.72)));
  const remateSize = Math.min(36, Math.floor(480 / (Math.max(1, P.remate.length) * 0.52)));

  return (
    <AbsoluteFill style={{background: "#000", overflow: "hidden"}}>
      <AbsoluteFill style={{filter: `grayscale(1) contrast(1.3) brightness(${flicker})`, transform: `translate(${Math.sin(frame * 1.7) * 2 + sacude}px, ${Math.cos(frame * 2.3) * 1.5}px) scale(${push})`}}>
        <svg width={1920} height={1080} style={{position: "absolute", opacity: bgA}}>
          <defs>
            <filter id="yeso"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves={3} seed={5} /><feColorMatrix type="saturate" values="0" /></filter>
            <filter id="b"><feGaussianBlur stdDeviation={9} /></filter>
          </defs>
          <rect width={1920} height={1080} fill="#26262a" />
          <rect width={1920} height={1080} filter="url(#yeso)" opacity={0.16} />
          {/* ventana con ciudad y lluvia */}
          <g>
            <rect x={1180} y={110} width={620} height={640} fill="#101116" />
            {Array.from({length: 9}).map((_, i) => { const h = 180 + random("e" + i) * 330; return (
              <g key={i}><rect x={1180 + i * 69} y={750 - h} width={66} height={h} fill="#050506" />
                {Array.from({length: 14}).map((__, j) => random(`v${i}-${j}`) > 0.68 && <rect key={j} x={1188 + i * 69 + (j % 3) * 19} y={750 - h + 16 + Math.floor(j / 3) * 34} width={10} height={14} fill="#e8e8e8" />)}</g>); })}
            <rect x={1540} y={300} width={180} height={66} fill="none" stroke="#fff" strokeWidth={5} opacity={Math.floor(frame / 11) % 3 ? 0.9 : 0.15} />
            {Array.from({length: 90}).map((_, i) => { const x = 1180 + random("lx" + i) * 620, y = 110 + ((random("ly" + i) * 640 + frame * 34) % 600); return <path key={i} d={`M${x} ${y} l -9 36`} stroke="#cfd3d8" strokeWidth={1.6} opacity={0.5} />; })}
            <path d="M1180 110h620v640h-620z M1490 110v640 M1180 430h620" fill="none" stroke="#3b3b40" strokeWidth={22} />
          </g>
          {/* franjas de persiana que barren la pared */}
          <g style={{mixBlendMode: "screen"}} filter="url(#b)" opacity={0.42} transform={`translate(${barre} 0) skewX(-18)`}>
            {Array.from({length: 11}).map((_, i) => <rect key={i} x={250} y={90 + i * 74} width={760} height={34} fill="#dcdcdc" />)}
          </g>
        </svg>
        {/* detective en silueta */}
        <svg width={1920} height={1080} style={{position: "absolute", opacity: interpolate(det, [0, 0.3], [0, 1], clamp), transform: `translateX(${(1 - det) * -700}px)`}}>
          <defs>
            <filter id="humo" x="-100%" y="-100%" width="300%" height="300%"><feTurbulence type="fractalNoise" baseFrequency="0.02" numOctaves={3} seed={Math.floor(frame / 3)} result="t" /><feDisplacementMap in="SourceGraphic" in2="t" scale={60} /><feGaussianBlur stdDeviation={9} /></filter>
          </defs>
          <path d="M40 1080 C60 780 140 690 250 660 L232 560 C150 548 140 512 226 500 C236 400 290 372 350 380 C420 388 452 430 448 498 C540 505 540 548 440 560 L424 648 C540 690 610 800 630 1080 Z" fill="#050505" stroke="#b9b9b9" strokeWidth={4} strokeOpacity={0.7} />
          <path d="M250 660 L330 800 L424 648" fill="none" stroke="#777" strokeWidth={5} />
          <circle cx={452} cy={598} r={7} fill="#fff" opacity={0.6 + 0.4 * Math.sin(frame / 3)} />
          <g filter="url(#humo)" fill="#c9c9c9">{Array.from({length: 9}).map((_, i) => { const t = (frame * 1.6 + i * 22) % 200; return <circle key={i} cx={460 + Math.sin(t / 26 + i) * 30} cy={590 - t * 2.3} r={8 + t / 7} opacity={Math.max(0, 0.34 - t / 620)} />; })}</g>
        </svg>
        {/* intertítulo de cine mudo: se escribe letra por letra; el marco llega al final */}
        <div style={{position: "absolute", left: "50%", top: 56, transform: "translateX(-50%) scale(0.62)", transformOrigin: "50% 0", width: 1180, boxSizing: "content-box", padding: "56px 70px", background: `rgba(11,11,11,${boxFade})`, border: `6px double rgba(233,233,233,${boxFade})`, outline: `3px solid rgba(233,233,233,${boxFade})`, outlineOffset: 12, textAlign: "center", color: "#f1f1f1", fontFamily: playfair, fontStyle: "italic", fontWeight: 700, fontSize: P.titulo.length > 28 ? 74 : 98, lineHeight: 1.15, overflowWrap: "break-word", opacity: tituloOn}}>
          <div style={{fontSize: 36, letterSpacing: 18}}>◆ ◆ ◆</div>
          <span>{typed}</span><span style={{opacity: 0}}>{rest}</span>
        </div>
      </AbsoluteFill>

      {/* foto y sello: primero en escena */}
      <AbsoluteFill style={{filter: "grayscale(1) contrast(1.25)", transform: `translate(${sacude}px, ${sacude * 0.5}px)`}}>
        <AbsoluteFill style={{opacity: bgA}}>
          <AbsoluteFill style={{background: `radial-gradient(circle at 960px 540px, transparent 300px, rgba(0,0,0,${0.75 + 0.2 * foco}) 620px)`}} />
          <AbsoluteFill style={{background: "#000", opacity: 0.85 * (1 - foco)}} />
        </AbsoluteFill>
        <div style={{position: "absolute", left: 680, top: 250, width: 560, height: 520, background: "#f0f0f0", padding: "18px 18px 80px", boxSizing: "border-box", transform: `rotate(-3deg) scale(${fotoScale})`, boxShadow: "0 40px 80px #000", opacity: foco * popFoto}}>
          <Img src={staticFile(P.foto)} style={{width: "100%", height: "100%", objectFit: "cover", objectPosition: "50% 15%"}} />
          <div style={{position: "absolute", left: 24, right: 24, bottom: 20, textAlign: "center", fontFamily: serif, fontSize: remateSize, color: "#111", whiteSpace: "nowrap"}}>{P.remate}</div>
        </div>
        <div style={{position: "absolute", left: 0, right: 0, top: 830, textAlign: "center", opacity: frame < 34 * k ? 0 : 1, transform: `scale(${2 - sello}) rotate(-4deg)`}}>
          <span style={{display: "inline-block", border: "9px solid #fff", padding: "6px 44px", fontFamily: serif, fontSize: selloSize, color: "#fff", textTransform: "uppercase", background: "#000a", whiteSpace: "nowrap"}}>{P.sello}</span>
        </div>
      </AbsoluteFill>
      <svg width={1920} height={1080} style={{position: "absolute", mixBlendMode: "overlay", opacity: 0.55}}>
        <filter id="grano"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves={2} seed={frame} /><feColorMatrix type="saturate" values="0" /></filter>
        <rect width={1920} height={1080} filter="url(#grano)" />
      </svg>
      <svg width={1920} height={1080} style={{position: "absolute"}}>
        {[0, 1, 2].map((i) => random(`s${frame}-${i}`) > 0.55 && <rect key={i} x={random(`sx${frame}-${i}`) * 1920} y={0} width={1.5} height={1080} fill="#fff" opacity={0.3} />)}
        {Array.from({length: 12}).map((_, i) => <circle key={i} cx={random(`m${frame}-${i}`) * 1920} cy={random(`n${frame}-${i}`) * 1080} r={1 + random(`o${i}`) * 3} fill="#fff" opacity={0.45} />)}
      </svg>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 45%, #000 100%)", opacity: bgA}} />
    </AbsoluteFill>
  );
};

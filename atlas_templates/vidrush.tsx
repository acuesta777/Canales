// Collage de archivo, año gigante y etiqueta de color (estilos tomados como referencia de VidRush)
import React from "react";
import {AbsoluteFill, Easing, Img, OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {loadFont as mont} from "@remotion/google-fonts/Montserrat";
import {loadFont as oswald} from "@remotion/google-fonts/Oswald";

const M = mont("normal", {weights: ["900"]}).fontFamily;
const O = oswald("normal", {weights: ["500", "700"]}).fontFamily;
const cubre: React.CSSProperties = {width: "100%", height: "100%", objectFit: "cover"};
const ease = {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic)} as const;

// video: clip de YouTube; si no hay, la foto del personaje
const Fondo: React.FC<{video: string; style: React.CSSProperties}> = ({video, style}) => {
  const f = useCurrentFrame();
  return video.endsWith(".mp4") ? <OffthreadVideo muted src={staticFile(video)} style={style} /> : <Img src={staticFile(video)} style={{...style, objectPosition: "50% 20%", scale: String(1.02 + f * 0.0006)}} />;   // la foto se acerca despacio
};

const Afiche: React.FC<{foto: string; arriba: string; grande: string; abajo: string; color: string; tinta: string}> = (p) => (
  <div style={{width: 340, height: 760, background: p.color, color: p.tinta, fontFamily: O, textAlign: "center", boxShadow: "0 30px 60px #0009", display: "flex", flexDirection: "column", padding: 18, boxSizing: "border-box"}}>
    <div style={{fontSize: 36, fontWeight: 700, letterSpacing: 2}}>{p.arriba}</div>
    <div style={{fontSize: Math.min(92, 560 / Math.max(p.grande.length, 1)), fontWeight: 700, lineHeight: 1.05}}>{p.grande}</div>
    <div style={{flex: 1, margin: "10px 0", overflow: "hidden"}}><Img src={staticFile(p.foto)} style={{...cubre, filter: "grayscale(1) contrast(1.15)"}} /></div>
    <div style={{fontSize: 30, fontWeight: 500}}>{p.abajo}</div>
  </div>
);

const Collage: React.FC<{video: string; izq?: any; der?: any; fondo?: string}> = ({video, izq, der, fondo = "#7c1f24"}) => {
  // el marco ocupa el sitio del afiche que falte
  const marcoIzq = izq ? 480 : 140;
  const marcoAncho = 1920 - marcoIzq - (der ? 480 : 140);
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entra = (d: number) => spring({frame: f - d, fps, config: {damping: 16}});
  return (
    <AbsoluteFill style={{backgroundColor: fondo, backgroundImage: "linear-gradient(#ffffff22 2px, transparent 2px), linear-gradient(90deg, #ffffff22 2px, transparent 2px)", backgroundSize: "70px 70px"}}>
      <AbsoluteFill style={{scale: String(interpolate(f, [0, 135], [1, 1.06]))}}>
        {izq && <div style={{position: "absolute", left: 90, top: 160, translate: `${(1 - entra(8)) * -600}px 0`, rotate: "-2deg"}}>
          <Afiche {...izq} color="#e8b62c" tinta="#7c1f24" />
        </div>}
        {der && <div style={{position: "absolute", right: 90, top: 160, translate: `${(1 - entra(14)) * 600}px 0`, rotate: "2deg"}}>
          <Afiche {...der} color="#ece6d6" tinta="#c2233a" />
        </div>}
        <div style={{position: "absolute", left: marcoIzq, top: 90, width: marcoAncho, height: 900, background: "#111", padding: 20, boxSizing: "border-box", boxShadow: "0 40px 90px #000c", translate: `0 ${(1 - entra(0)) * 1000}px`}}>
          <Fondo video={video} style={{...cubre, filter: "sepia(.55) contrast(1.1)"}} />
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// Seis formas de armar la cifra: 0 letras que suben · 1 contador · 2 caída con rebote · 3 billetes · 4 marcador · 5 cheque
const Anio: React.FC<{video: string; anio: string; unidad?: string; forma?: number}> = ({video, anio, unidad, forma = 0}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const tam = Math.min(380, 2400 / anio.length);
  const letras = anio.split("");
  const sep = anio.match(/^\d{1,3}([.,])\d{3}/)?.[1] ?? "";
  const entero = /^(\d+|\d{1,3}([.,]\d{3})+)$/.test(anio) ? Number(anio.replace(/[.,]/g, "")) : null;
  const desde = entero !== null && !unidad && entero > 1800 && entero < 2100 ? entero - 30 : 0;   // un año no cuenta desde cero
  const cuenta = entero === null ? anio : String(Math.round(interpolate(f, [0, 34], [desde, entero], ease))).replace(/\B(?=(\d{3})+(?!\d))/g, sep);
  const caja = (hijos: React.ReactNode, color = "#fff") => (
    <AbsoluteFill style={{justifyContent: "center", alignItems: "center", flexDirection: "row", fontFamily: M, fontSize: tam, whiteSpace: "pre", color, textShadow: "0 12px 50px #000a"}}>{hijos}</AbsoluteFill>
  );
  const etiqueta = (top: number, color = "#ffd24a") => unidad ? <div style={{position: "absolute", top, width: "100%", textAlign: "center", fontFamily: M, fontSize: Math.min(110, 1650 / (unidad.length * 0.85)), letterSpacing: 14, color, textShadow: "0 8px 30px #000c", opacity: interpolate(f, [18, 30], [0, 1], ease)}}>{unidad}</div> : null;
  let cuerpo: React.ReactNode;
  if (forma === 1) {
    cuerpo = <>{caja(<span style={{fontVariantNumeric: "tabular-nums"}}>{cuenta}</span>)}
      <div style={{position: "absolute", left: 560, top: 730, height: 16, borderRadius: 8, background: "#ffd24a", width: interpolate(f, [0, 34], [0, 800], ease)}} />{etiqueta(780)}</>;
  } else if (forma === 2) {
    cuerpo = <>{caja(letras.map((c, i) => { const s = spring({frame: f - i * 5, fps, config: {damping: 8, mass: 0.9}});
      return <span key={i} style={{display: "inline-block", translate: `0 ${(1 - s) * -800}px`, rotate: `${(1 - s) * (i % 2 ? 25 : -25)}deg`, opacity: f >= i * 5 ? 1 : 0}}>{c}</span>; }))}{etiqueta(760)}</>;
  } else if (forma === 3) {
    cuerpo = <>{Array.from({length: 22}).map((_, i) => { const x = (i * 397) % 1900; const y = ((i * 233 + f * (9 + (i % 5) * 2)) % 1400) - 200;
      return <div key={i} style={{position: "absolute", left: x, top: y, width: 190, height: 90, borderRadius: 10, background: "#c9b27a", border: "8px solid #e6d6a8", rotate: `${(i * 47 + f * 3) % 360}deg`, fontFamily: M, fontSize: 52, color: "#2f6b52", textAlign: "center", lineHeight: "74px"}}>$</div>; })}
      {caja(<span style={{display: "inline-block", scale: String(spring({frame: f - 6, fps, config: {damping: 11}}))}}>{anio}</span>)}{etiqueta(760)}</>;
  } else if (forma === 4) {
    const t = Math.min(300, 1600 / letras.length);
    cuerpo = <><AbsoluteFill style={{justifyContent: "center", alignItems: "center", flexDirection: "row", gap: 14, fontFamily: O, fontWeight: 700}}>
      {letras.map((c, i) => { const listo = f > 10 + i * 6; const g = interpolate(f, [i * 6, 10 + i * 6], [90, 0], ease);
        return c === " " ? <div key={i} style={{width: 30}} /> : <div key={i} style={{width: t * 0.8, height: t * 1.25, background: "linear-gradient(#22262e 49%, #000 49%, #000 51%, #1a1d24 51%)", borderRadius: 18, color: "#ffd24a", fontSize: t, textAlign: "center", lineHeight: `${t * 1.22}px`, transform: `perspective(900px) rotateX(${g}deg)`, boxShadow: "0 20px 40px #0009"}}>{listo || !/\d/.test(c) ? c : String((f + i * 3) % 10)}</div>; })}
    </AbsoluteFill>{etiqueta(800)}</>;
  } else if (forma === 5) {
    const s = spring({frame: f, fps, config: {damping: 13}});
    cuerpo = <AbsoluteFill style={{justifyContent: "center", alignItems: "center"}}>
      <div style={{width: 1500, height: 660, background: "#f4efdc", border: "18px double #b08a3c", borderRadius: 20, translate: `0 ${(1 - s) * 900}px`, rotate: `${-4 + s * 2}deg`, boxShadow: "0 40px 90px #000a", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", fontFamily: M, color: "#1f3b2d"}}>
        <div style={{fontSize: Math.min(300, 1900 / anio.length), lineHeight: 1.1, clipPath: `inset(0 ${interpolate(f, [12, 34], [100, 0], ease)}% 0 0)`}}>{anio}</div>
        <div style={{width: 1200, height: 6, background: "#1f3b2d", opacity: 0.4}} />
        {unidad ? <div style={{fontSize: Math.min(92, 1250 / (unidad.length * 0.85)), letterSpacing: 10, marginTop: 24, opacity: interpolate(f, [30, 40], [0, 1], ease)}}>{unidad}</div> : null}
      </div></AbsoluteFill>;
  } else {
    cuerpo = <>{caja(letras.map((c, i) => <span key={i} style={{opacity: interpolate(f, [i * 3, i * 3 + 8], [0, 1], ease), translate: `0 ${interpolate(f, [i * 3, i * 3 + 14], [90, 0], ease)}px`}}>{c}</span>))}{etiqueta(760)}</>;
  }
  return (
    <AbsoluteFill style={{background: "#000", overflow: "hidden"}}>
      <Fondo video={video} style={{...cubre, scale: String(interpolate(f, [0, 105], [1.02, 1.12])), filter: "grayscale(.5) brightness(.32)"}} />
      {cuerpo}
    </AbsoluteFill>
  );
};

const Etiqueta: React.FC<{video: string; texto: string; color: string}> = ({video, texto, color}) => {
  const f = useCurrentFrame();
  const orden = texto.split("").map((_, i) => (i * 7) % texto.length); // letras aparecen desordenadas
  return (
    <AbsoluteFill style={{background: "#000"}}>
      <Fondo video={video} style={cubre} />
      <div style={{position: "absolute", bottom: 110, width: "100%", display: "flex", justifyContent: "center"}}>
        <div style={{background: color, borderRadius: 18, padding: "18px 44px", fontFamily: O, fontWeight: 700, fontSize: Math.min(88, 3000 / texto.length), color: "#fff", whiteSpace: "pre", boxShadow: "0 18px 40px #0008", scale: String(interpolate(f, [0, 10], [0.6, 1], ease)), opacity: interpolate(f, [0, 6], [0, 1], ease)}}>
          {texto.split("").map((c, i) => <span key={i} style={{opacity: f > 6 + orden[i] ? 1 : 0}}>{c}</span>)}
        </div>
      </div>
    </AbsoluteFill>
  );
};


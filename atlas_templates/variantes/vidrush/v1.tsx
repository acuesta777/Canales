// Collage de archivo, año gigante y etiqueta de color (estilos tomados como referencia de VidRush)
import React from "react";
import {AbsoluteFill, Easing, Img, OffthreadVideo, Sequence, interpolate, interpolateColors, spring, staticFile, useCurrentFrame, useVideoConfig} from "remotion";
import {loadFont as mont} from "@remotion/google-fonts/Montserrat";
import {loadFont as oswald} from "@remotion/google-fonts/Oswald";

const M = mont("normal", {weights: ["900"]}).fontFamily;
const O = oswald("normal", {weights: ["500", "700"]}).fontFamily;
const cubre: React.CSSProperties = {width: "100%", height: "100%", objectFit: "cover"};
const ease = {extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: Easing.out(Easing.cubic)} as const;

// máquina de escribir: el resto del texto queda invisible para que el diseño no se mueva
const Tipo: React.FC<{t: string; n: number}> = ({t, n}) => {
  const k = Math.max(0, Math.min(t.length, Math.floor(n)));
  return <>{t.slice(0, k)}<span style={{opacity: 0}}>{t.slice(k)}</span></>;
};

// video: clip de YouTube; si no hay, la foto del personaje
const Fondo: React.FC<{video: string; style: React.CSSProperties}> = ({video, style}) => {
  const f = useCurrentFrame();
  return video.endsWith(".mp4") ? <OffthreadVideo muted src={staticFile(video)} style={style} /> : <Img src={staticFile(video)} style={{...style, objectPosition: "50% 20%", scale: String(1.02 + f * 0.0006)}} />;   // la foto se acerca despacio
};

const Afiche: React.FC<{foto: string; arriba: string; grande: string; abajo: string; color: string; tinta: string}> = (p) => {
  const f = useCurrentFrame();   // relativo al Sequence: 0 = cuando entra el afiche
  const k = Math.max(0, f - 6) * 0.9;
  const nA = Math.min(p.arriba.length, k);
  const nG = Math.min(p.grande.length, Math.max(0, k - p.arriba.length));
  const nB = Math.max(0, k - p.arriba.length - p.grande.length);
  return (
    <div style={{width: 340, height: 760, background: p.color, color: p.tinta, fontFamily: O, textAlign: "center", boxShadow: "0 30px 60px #0009", display: "flex", flexDirection: "column", padding: 18, boxSizing: "border-box"}}>
      <div style={{fontSize: Math.min(36, 560 / Math.max(p.arriba.length, 1)), fontWeight: 700, letterSpacing: 2}}><Tipo t={p.arriba} n={nA} /></div>
      <div style={{fontSize: Math.min(92, 560 / Math.max(p.grande.length, 1)), fontWeight: 700, lineHeight: 1.05}}><Tipo t={p.grande} n={nG} /></div>
      <div style={{flex: 1, margin: "10px 0", overflow: "hidden"}}><Img src={staticFile(p.foto)} style={{...cubre, filter: "grayscale(1) contrast(1.15)"}} /></div>
      <div style={{fontSize: Math.min(30, 520 / Math.max(p.abajo.length, 1)), fontWeight: 500}}><Tipo t={p.abajo} n={nB} /></div>
    </div>
  );
};

const Collage: React.FC<{video: string; izq?: any; der?: any; fondo?: string}> = ({video, izq, der, fondo = "#7c1f24"}) => {
  // el marco ocupa el sitio del afiche que falte
  const marcoIzq = izq ? 480 : 140;
  const marcoAncho = 1920 - marcoIzq - (der ? 480 : 140);
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  // orden invertido: afiche derecho, afiche izquierdo, marco con el video y por último el fondo
  let t = 0;
  const tD = t; if (der) t += 30;
  const tI = t; if (izq) t += 30;
  const tM = t;
  const retro = (d: number) => spring({frame: f - d - 10, fps, config: {damping: 16}});
  const rD = retro(tD), rI = retro(tI), rM = retro(tM);
  const cx = marcoIzq + marcoAncho / 2;
  return (
    <AbsoluteFill style={{backgroundColor: "#000"}}>
      <AbsoluteFill style={{backgroundColor: fondo, backgroundImage: "linear-gradient(#ffffff22 2px, transparent 2px), linear-gradient(90deg, #ffffff22 2px, transparent 2px)", backgroundSize: "70px 70px", opacity: interpolate(f, [tM + 14, tM + 34], [0, 1], ease)}} />
      <AbsoluteFill style={{scale: String(interpolate(f, [0, 135], [1, 1.06]))}}>
        {izq && <div style={{position: "absolute", left: 90, top: 160, opacity: f >= tI ? 1 : 0, translate: `${(1 - rI) * 700}px 0`, rotate: `${-2 + (1 - rI) * -6}deg`, scale: String(1 + (1 - rI) * 0.38)}}>
          <Sequence from={tI} layout="none"><Afiche {...izq} color="#e8b62c" tinta="#7c1f24" /></Sequence>
        </div>}
        {der && <div style={{position: "absolute", right: 90, top: 160, opacity: f >= tD ? 1 : 0, translate: `${(1 - rD) * -700}px 0`, rotate: `${2 + (1 - rD) * 6}deg`, scale: String(1 + (1 - rD) * 0.38)}}>
          <Sequence from={tD} layout="none"><Afiche {...der} color="#ece6d6" tinta="#c2233a" /></Sequence>
        </div>}
        <div style={{position: "absolute", left: marcoIzq, top: 90, width: marcoAncho, height: 900, background: "#111", padding: 20, boxSizing: "border-box", boxShadow: "0 40px 90px #000c", opacity: f >= tM ? 1 : 0, translate: `${(960 - cx) * (1 - rM)}px 0`, scale: String(1 + (1 - rM) * 0.18)}}>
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
  // la etiqueta (remate) va primero; la cifra empieza cuando ella ya retrocedió; el video de fondo entra al final
  const nU = unidad ? unidad.length : 0;
  const tC = unidad ? Math.round(nU * 1.3) + 22 : 0;
  const tF = tC + 26;
  const g0 = f - tC;
  const cuenta = entero === null ? anio : String(Math.round(interpolate(f, [tC, tC + 34], [desde, entero], ease))).replace(/\B(?=(\d{3})+(?!\d))/g, sep);
  const caja = (hijos: React.ReactNode, color = "#fff") => (
    <AbsoluteFill style={{justifyContent: "center", alignItems: "center", flexDirection: "row", fontFamily: M, fontSize: tam, whiteSpace: "pre", color, textShadow: "0 12px 50px #000a"}}>{hijos}</AbsoluteFill>
  );
  const etiqueta = (top: number, color = "#ffd24a") => {
    if (!unidad) return null;
    const sz = Math.max(30, Math.min(110, (1728 / unidad.length - 14) / 0.8));
    const r = spring({frame: f - Math.round(nU * 1.3) - 4, fps, config: {damping: 16}});
    return <div style={{position: "absolute", top, width: "100%", textAlign: "center", fontFamily: M, fontSize: sz, letterSpacing: 14, color, textShadow: "0 8px 30px #000c", whiteSpace: "pre", translate: `0 ${(1 - r) * (540 - top - sz * 0.6)}px`, scale: String(1 + (1 - r) * 0.35)}}><Tipo t={unidad} n={f / 1.3} /></div>;
  };
  let cuerpo: React.ReactNode;
  if (forma === 1) {
    cuerpo = <>{caja(<span style={{fontVariantNumeric: "tabular-nums", opacity: f >= tC ? 1 : 0}}>{entero === null ? <Tipo t={anio} n={g0 / 3} /> : cuenta}</span>)}
      <div style={{position: "absolute", left: 560, top: 730, height: 16, borderRadius: 8, background: "#ffd24a", width: interpolate(f, [tC + 6, tC + 40], [0, 800], ease)}} />{etiqueta(780)}</>;
  } else if (forma === 2) {
    cuerpo = <>{caja(letras.map((c, i) => { const s = spring({frame: f - tC - i * 5, fps, config: {damping: 8, mass: 0.9}});
      return <span key={i} style={{display: "inline-block", translate: `0 ${(1 - s) * -800}px`, rotate: `${(1 - s) * (i % 2 ? 25 : -25)}deg`, opacity: f >= tC + i * 5 ? 1 : 0}}>{c}</span>; }))}{etiqueta(760)}</>;
  } else if (forma === 3) {
    const op = interpolate(f, [tC + 16, tC + 36], [0, 1], ease);
    cuerpo = <>{Array.from({length: 22}).map((_, i) => { const x = (i * 397) % 1900; const y = ((i * 233 + f * (9 + (i % 5) * 2)) % 1400) - 200;
      return <div key={i} style={{position: "absolute", left: x, top: y, opacity: op, width: 190, height: 90, borderRadius: 10, background: "#c9b27a", border: "8px solid #e6d6a8", rotate: `${(i * 47 + f * 3) % 360}deg`, fontFamily: M, fontSize: 52, color: "#2f6b52", textAlign: "center", lineHeight: "74px"}}>$</div>; })}
      {caja(<span><Tipo t={anio} n={g0 / 3} /></span>)}{etiqueta(760)}</>;
  } else if (forma === 4) {
    const t = Math.min(300, 1600 / letras.length);
    cuerpo = <><AbsoluteFill style={{justifyContent: "center", alignItems: "center", flexDirection: "row", gap: 14, fontFamily: O, fontWeight: 700}}>
      {letras.map((c, i) => { const listo = g0 > 10 + i * 6; const g = interpolate(g0, [i * 6, 10 + i * 6], [90, 0], ease);
        return c === " " ? <div key={i} style={{width: 30}} /> : <div key={i} style={{opacity: g0 >= i * 6 ? 1 : 0, width: t * 0.8, height: t * 1.25, background: "linear-gradient(#22262e 49%, #000 49%, #000 51%, #1a1d24 51%)", borderRadius: 18, color: "#ffd24a", fontSize: t, textAlign: "center", lineHeight: `${t * 1.22}px`, transform: `perspective(900px) rotateX(${g}deg)`, boxShadow: "0 20px 40px #0009"}}>{listo || !/\d/.test(c) ? c : String((f + i * 3) % 10)}</div>; })}
    </AbsoluteFill>{etiqueta(800)}</>;
  } else if (forma === 5) {
    const s = spring({frame: f - tC, fps, config: {damping: 13}});
    const g = interpolate(f, [0, 14], [0, 1], ease);      // el papel entra primero: letras oscuras sobre negro no se leen
    const szU = unidad ? Math.max(30, Math.min(92, (1300 / unidad.length - 10) / 0.8)) : 92;
    cuerpo = <AbsoluteFill style={{justifyContent: "center", alignItems: "center"}}>
      <div style={{width: 1500, height: 660, background: interpolateColors(g, [0, 1], ["rgba(244,239,220,0)", "#f4efdc"]), border: "18px double", borderColor: interpolateColors(g, [0, 1], ["rgba(91,140,110,0)", "#b08a3c"]), borderRadius: 20, rotate: `${-2 + (1 - s) * -3}deg`, scale: String(1 + (1 - s) * 0.15), boxShadow: `0 40px 90px ${interpolateColors(g, [0, 1], ["rgba(0,0,0,0)", "#000a"])}`, display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", fontFamily: M, color: "#1f3b2d"}}>
        <div style={{fontSize: Math.min(300, 1900 / anio.length), lineHeight: 1.1, whiteSpace: "pre", color: f < tC ? "transparent" : "#1f3b2d"}}><Tipo t={anio} n={g0 / 2.2} /></div>
        <div style={{width: 1200, height: 6, background: "#1f3b2d", opacity: 0.4 * g}} />
        {unidad ? <div style={{fontSize: szU, letterSpacing: 10, marginTop: 24, whiteSpace: "pre"}}><Tipo t={unidad} n={f / 1.3} /></div> : null}
      </div></AbsoluteFill>;
  } else {
    cuerpo = <>{caja(letras.map((c, i) => <span key={i} style={{opacity: f >= tC + i * 3 ? 1 : 0}}>{c}</span>))}{etiqueta(760)}</>;
  }
  return (
    <AbsoluteFill style={{background: "#000", overflow: "hidden"}}>
      <Fondo video={video} style={{...cubre, scale: String(interpolate(f, [0, 105], [1.02, 1.12])), filter: "grayscale(.5) brightness(.32)", opacity: interpolate(f, [tF, tF + 18], [0, 1], ease)}} />
      {cuerpo}
    </AbsoluteFill>
  );
};

const Etiqueta: React.FC<{video: string; texto: string; color: string}> = ({video, texto, color}) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  const n = Math.max(texto.length, 1);
  const per = Math.min(1.5, 30 / n);
  const tt = 2 + n * per;   // termina de escribirse y retrocede
  const r = spring({frame: f - tt, fps, config: {damping: 16}});
  const g = interpolate(f, [tt + 8, tt + 22], [0, 1], ease);
  return (
    <AbsoluteFill style={{background: "#000"}}>
      <Fondo video={video} style={{...cubre, opacity: interpolate(f, [tt + 16, tt + 34], [0, 1], ease)}} />
      <div style={{position: "absolute", bottom: 110, width: "100%", display: "flex", justifyContent: "center"}}>
        <div style={{position: "relative", padding: "18px 44px", fontFamily: O, fontWeight: 700, fontSize: Math.min(88, 3000 / n), color: "#fff", whiteSpace: "pre", translate: `0 ${(1 - r) * -360}px`, scale: String(1 + (1 - r) * 0.5)}}>
          <div style={{position: "absolute", inset: 0, background: color, borderRadius: 18, boxShadow: "0 18px 40px #0008", opacity: g}} />
          <span style={{position: "relative"}}><Tipo t={texto} n={(f - 2) / per} /></span>
        </div>
      </div>
    </AbsoluteFill>
  );
};

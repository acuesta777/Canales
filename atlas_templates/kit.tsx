// Kit visual por video: fondos en bucle + marcos con ventana transparente. Lo usa kit_video.py.
import React from "react";
import {AbsoluteFill, random, useCurrentFrame} from "remotion";

export type Paleta = {fondo: string; papel: string; acento: string; tinta: string};
type V = {x: number; y: number; w: number; h: number};
const xs = (n: number) => Array.from({length: n}, (_, i) => i);
const GORDA = "'Arial Black', sans-serif";
const MANO = "'Marker Felt', 'Bradley Hand', cursive";

export const Fondo: React.FC<{tipo: string; paleta: Paleta; palabras: string[]}> = ({tipo, paleta, palabras}) => {
  const f = useCurrentFrame();
  const t = (f / 150) * Math.PI * 2; // todo se repite cada 150 cuadros
  const {fondo: c, papel, acento: a, tinta} = paleta;
  const r = (k: string) => random(`${tipo}-${k}`);
  let h: React.ReactNode = null;
  if (tipo === "cuadricula")
    h = <><rect width={1920} height={1080} fill="#0c0d10" />{xs(26).map((i) => <line key={"v" + i} x1={i * 80 + (f % 80 === f ? (f / 150) * 80 : 0)} x2={i * 80 + (f / 150) * 80} y1={0} y2={1080} stroke={a} opacity={0.22} strokeWidth={2} />)}
      {xs(15).map((i) => <line key={"h" + i} y1={i * 80 + (f / 150) * 80} y2={i * 80 + (f / 150) * 80} x1={0} x2={1920} stroke={a} opacity={0.22} strokeWidth={2} />)}</>;
  else if (tipo === "foquitos")
    h = <><rect width={1920} height={1080} fill={c} />{xs(3).map((s) => <path key={s} d={`M-20 ${90 + s * 420} Q 960 ${230 + s * 420} 1940 ${70 + s * 420}`} stroke="#000" strokeWidth={4} fill="none" opacity={0.6} />)}
      {xs(3).flatMap((s) => xs(17).map((i) => { const x = i * 120 + 20, u = x / 1920, y = (90 + s * 420) * (1 - u) ** 2 + 2 * u * (1 - u) * (230 + s * 420) + u * u * (70 + s * 420) + 24;
        const on = 0.25 + 0.75 * Math.max(0, Math.sin(t * 3 + r(`b${s}-${i}`) * 7));
        return <g key={`${s}-${i}`}><circle cx={x} cy={y} r={46} fill="#ffc933" opacity={on * 0.25} /><circle cx={x} cy={y} r={15} fill="#ffe08a" opacity={on} /></g>; }))}</>;
  else if (tipo === "madera")
    h = <><rect width={1920} height={1080} fill="#6b4a2f" />{xs(8).map((i) => <g key={i}><rect x={0} y={i * 135} width={1920} height={133} fill={i % 2 ? "#7a5536" : "#684529"} />
      {xs(5).map((j) => <path key={j} d={`M0 ${i * 135 + 18 + j * 24} C 500 ${i * 135 + r(`m${i}${j}`) * 120}, 1400 ${i * 135 + r(`n${i}${j}`) * 120}, 1920 ${i * 135 + 18 + j * 24}`} stroke="#3d2716" strokeWidth={2} fill="none" opacity={0.35} />)}</g>)}</>;
  else if (tipo === "espiral")
    h = <><rect width={1920} height={1080} fill={c} /><g transform={`rotate(${(f / 150) * 30} 960 540)`}>{xs(24).map((i) => <path key={i} d="M960 540 L1150 -900 L770 -900 Z" fill={i % 2 ? a : "#000"} opacity={0.14} transform={`rotate(${i * 30} 960 540)`} />)}</g></>;
  else if (tipo === "carteles")
    h = <><rect width={1920} height={1080} fill={c} />{xs(60).map((i) => { const x = (i % 8) * 260 - 80 + (Math.floor(i / 8) % 2) * 110 + Math.sin(t + i) * 8, y = Math.floor(i / 8) * 145 - 20;
      return <g key={i} transform={`rotate(${r("g" + i) * 10 - 5} ${x + 110} ${y + 55})`}><rect x={x} y={y} width={230} height={104} fill={i % 3 ? papel : a} opacity={0.9} />
        <text x={x + 115} y={y + 66} textAnchor="middle" fontFamily={GORDA} fontSize={28} fill={tinta}>{(palabras[i % palabras.length] || "").toUpperCase().slice(0, 11)}</text></g>; })}</>;
  else if (tipo === "cortina")
    h = <>{xs(16).map((i) => <rect key={i} x={i * 128 - 10 + Math.sin(t + i) * 6} width={140} height={1080} fill={i % 2 ? c : a} />)}
      {xs(16).map((i) => <rect key={"s" + i} x={i * 128 + 70} width={36} height={1080} fill="#000" opacity={0.3} />)}<ellipse cx={960 + Math.sin(t) * 250} cy={420} rx={620} ry={520} fill="#fff" opacity={0.08} /></>;
  else if (tipo === "bokeh")
    h = <><rect width={1920} height={1080} fill={c} />{xs(46).map((i) => <circle key={i} cx={r("x" + i) * 1920 + Math.sin(t + i) * 60} cy={r("y" + i) * 1080 + Math.cos(t + i) * 40} r={30 + r("r" + i) * 110} fill={i % 3 ? a : papel} opacity={0.08 + r("o" + i) * 0.16} />)}</>;
  else
    h = <><rect width={1920} height={1080} fill={papel} />{xs(18).map((i) => <line key={i} x1={0} x2={1920} y1={60 + i * 60} y2={60 + i * 60} stroke={c} strokeWidth={2} opacity={0.3} />)}
      <line x1={170} x2={170} y1={0} y2={1080} stroke={a} strokeWidth={4} opacity={0.6} />{xs(5).map((i) => <circle key={"o" + i} cx={70} cy={140 + i * 200} r={24} fill="#000" opacity={0.55} />)}</>;
  return <AbsoluteFill><svg width={1920} height={1080}>{h}
    <radialGradient id="v"><stop offset="55%" stopColor="#000" stopOpacity={0} /><stop offset="100%" stopColor="#000" stopOpacity={0.65} /></radialGradient>
    <rect width={1920} height={1080} fill="url(#v)" /></svg></AbsoluteFill>;
};

const hueco = (v: V) => `M${v.x} ${v.y}h${v.w}v${v.h}h${-v.w}Z`;
const caja = (x: number, y: number, w: number, h: number, r = 0) =>
  `M${x + r} ${y}h${w - 2 * r}q${r} 0 ${r} ${r}v${h - 2 * r}q0 ${r} ${-r} ${r}h${2 * r - w}q${-r} 0 ${-r} ${-r}v${2 * r - h}q0 ${-r} ${r} ${-r}Z`;

export const Marco: React.FC<{tipo: string; paleta: Paleta; etiqueta: string; v: V}> = ({tipo, paleta, etiqueta, v}) => {
  const {papel, acento: a, tinta, fondo: c} = paleta;
  const R = v.x + v.w, B = v.y + v.h, cx = v.x + v.w / 2;
  const texto = (x: number, y: number, s: number, color: string, fam = GORDA, extra: any = {}) =>
    <text x={x} y={y} textAnchor="middle" fontFamily={fam} fontSize={s} fill={color} {...extra}>{etiqueta.toUpperCase()}</text>;
  const forma = (d: string, fill: string) => <path d={d + hueco(v)} fill={fill} fillRule="evenodd" />;
  let h: React.ReactNode;
  if (tipo === "gafete")
    h = <>{<rect x={cx - 22} y={0} width={44} height={v.y - 60} fill={a} />}{forma(caja(v.x - 34, v.y - 100, v.w + 68, v.h + 134, 28), papel)}
      <rect x={v.x - 8} y={v.y - 76} width={v.w + 16} height={60} fill={a} />{texto(cx, v.y - 33, 38, papel)}<rect x={cx - 44} y={v.y - 122} width={88} height={34} rx={8} fill="#c9ccd1" /></>;
  else if (tipo === "casete")
    h = <>{forma(caja(v.x - 160, v.y - 30, v.w + 190, v.h + 60, 8), papel)}<rect x={v.x - 160} y={v.y - 30} width={128} height={v.h + 60} fill={a} />
      {texto(0, 0, 44, papel, GORDA, {transform: `translate(${v.x - 80} ${v.y + v.h / 2}) rotate(-90)`})}</>;
  else if (tipo === "ficha")
    h = <>{forma(caja(v.x - 40, v.y - 40, v.w + 80, v.h + 130), papel)}{texto(cx, B + 66, 46, tinta, MANO)}
      <path d={`M${R - 120} ${v.y - 90}v120a26 26 0 0 0 52 0v-100a16 16 0 0 0 -32 0v90`} fill="none" stroke="#9aa0a8" strokeWidth={9} /></>;
  else if (tipo === "televisor")
    h = <>{forma(caja(v.x - 70, v.y - 66, v.w + 300, v.h + 132, 46), a)}<path d={hueco(v)} fill="none" stroke="#111" strokeWidth={22} />
      {xs(3).map((i) => <g key={i}><circle cx={R + 140} cy={v.y + 90 + i * 150} r={48} fill={tinta} /><rect x={R + 135} y={v.y + 48 + i * 150} width={10} height={42} fill={papel} /></g>)}
      {xs(7).map((i) => <rect key={"r" + i} x={R + 80} y={B - 190 + i * 24} width={125} height={9} fill="#111" opacity={0.6} />)}{texto(cx, B + 52, 32, papel)}</>;
  else if (tipo === "polaroid")
    h = <g transform={`rotate(-1.2 ${cx} 540)`}>{forma(caja(v.x - 36, v.y - 36, v.w + 72, v.h + 160), "#f7f4ec")}{texto(cx, B + 82, 58, "#2b2b2b", MANO)}
      {[v.x - 40, R - 120].map((x, i) => <rect key={i} x={x} y={v.y - 62} width={160} height={52} fill={a} opacity={0.75} transform={`rotate(${i ? 34 : -34} ${x + 80} ${v.y - 36})`} />)}</g>;
  else if (tipo === "marquesina")
    h = <>{forma(caja(v.x - 62, v.y - 62, v.w + 124, v.h + 124, 20), c)}{xs(24).flatMap((i) => [v.y - 31, B + 31].map((y) => <circle key={`${i}-${y}`} cx={v.x - 31 + (i * (v.w + 62)) / 23} cy={y} r={14} fill="#ffe08a" />))}
      {xs(11).flatMap((i) => [v.x - 31, R + 31].map((x) => <circle key={`l${i}-${x}`} cx={x} cy={v.y + 30 + (i * (v.h - 60)) / 10} r={14} fill="#ffe08a" />))}
      <rect x={cx - 380} y={v.y - 140} width={760} height={76} rx={14} fill={a} />{texto(cx, v.y - 87, 40, papel)}</>;
  else
    h = <>{forma(caja(v.x - 40, v.y - 40, v.w + 330, v.h + 80, 16), papel)}<line x1={R + 50} x2={R + 50} y1={v.y - 40} y2={B + 40} stroke={tinta} strokeWidth={5} strokeDasharray="14 14" />
      {texto(0, 0, 40, tinta, GORDA, {transform: `translate(${R + 140} ${v.y + v.h / 2}) rotate(90)`})}{xs(34).map((i) => <rect key={i} x={R + 190} y={v.y + 40 + i * 20} width={70} height={i % 3 ? 7 : 13} fill={tinta} />)}</>;
  return <AbsoluteFill><svg width={1920} height={1080} style={{filter: "drop-shadow(0 18px 30px rgba(0,0,0,.55))"}}>{h}</svg></AbsoluteFill>;
};

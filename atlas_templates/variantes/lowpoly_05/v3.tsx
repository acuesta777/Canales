import React from "react";
import {AbsoluteFill, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, random} from "remotion";
import {loadFont as loadUnbounded} from "@remotion/google-fonts/Unbounded";
import {loadFont as loadSyne} from "@remotion/google-fonts/Syne";

const unbounded = loadUnbounded("normal", {weights: ["900"], subsets: ["latin"]}).fontFamily;
const syne = loadSyne("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
export type LowPoly05Props = {titulo: string; bajada: string; foto: string};
type V = [number, number, number];
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const resta = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cruz = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const punto = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (a: V): V => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const mezcla = (a: V, b: V, t: number): V => [0, 1, 2].map((i) => a[i] + (b[i] - a[i]) * t) as V;
const rgb = (c: V) => `rgb(${c.map((v) => Math.round(Math.max(0, Math.min(255, v)))).join(",")})`;
const N = 22, L = 12;

export const LowPoly05: React.FC<LowPoly05Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();
  const k = D / 150;
  const dia = interpolate(frame, [72 * k, 120 * k], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});
  const yaw = interpolate(frame, [0, D], [-0.35, 0.3], {easing: Easing.inOut(Easing.sin)});
  const dist = interpolate(frame, [0, D], [17, 14.5], {easing: Easing.inOut(Easing.sin)});
  const cam: V = [Math.sin(yaw) * dist, 6.2, -Math.cos(yaw) * dist];
  const fw = unit(resta([0, 1, 0], cam)), rt = unit(cruz([0, 1, 0], fw)), up = cruz(fw, rt);
  const proj = (p: V) => { const d = resta(p, cam), z = punto(d, fw); return [960 + (punto(d, rt) / z) * 1500, 640 - (punto(d, up) / z) * 1500, z]; };
  const luz = unit(mezcla([0.2, 1, 0.3], [-1, 0.45, -0.4], dia));
  const tinte = mezcla([110, 140, 230], [255, 220, 180], dia);
  const horizonte = mezcla([50, 40, 100], [190, 226, 244], dia);

  const altura = (x: number, z: number) => 3.6 * Math.exp(-((x + 0.6) ** 2 + (z - 0.4) ** 2) / 7) + 0.35 * Math.sin(x * 1.3) * Math.cos(z * 1.1) - 0.55 - 0.02 * (x * x + z * z);
  const vert = (i: number, j: number, mar: boolean): V => {
    const x = (i / N - 0.5) * L * (mar ? 3 : 1) + (random(`x${i}-${j}`) - 0.5) * 0.3, z = (j / N - 0.5) * L * (mar ? 3 : 1) + (random(`z${i}-${j}`) - 0.5) * 0.3;
    return [x, mar ? Math.sin(x * 1.4 + frame / 9) * 0.07 + Math.sin(z * 1.9 + frame / 13) * 0.06 + Math.sin((x + z) + frame / 7) * 0.04 : altura(x, z), z];
  };
  const tris: {z: number; pts: string; fill: string}[] = [];
  for (const mar of [true, false]) for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const q = [vert(i, j, mar), vert(i + 1, j, mar), vert(i + 1, j + 1, mar), vert(i, j + 1, mar)];
    for (const t of [[q[0], q[2], q[1]], [q[0], q[3], q[2]]]) {
      const h = (t[0][1] + t[1][1] + t[2][1]) / 3;
      if (!mar && h < -0.15) continue;
      let n = unit(cruz(resta(t[1], t[0]), resta(t[2], t[0])));
      if (n[1] < 0) n = [-n[0], -n[1], -n[2]];
      const r = Math.hypot(t[0][0], t[0][2]);
      const base: V = mar ? mezcla([80, 215, 200], [20, 70, 130], Math.min(1, Math.max(0, (r - 3) / 6))) : h < 0.25 ? [236, 208, 140] : h < 1.9 ? [96, 168, 86] : [142, 126, 118];
      const s = 0.42 + 0.75 * Math.max(0, punto(n, luz)) + (random(`c${i}-${j}-${mar}`) - 0.5) * 0.12;
      const p = t.map(proj);
      if (p.some((v) => v[2] < 3)) continue; // detrás o pegado a la cámara: taparía todo
      const z = (p[0][2] + p[1][2] + p[2][2]) / 3;
      tris.push({z, pts: p.map((v) => `${v[0]},${v[1]}`).join(" "), fill: rgb(mezcla([base[0] * s * tinte[0] / 235, base[1] * s * tinte[1] / 235, base[2] * s * tinte[2] / 235], horizonte, Math.min(0.85, Math.max(0, (z - 16) / 18))))});
    }
  }
  tris.sort((a, b) => b.z - a.z);
  const faro = proj([2.6, 0.4, -0.6]), cima = proj([2.6, 2.9, -0.6]);

  // REVELADO: todo queda en su sitio y se destapa con máscaras (termina antes del frame 80)
  const suave = (inicio: number, dur: number) => spring({frame: frame - inicio, fps, durationInFrames: dur, config: {damping: 200}});
  const barrido = suave(0, 48);
  const tit = suave(14, 36);
  const baj = suave(34, 36);
  const foto = interpolate(frame, [30, 76], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});

  const bx = interpolate(barrido, [0, 1], [-40, 140]);
  const clipEscena = frame >= 48 ? undefined : `polygon(0% 0%, ${bx}% 0%, ${bx - 40}% 100%, 0% 100%)`;
  const clipTit = frame >= 50 ? undefined : "inset(0px -60px -20px -60px)";
  const clipBaj = frame >= 70 ? undefined : "inset(0px -60px -20px -60px)";
  const clipFoto = frame >= 78 ? undefined : `circle(${foto * 345}px at 50% 50%)`;

  return (
    <AbsoluteFill style={{background: `linear-gradient(${rgb(mezcla([20, 14, 58], [110, 180, 232], dia))}, ${rgb(horizonte)} 55%)`, overflow: "hidden"}}>
      <div style={{position: "absolute", left: 0, top: 0, width: 1920, height: 1080, clipPath: clipEscena}}>
        <svg width={1920} height={1080}>
          <polygon points="1500,100 1570,130 1592,200 1550,262 1475,268 1425,215 1432,135" fill={rgb(mezcla([220, 225, 255], [255, 205, 90], dia))} transform={`translate(0 ${(1 - dia) * 90})`} />
          {tris.map((t, i) => <polygon key={i} points={t.pts} fill={t.fill} stroke={t.fill} strokeWidth={1} />)}
          <polygon points={`${cima[0]},${cima[1]} ${cima[0] + Math.cos(frame / 14) * 900},${cima[1] - 90} ${cima[0] + Math.cos(frame / 14) * 900},${cima[1] + 90}`} fill="#fff6c0" opacity={0.3 * (1 - dia)} />
          {Array.from({length: 4}).map((_, i) => { const w = (x: number) => 34 - x * 4, y = (x: number) => faro[1] + ((cima[1] - faro[1]) * x) / 4; return <polygon key={i} points={`${faro[0] - w(i)},${y(i)} ${faro[0] + w(i)},${y(i)} ${faro[0] + w(i + 1)},${y(i + 1)} ${faro[0] - w(i + 1)},${y(i + 1)}`} fill={i % 2 ? "#f4efe6" : "#d9483b"} />; })}
          <polygon points={`${cima[0] - 26},${cima[1]} ${cima[0]},${cima[1] - 30} ${cima[0] + 26},${cima[1]}`} fill="#7c2b24" />
          {[0, 1, 2].map((i) => { const x = 300 + i * 90 + frame * 1.5, y = 420 + i * 30, a = 10 + Math.sin(frame / 4 + i) * 9; return <path key={i} d={`M${x - 24} ${y - a}L${x} ${y}L${x + 24} ${y - a}`} stroke="#fff" strokeWidth={5} fill="none" />; })}
        </svg>
      </div>
      <div style={{position: "absolute", left: 100, top: 80, width: 1150, fontFamily: unbounded, fontSize: P.titulo.length > 22 ? 66 : 88, lineHeight: 1.15, color: "#fff", textShadow: "0 8px 0 #0004"}}>
        <div style={{clipPath: clipTit}}>
          <div style={{transform: `translateY(${(1 - tit) * 115}%)`}}>{P.titulo}</div>
        </div>
        <div style={{marginTop: 18, fontFamily: syne, fontSize: 36, lineHeight: 1.3, clipPath: clipBaj}}>
          <div style={{transform: `translateY(${(1 - baj) * 115}%)`}}>{P.bajada}</div>
        </div>
      </div>
      <div style={{position: "absolute", right: 100, bottom: 80, width: 448, height: 498, transform: "rotate(3deg)", clipPath: clipFoto}}>
        <div style={{width: 420, height: 470, backgroundImage: `url(${staticFile(P.foto)})`, backgroundSize: "cover", backgroundPosition: "50% 12%", border: "14px solid #fff", clipPath: "polygon(6% 0,100% 4%,96% 100%,0 95%)"}} />
      </div>
      <AbsoluteFill style={{background: "radial-gradient(ellipse at center, transparent 60%, #0008 100%)"}} />
    </AbsoluteFill>
  );
};

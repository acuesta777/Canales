import React, {useMemo} from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, Img, staticFile, random} from "remotion";
import {loadFont as loadWork} from "@remotion/google-fonts/WorkSans";
import {loadFont as loadPlex} from "@remotion/google-fonts/IBMPlexMono";

const work = loadWork("normal", {weights: ["600", "800", "900"], subsets: ["latin"]}).fontFamily;
const plex = loadPlex("normal", {weights: ["500"], subsets: ["latin"]}).fontFamily;

export type Topografico08Props = {
  titulo: string;        // cartela
  subtitulo: string;
  campamentos: string[]; // etapas que se oyen, máx. 4
  cumbre: string;        // frase corta del remate
  foto?: string;         // foto del personaje
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const suave = (t: number) => t * t * (3 - 2 * t);
const ruido = (x: number, y: number) => {
  const xi = Math.floor(x), yi = Math.floor(y), u = suave(x - xi), v = suave(y - yi);
  const r = (i: number, j: number) => random(`n${i}_${j}`);
  return (r(xi, yi) * (1 - u) + r(xi + 1, yi) * u) * (1 - v) + (r(xi, yi + 1) * (1 - u) + r(xi + 1, yi + 1) * u) * v;
};
const CUMBRE: [number, number] = [1280, 420];
const altura = (x: number, y: number) => {
  const g = (cx: number, cy: number, s: number) => Math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (s * s));
  const fbm = ruido(x / 340, y / 340) * 0.6 + ruido(x / 170, y / 170) * 0.28 + ruido(x / 85, y / 85) * 0.12;
  return fbm * 0.38 + g(CUMBRE[0], CUMBRE[1], 390) * 0.72 + g(420, 300, 250) * 0.28 + g(1700, 900, 260) * 0.22;
};
const NIVELES = [0.2, 0.27, 0.34, 0.41, 0.48, 0.55, 0.62, 0.69, 0.76, 0.83, 0.9];
const TINTES = ["#c9d0a5", "#d3d3a2", "#dfd5a0", "#e2ca94", "#dcb985", "#d2a878", "#c6996e", "#c9a98a", "#dbc9b6", "#ece3da", "#fbf9f6"];
const SENDERO: [number, number][] = [[190, 930], [480, 830], [610, 640], [880, 690], [990, 520], CUMBRE];

export const Topografico08: React.FC<Topografico08Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames: D} = useVideoConfig();

  // marching squares: relleno (celdas recortadas) y líneas por nivel
  const curvas = useMemo(() => {
    const paso = 24, nx = 1920 / paso, ny = 1080 / paso;
    const h: number[][] = [];
    for (let j = 0; j <= ny; j++) { h[j] = []; for (let i = 0; i <= nx; i++) h[j][i] = altura(i * paso, j * paso); }
    return NIVELES.map((n) => {
      let relleno = "", linea = "";
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => ({x: a * paso, y: b * paso, v: h[b][a]}));
        const poli: string[] = [], cortes: string[] = [];
        for (let k = 0; k < 4; k++) {
          const a = c[k], b = c[(k + 1) % 4];
          if (a.v >= n) poli.push(`${a.x} ${a.y}`);
          if ((a.v >= n) !== (b.v >= n)) {
            const t = (n - a.v) / (b.v - a.v);
            const q = `${(a.x + (b.x - a.x) * t).toFixed(1)} ${(a.y + (b.y - a.y) * t).toFixed(1)}`;
            poli.push(q); cortes.push(q);
          }
        }
        if (poli.length > 2) relleno += `M${poli.join("L")}Z`;
        for (let k = 0; k + 1 < cortes.length; k += 2) linea += `M${cortes[k]}L${cortes[k + 1]}`;
      }
      return {relleno, linea};
    });
  }, []);

  // sendero y perfil: aparecen casi al final de la entrada
  const avance = interpolate(frame, [62, 80], [0, 1], {...clamp, easing: Easing.inOut(Easing.sin)});
  const remate = Math.round(D * 0.7);
  const zoom = interpolate(frame, [remate, D - 10], [1, 1.22], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const sendero = "M" + SENDERO.map((p) => p.join(" ")).join(" L");
  const largos = SENDERO.slice(1).map((p, i) => Math.hypot(p[0] - SENDERO[i][0], p[1] - SENDERO[i][1]));
  const total = largos.reduce((a, b) => a + b, 0);
  const etapas = P.campamentos.slice(0, 4);
  const perfil = Array.from({length: 61}).map((_, k) => {
    let d = (k / 60) * total, i = 0;
    while (i < largos.length - 1 && d > largos[i]) d -= largos[i++];
    const t = d / largos[i], a = SENDERO[i], b = SENDERO[i + 1];
    return [620 + k * 17, 1030 - altura(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) * 130];
  });

  // 1) foto: enorme al centro y retrocede
  const fp = interpolate(frame, [6, 28], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const fb = 1 - fp;
  // 2) remate: enorme al centro y retrocede
  const cp = interpolate(frame, [28, 46], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
  const cb = 1 - cp;
  const cVis = frame >= 24 ? 1 : 0;
  // 3) máquina de escribir
  const typed = (txt: string, a: number, b: number) => Math.round(interpolate(frame, [a, b], [0, txt.length], clamp));
  const escribe = (txt: string, n: number) => (
    <>
      <span>{txt.slice(0, n)}</span>
      <span style={{visibility: "hidden"}}>{txt.slice(n)}</span>
    </>
  );
  const nSub = typed(P.subtitulo, 50, 64);
  const nTit = typed(P.titulo, 58, 78);
  const cartelaVis = frame >= 50 ? 1 : 0;
  // 4) marco al final
  const marcoOp = interpolate(frame, [62, 78], [0, 1], clamp);

  return (
    <AbsoluteFill style={{background: "#bcc49b", overflow: "hidden"}}>
      <AbsoluteFill style={{transformOrigin: `${CUMBRE[0]}px ${CUMBRE[1]}px`, transform: `scale(${zoom})`}}>
        <svg width={1920} height={1080}>
          {curvas.map((c, i) => <path key={i} d={c.relleno} fill={TINTES[i]} stroke={TINTES[i]} strokeWidth={1} opacity={interpolate(frame, [56 + i * 1.5, 56 + i * 1.5 + 8], [0, 1], clamp)} />)}
          {curvas.map((c, i) => <path key={"l" + i} d={c.linea} fill="none" stroke="#7a5230" strokeWidth={i % 4 === 2 ? 3 : 1.3} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - interpolate(frame, [58 + i * 1.2, 58 + i * 1.2 + 8], [0, 1], clamp)} />)}
          <mask id="rev"><path d={sendero} fill="none" stroke="#fff" strokeWidth={30} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - avance} /></mask>
          <path d={sendero} fill="none" stroke="#c0271f" strokeWidth={9} strokeDasharray="22 16" strokeLinejoin="round" mask="url(#rev)" />
        </svg>
        {etapas.map((nombre, i) => {
          const k = i + 1, p = SENDERO[k];
          const d = 40 + (etapas.length - 1 - i) * 5; // de la última a la primera
          const s = interpolate(frame, [d, d + 12], [0, 1], {...clamp, easing: Easing.out(Easing.back(1.5))});
          return frame < d ? null : (
            <div key={nombre} style={{position: "absolute", left: p[0], top: p[1], transform: `scale(${s})`, transformOrigin: "0 0"}}>
              <div style={{position: "absolute", left: -18, top: -18, width: 36, height: 36, borderRadius: "50%", background: "#c0271f", border: "6px solid #fff8ec"}} />
              <div style={{position: "absolute", left: 24, top: i % 2 ? 6 : -58, whiteSpace: "nowrap", background: "#fff8ec", border: "3px solid #3b2a18", padding: "6px 16px", fontFamily: work, fontWeight: 800, fontSize: 34, color: "#2b1d0e", textTransform: "uppercase"}}>{nombre}</div>
            </div>
          );
        })}
        <svg width={1920} height={1080} style={{position: "absolute", left: 0, top: 0, opacity: cVis}}>
          {[0, 1, 2].map((k) => { const t = ((((frame - remate + k * 12) % 36) + 36) % 36) / 36; return <circle key={k} cx={CUMBRE[0]} cy={CUMBRE[1]} r={20 + t * 130} fill="none" stroke="#c0271f" strokeWidth={5} opacity={1 - t} />; })}
          <path d={`M${CUMBRE[0]} ${CUMBRE[1] - 40} L${CUMBRE[0] + 26} ${CUMBRE[1] + 8} L${CUMBRE[0] - 26} ${CUMBRE[1] + 8} Z`} fill="#2b1d0e" />
        </svg>
        <div style={{position: "absolute", left: CUMBRE[0], top: CUMBRE[1] - 175, opacity: cVis, transform: `translateX(-50%) translate(${cb * (960 - 1280)}px, ${cb * (540 - 287)}px) scale(${1 + cb * 1.6})`, whiteSpace: "nowrap", background: "#2b1d0e", padding: "14px 30px", fontFamily: work, fontWeight: 900, fontSize: 50, color: "#fff8ec", textTransform: "uppercase"}}>{P.cumbre}</div>
      </AbsoluteFill>

      {P.foto ? (
        <div style={{position: "absolute", left: 1500, top: 500, padding: 14, background: "#fff", boxShadow: "0 18px 40px rgba(0,0,0,0.4)", transform: `translate(${fb * (960 - 1664)}px, ${fb * (540 - 694)}px) rotate(2deg) scale(${1 + fb * 1.8})`}}>
          <Img src={staticFile(P.foto)} style={{display: "block", width: 300, height: 360, objectFit: "cover", objectPosition: "50% 20%"}} />
        </div>
      ) : null}
      {/* marco cartográfico */}
      <svg width={1920} height={1080} style={{position: "absolute", opacity: marcoOp}}>
        {[160, 480, 800, 1120, 1440, 1760].map((x) => <path key={x} d={`M${x} 40 V1040`} stroke="#3b2a18" strokeDasharray="2 10" opacity={0.45} />)}
        {[200, 520, 840].map((y) => <path key={y} d={`M40 ${y} H1880`} stroke="#3b2a18" strokeDasharray="2 10" opacity={0.45} />)}
        <rect x={22} y={22} width={1876} height={1036} fill="none" stroke="#fff8ec" strokeWidth={28} />
        <rect x={22} y={22} width={1876} height={1036} fill="none" stroke="#2b1d0e" strokeWidth={28} strokeDasharray="60 60" />
        {/* norte y escala */}
        <g transform="translate(1790 150)"><circle r={58} fill="#fff8ec" stroke="#2b1d0e" strokeWidth={3} /><path d="M0 -46 L14 8 L0 -4 L-14 8 Z" fill="#c0271f" /><text y={42} textAnchor="middle" style={{font: `800 26px ${work}`}} fill="#2b1d0e">N</text></g>
        <g transform="translate(70 1000)">{[0, 1, 2, 3].map((k) => <rect key={k} x={k * 60} width={60} height={14} fill={k % 2 ? "#fff8ec" : "#2b1d0e"} stroke="#2b1d0e" />)}</g>
        {/* perfil de elevación */}
        <rect x={600} y={900} width={1060} height={145} fill="#fff8ec" opacity={0.92} />
        <clipPath id="perf"><rect x={600} y={880} width={20 + avance * 1040} height={180} /></clipPath>
        <g clipPath="url(#perf)">
          <path d={"M620 1038 " + perfil.map((p) => `L${p[0]} ${p[1]}`).join(" ") + " L1640 1038 Z"} fill="#c0271f" opacity={0.22} />
          <path d={"M" + perfil.map((p) => p.join(" ")).join(" L")} fill="none" stroke="#c0271f" strokeWidth={5} />
        </g>
      </svg>
      <div style={{position: "absolute", left: 1684, top: 985, fontFamily: plex, fontSize: 36, color: "#2b1d0e", background: "#fff8ec", padding: "4px 12px", opacity: marcoOp}}>{Math.round(avance * 100)}%</div>
      <div style={{position: "absolute", left: 70, top: 70, background: "#fff8ec", border: "5px double #2b1d0e", padding: "18px 34px", color: "#2b1d0e", opacity: cartelaVis}}>
        <div style={{fontFamily: plex, fontSize: 24, letterSpacing: 5, textTransform: "uppercase"}}>{escribe(P.subtitulo, nSub)}</div>
        <div style={{fontFamily: work, fontWeight: 900, fontSize: 64, textTransform: "uppercase"}}>{escribe(P.titulo, nTit)}</div>
      </div>
    </AbsoluteFill>
  );
};

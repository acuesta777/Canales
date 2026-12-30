
// Formas de DESTAPAR un plano sin tocar su diseño (para estilos sin variantes propias).
import {AbsoluteFill as _A, Freeze as _Hielo, useCurrentFrame as _f} from "remotion";
const _p = (f: number, ini: number, dur: number) => { const x = Math.min(1, Math.max(0, (f - ini) / dur)); return 1 - Math.pow(1 - x, 3); };
const _Mira: React.FC<{modo: number; children: React.ReactNode}> = ({modo, children}) => {
  const u = _p(_f(), 40, 100);   // titular · foto · esquina derecha · izquierda · alejarse
  const foco = ["50% 22%", "50% 68%", "65% 70%", "35% 55%", "50% 45%"][modo];
  return <_A style={{transformOrigin: foco, scale: String(modo === 4 ? 1.07 - 0.07 * u : 1 + 0.08 * u)}}>{children}</_A>;
};
const _Revelado: React.FC<{modo: number; fijo: boolean}> = (p) => (p.fijo ? <_Mira modo={p.modo}><_Destapa {...p} /></_Mira> : <_Destapa {...p} />);
const _Destapa: React.FC<{modo: number; fijo: boolean}> = ({modo, fijo}) => {
  const f = _f();
  const hoja = fijo ? <_Hielo frame={149}><_Base /></_Hielo> : <_Base />;
  const trozo = (clip: string, st: React.CSSProperties, k: number) => <_A key={k} style={{clipPath: clip, ...st}}>{hoja}</_A>;
  if (modo === 0) return <_A>{Array.from({length: 7}, (_, i) => { const u = _p(f, i * 4, 16);   // franjas cruzadas
    return trozo(`inset(${i * 100 / 7}% 0 ${100 - (i + 1) * 100 / 7}% 0)`, {translate: `${(1 - u) * (i % 2 ? 1920 : -1920)}px 0`}, i); })}</_A>;
  if (modo === 1) return <_A style={{clipPath: `circle(${_p(f, 2, 40) * 75}% at 50% 55%)`, scale: String(1.25 - 0.25 * _p(f, 2, 45))}}>{hoja}</_A>;   // círculo que se abre
  if (modo === 2) return <_A style={{perspective: 2200}}>{[0, 1].map((i) => { const u = _p(f, i * 9, 26);   // se despliega como un diario
    return trozo(i ? "inset(0 0 0 50%)" : "inset(0 50% 0 0)", {transformOrigin: "50% 50%", transform: `rotateY(${(1 - u) * (i ? -100 : 100)}deg)`, opacity: Math.min(1, u * 3)}, i); })}</_A>;
  if (modo === 3) return <_A>{Array.from({length: 12}, (_, i) => { const c = i % 4, r = Math.floor(i / 4), u = _p(f, ((i * 5) % 12) * 2.5, 14);   // recortes que caen
    return trozo(`inset(${r * 100 / 3}% ${100 - (c + 1) * 25}% ${100 - (r + 1) * 100 / 3}% ${c * 25}%)`, {translate: `0 ${(u - 1) * 1100}px`}, i); })}</_A>;
  const u = _p(f, 2, 38) * 140;   // barrido en diagonal con la hoja girando
  return <_A style={{clipPath: `polygon(0 0, ${u}% 0, ${u - 40}% 100%, 0 100%)`, rotate: `${(1 - _p(f, 0, 30)) * -9}deg`, scale: String(1 + 0.18 * (1 - _p(f, 0, 30)))}}>{hoja}</_A>;
};

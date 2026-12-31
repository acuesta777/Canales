import React, {useMemo} from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from "remotion";
import {loadFont as loadArchivo} from "@remotion/google-fonts/ArchivoBlack";
import {loadFont as loadMono} from "@remotion/google-fonts/SpaceMono";

const archivo = loadArchivo().fontFamily;
const mono = loadMono("normal", {weights: ["400", "700"], subsets: ["latin"]}).fontFamily;

export type Hilos12Props = {
  titulo: string;   // título que aparece al final (máx. ~26 caracteres)
  dato: string;     // datillo al pie en Space Mono
  forma: "circulo" | "estrella" | "rombo";
};

const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;
const TERRACOTA = "#C4552E", CREMA = "#F1E8D8", NEGRO = "#17120d";
const CX = 960, CY = 415;

// silueta del motivo: polígono muestreado por longitud de arco, N clavos repartidos parejo
const poligono = (forma: Hilos12Props["forma"]): [number, number][] => {
  if (forma === "estrella") {
    return Array.from({length: 10}, (_, i) => {
      const a = -Math.PI / 2 + (i * Math.PI) / 5, r = i % 2 === 0 ? 350 : 155;
      return [CX + r * Math.cos(a), CY + r * Math.sin(a)] as [number, number];
    });
  }
  if (forma === "rombo") return [[CX, CY - 350], [CX + 290, CY], [CX, CY + 350], [CX - 290, CY]];
  return Array.from({length: 120}, (_, i) => {
    const a = (i / 120) * Math.PI * 2;
    return [CX + 330 * Math.cos(a), CY + 330 * Math.sin(a)] as [number, number];
  });
};
const muestrear = (poli: [number, number][], n: number) => {
  const seg = poli.map((p, i) => [p, poli[(i + 1) % poli.length]] as [[number, number], [number, number]]);
  const largos = seg.map(([a, b]) => Math.hypot(b[0] - a[0], b[1] - a[1]));
  const total = largos.reduce((s, l) => s + l, 0);
  return Array.from({length: n}, (_, k) => {
    let d = (k / n) * total, i = 0;
    while (d > largos[i]) { d -= largos[i]; i++; }
    const [a, b] = seg[i], t = d / largos[i];
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t] as [number, number];
  });
};

export const Hilos12: React.FC<Hilos12Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const N = 76, HILOS = 190;

  const {clavos, hilos} = useMemo(() => {
    const clavos = muestrear(poligono(P.forma), N);
    const vistos = new Set<string>();
    const lista: {a: number; b: number; cerca: number}[] = [];
    for (let k = 0; lista.length < HILOS && k < 4000; k++) {
      const a = (k * 7) % N;
      const salto = 14 + ((k * 13) % (N - 28));         // no adyacente: string art real
      const b = (a + salto) % N;
      const clave = a < b ? `${a}-${b}` : `${b}-${a}`;
      if (vistos.has(clave)) continue;
      vistos.add(clave);
      // distancia de la cuerda al centro: las del fondo (cerca del centro) primero, las del contorno al final
      const [x1, y1] = clavos[a], [x2, y2] = clavos[b];
      const dx = x2 - x1, dy = y2 - y1;
      const cerca = Math.abs(dx * (y1 - CY) - dy * (x1 - CX)) / Math.hypot(dx, dy);
      lista.push({a, b, cerca});
    }
    lista.sort((p, q) => p.cerca - q.cerca);
    return {clavos, hilos: lista};
  }, [P.forma]);

  const push = interpolate(frame, [0, 150], [1, 1.07], {...clamp, easing: Easing.inOut(Easing.sin)});
  const tendidos = Math.min(HILOS, Math.max(0, Math.floor((frame - 14) * 3.6)));
  const brillo = interpolate(frame, [100, 112, 130], [0, 1, 0], clamp);

  // --- pliegue 3D del conjunto: hoja (rotateX) + dos mitades como puertas (rotateY)
  const hoja = interpolate(frame, [0, 36], [42, 0], {...clamp, easing: Easing.out(Easing.cubic)});
  const puertaIzq = interpolate(frame, [0, 28], [-104, 0], {...clamp, easing: Easing.out(Easing.cubic)});
  const puertaDer = interpolate(frame, [8, 36], [104, 0], {...clamp, easing: Easing.out(Easing.cubic)});

  // --- contenidos: giran sobre su eje, de abajo hacia arriba (dato → título → contador)
  const giroDato = spring({frame: frame - 44, fps, config: {damping: 13, stiffness: 110}});
  const titulo = spring({frame: frame - 56, fps, config: {damping: 11, stiffness: 120}});
  const giroCuenta = spring({frame: frame - 68, fps, config: {damping: 13, stiffness: 110}});
  const datoO = interpolate(frame, [44, 58], [0, 1], clamp);
  const cuentaO = interpolate(frame, [68, 80], [0, 1], clamp);

  // ajuste del título para respetar el margen del 5 %
  const largoTit = Math.max(1, P.titulo.length);
  const tamTit = Math.min(92, Math.floor(1640 / (largoTit * 0.72)));

  const escena = (clip: string) => (
    <AbsoluteFill style={{clipPath: clip}}>
      <AbsoluteFill style={{transform: `scale(${push})`, transformOrigin: "50% 44%"}}>
        <svg width={1920} height={1080} style={{position: "absolute", top: 0, left: 0}}>
          <defs>
            <linearGradient id="madera" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#b98a58" /><stop offset="1" stopColor="#9b7040" />
            </linearGradient>
            <filter id="vetas" x="0" y="0" width="100%" height="100%">
              <feTurbulence type="fractalNoise" baseFrequency="0.004 0.09" numOctaves="4" seed="7" result="n" />
              <feColorMatrix in="n" type="matrix" values="0 0 0 0 0.25  0 0 0 0 0.15  0 0 0 0 0.07  0 0 0 0.9 -0.15" />
            </filter>
            <filter id="grano"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" /><feColorMatrix type="saturate" values="0" /></filter>
            <radialGradient id="clavo" cx="0.35" cy="0.3" r="0.8">
              <stop offset="0" stopColor="#ffffff" /><stop offset="0.35" stopColor="#d6d9dd" /><stop offset="1" stopColor="#6c7178" />
            </radialGradient>
            <radialGradient id="viñeta" cx="0.5" cy="0.45" r="0.75">
              <stop offset="0.55" stopColor="rgba(0,0,0,0)" /><stop offset="1" stopColor="rgba(0,0,0,0.55)" />
            </radialGradient>
            <filter id="sombraClavo" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" /></filter>
          </defs>
          <rect width={1920} height={1080} fill="url(#madera)" />
          <rect width={1920} height={1080} filter="url(#vetas)" style={{mixBlendMode: "multiply"}} opacity={0.75} />
          {/* marco de madera más oscuro */}
          <rect x={0} y={0} width={1920} height={1080} fill="none" stroke="#5e3b1d" strokeWidth={70} />
          <rect x={35} y={35} width={1850} height={1010} fill="none" stroke="#3b2411" strokeWidth={5} opacity={0.7} />

          {/* hilos: contorno negro bajo cada hilo de color, luego el color */}
          {hilos.slice(0, tendidos + 1).map((h, k) => {
            const [x1, y1] = clavos[h.a], [x2, y2] = clavos[h.b];
            const largo = Math.hypot(x2 - x1, y2 - y1);
            const crece = k === tendidos ? ((frame - 14) * 3.6 - tendidos) : 1;
            const color = [TERRACOTA, CREMA, TERRACOTA][k % 3];
            const off = largo * (1 - Math.min(1, Math.max(0, crece)));
            return (
              <g key={k}>
                <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={NEGRO} strokeWidth={3.4} opacity={0.45} strokeDasharray={largo} strokeDashoffset={off} />
                <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={color} strokeWidth={1.7} opacity={0.92} strokeDasharray={largo} strokeDashoffset={off} />
              </g>
            );
          })}

          {/* clavos */}
          {clavos.map(([x, y], i) => {
            const s = spring({frame: frame - 10 - i * 0.45, fps, config: {damping: 9, stiffness: 150}});
            return (
              <g key={i} transform={`translate(${x} ${y}) scale(${Math.max(0, s)})`}>
                <circle cx={2.5} cy={4} r={8.5} fill="rgba(0,0,0,0.5)" filter="url(#sombraClavo)" />
                <circle r={7.5} fill="url(#clavo)" />
                <circle cx={-2.4} cy={-2.6} r={2.2} fill="#fff" opacity={0.85 + brillo * 0.15} />
                {brillo > 0 && <circle r={7.5 + brillo * 9} fill="none" stroke="#fff6d8" strokeWidth={1.6} opacity={brillo * 0.8} />}
              </g>
            );
          })}

          <rect width={1920} height={1080} filter="url(#grano)" opacity={0.09} style={{mixBlendMode: "multiply"}} />
          <rect width={1920} height={1080} fill="url(#viñeta)" />
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );

  return (
    <AbsoluteFill style={{background: "#2a1b10"}}>
      <AbsoluteFill style={{perspective: 2200, perspectiveOrigin: "50% 50%"}}>
        <AbsoluteFill style={{transform: `rotateX(${hoja}deg)`, transformOrigin: "50% 0%", transformStyle: "preserve-3d"}}>
          {/* mitad izquierda: puerta con bisagra en el borde izquierdo */}
          <AbsoluteFill style={{transform: `rotateY(${puertaIzq}deg)`, transformOrigin: "0% 50%", backfaceVisibility: "hidden"}}>
            {escena("inset(0 49.8% 0 0)")}
          </AbsoluteFill>
          {/* mitad derecha: puerta con bisagra en el borde derecho */}
          <AbsoluteFill style={{transform: `rotateY(${puertaDer}deg)`, transformOrigin: "100% 50%", backfaceVisibility: "hidden"}}>
            {escena("inset(0 0 0 49.8%)")}
          </AbsoluteFill>
        </AbsoluteFill>
      </AbsoluteFill>

      {/* cuenta de hilos */}
      <div style={{position: "absolute", left: 96, top: 84, fontFamily: mono, fontWeight: 700, fontSize: 30, letterSpacing: 4, color: CREMA, textShadow: "0 2px 6px rgba(0,0,0,.7)", opacity: cuentaO, transform: `perspective(900px) rotateX(${90 * (1 - giroCuenta)}deg)`, transformOrigin: "50% 100%"}}>
        HILOS {String(tendidos).padStart(3, "0")}
      </div>

      {/* título: gira sobre su eje desde abajo */}
      <div style={{position: "absolute", left: 0, right: 0, bottom: 118, padding: "0 96px", boxSizing: "border-box", textAlign: "center", transform: `perspective(1000px) rotateX(${90 * (1 - titulo)}deg)`, transformOrigin: "50% 100%", opacity: Math.min(1, Math.max(0, titulo * 1.5))}}>
        <span style={{fontFamily: archivo, fontSize: tamTit, color: CREMA, background: "rgba(23,18,13,.82)", padding: "10px 44px", borderRadius: 6, textShadow: `0 4px 0 ${TERRACOTA}`, boxShadow: "0 12px 36px rgba(0,0,0,.55)", boxDecorationBreak: "clone", WebkitBoxDecorationBreak: "clone", lineHeight: 1.35}}>
          {P.titulo}
        </span>
      </div>
      <div style={{position: "absolute", left: 0, right: 0, bottom: 62, padding: "0 96px", boxSizing: "border-box", textAlign: "center", fontFamily: mono, fontSize: 26, letterSpacing: 3, color: CREMA, opacity: datoO, textShadow: "0 2px 6px rgba(0,0,0,.8)", transform: `perspective(900px) rotateX(${90 * (1 - giroDato)}deg)`, transformOrigin: "50% 100%"}}>
        {P.dato}
      </div>
    </AbsoluteFill>
  );
};

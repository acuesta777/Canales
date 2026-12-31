import React from "react";
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, spring, Easing, Img, staticFile} from "remotion";
import {loadFont as loadSpace} from "@remotion/google-fonts/SpaceMono";
import {loadFont as loadPlex} from "@remotion/google-fonts/IBMPlexMono";

const space = loadSpace("normal", {weights: ["700"], subsets: ["latin"]}).fontFamily;
const plex = loadPlex("normal", {weights: ["400", "600"], subsets: ["latin"]}).fontFamily;

export type Plano14Props = {
  titulo: string;               // lugar de la propiedad
  tipo: string;                 // RESIDENCIA, APARTAMENTO...
  bajada: string;               // lo que se oye sobre la propiedad
  propietario: string;
  forma: "casa" | "edificio";
  foto?: string;                // foto del propietario
};

const BLANCO = "#eaf4ff";
const clamp = {extrapolateLeft: "clamp", extrapolateRight: "clamp"} as const;

export const Plano14: React.FC<Plano14Props> = (P) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  // La animación de entrada ocupa los primeros 80 frames (T = ventana de trabajo)
  const T = 72;
  const t = (a: number, b: number) =>
    interpolate(frame, [a * T, b * T], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});

  const Trazo = ({d, a, b, w = 4, color = BLANCO, op = 1}: {d: string; a: number; b: number; w?: number; color?: string; op?: number}) => (
    <path d={d} fill="none" stroke={color} strokeWidth={w} strokeLinejoin="round" strokeLinecap="round"
      pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(a, b)} opacity={t(a, b) > 0 ? op : 0} />
  );

  const casa = P.forma === "casa";
  const izq = casa ? 560 : 700, der = casa ? 1360 : 1220;
  const techo = casa ? 500 : 330, suelo = 830;

  // IMPRENTA: franjas horizontales que se imprimen de arriba abajo, alternando izquierda / derecha
  const NF = 12;
  const HF = 1080 / NF;
  const franjas = Array.from({length: NF}).map((_, i) => {
    const ini = 2 + i * 3.5;
    const p = interpolate(frame, [ini, ini + 16], [0, 1], {...clamp, easing: Easing.out(Easing.cubic)});
    const w = 1920 * p;
    const x = i % 2 === 0 ? 0 : 1920 - w;
    return <rect key={i} x={x} y={i * HF - 0.5} width={w} height={HF + 1} fill="#fff" />;
  });

  // Sello del título: cae desde muy grande
  const selloSpring = spring({frame: frame - 26, fps, config: {damping: 12, stiffness: 200, mass: 0.8}});
  const sello = frame >= 70 ? 1 : 1 + (1 - selloSpring) * 5;
  const selloOp = interpolate(frame, [26, 32], [0, 1], clamp);

  const flechasRaw = interpolate(frame, [46, 72], [0, 1], {...clamp, easing: Easing.out(Easing.bounce)});
  const flechas = frame >= 78 ? 1 : flechasRaw;
  const carga = t(0.68, 0.92);
  const flex = Math.sin(carga * Math.PI) * 16;   // la cubierta cede bajo la carga
  const cx = (izq + der) / 2;
  const tamTitulo = Math.min(96, Math.floor(1100 / (Math.max(P.titulo.length, 1) * 0.62)));
  const anchoTitulo = P.titulo.length * tamTitulo * 0.62;

  const ventanas: React.ReactNode[] = [];
  const filas = casa ? 1 : 4, cols = casa ? 2 : 3;
  for (let f = 0; f < filas; f++)
    for (let c = 0; c < cols; c++) {
      const w = casa ? 150 : 90, h = casa ? 130 : 70;
      const x = casa ? (c === 0 ? izq + 80 : der - 80 - w) : izq + 70 + c * 145;
      const y = casa ? 590 : techo + 60 + f * 105;
      const k = 0.4 + (f * cols + c) * 0.012;
      ventanas.push(<Trazo key={`${f}-${c}`} d={`M${x} ${y} h${w} v${h} h${-w} Z M${x + w / 2} ${y} v${h} M${x} ${y + h / 2} h${w}`} a={k} b={k + 0.12} w={3} />);
    }

  // Foto: de gris claro borroso a nítida
  const pf = interpolate(frame, [18, 74], [0, 1], {...clamp, easing: Easing.out(Easing.quad)});
  const fotoFiltro = pf >= 1
    ? "none"
    : `grayscale(${1 - pf}) brightness(${1 + 0.6 * (1 - pf)}) contrast(${1 - 0.5 * (1 - pf)}) blur(${(1 - pf) * 8}px)`;
  const fotoOp = interpolate(frame, [16, 26], [0, 1], clamp);

  return (
    <AbsoluteFill style={{background: "radial-gradient(circle at 45% 40%, #1c5a9e, #0a2a55)"}}>
      <svg width={1920} height={1080} viewBox="0 0 1920 1080">
        <defs>
          <pattern id="fina" width={20} height={20} patternUnits="userSpaceOnUse">
            <path d="M20 0 H0 V20" fill="none" stroke="#fff" strokeWidth={1} opacity={0.08} />
          </pattern>
          <pattern id="gruesa" width={100} height={100} patternUnits="userSpaceOnUse">
            <path d="M100 0 H0 V100" fill="none" stroke="#fff" strokeWidth={1.5} opacity={0.18} />
          </pattern>
          <filter id="manchas">
            <feTurbulence type="fractalNoise" baseFrequency="0.004" numOctaves={3} seed={7} />
            <feColorMatrix type="saturate" values="0" />
          </filter>
          <filter id="brillo" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="4" result="b" />
            <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
          </filter>
          <mask id="imprenta" maskUnits="userSpaceOnUse" x={0} y={0} width={1920} height={1080}>
            {franjas}
          </mask>
        </defs>
        <rect width={1920} height={1080} filter="url(#manchas)" opacity={0.25} style={{mixBlendMode: "soft-light"}} />
        <rect width={1920} height={1080} fill="url(#fina)" />
        <rect width={1920} height={1080} fill="url(#gruesa)" />

        <g mask="url(#imprenta)">
        <rect x={40} y={40} width={1840} height={1000} fill="none" stroke={BLANCO} strokeWidth={3} opacity={0.6} />

        <g transform={P.foto ? "translate(0 150) scale(0.8)" : undefined}>
        {/* 1. guías y eje en trazo y punto */}
        <Trazo d={`M${izq} 260 V930`} a={0.02} b={0.14} w={1.5} op={0.35} />
        <Trazo d={`M${der} 260 V930`} a={0.03} b={0.15} w={1.5} op={0.35} />
        <Trazo d={`M300 ${techo} H1620`} a={0.04} b={0.16} w={1.5} op={0.35} />
        <line x1={cx} y1={270} x2={cx} y2={920} stroke={BLANCO} strokeWidth={1.5} strokeDasharray="30 8 4 8" opacity={0.5 * t(0.06, 0.16)} />

        <g filter="url(#brillo)">
          {/* 2. terreno */}
          <Trazo d={`M180 ${suelo + 12} L${izq - 120} ${suelo} H${der + 120} L1740 ${suelo - 10}`} a={0.08} b={0.24} w={5} />
          {/* cimientos en línea oculta */}
          <path d={`M${izq + 20} ${suelo} v70 h120 v-70 M${der - 140} ${suelo} v70 h120 v-70`} fill="none" stroke={BLANCO} strokeWidth={2.5} strokeDasharray="10 8" opacity={0.7 * t(0.2, 0.3)} />
          {/* 3. estructura */}
          <Trazo d={`M${izq} ${suelo} V${techo} M${der} ${suelo} V${techo}`} a={0.18} b={0.34} w={6} />
          {casa ? (
            <>
              <path d={`M${izq - 60} ${techo} Q ${(izq + cx) / 2} ${(techo + 300) / 2 + flex} ${cx} ${300 + flex} Q ${(der + cx) / 2} ${(techo + 300) / 2 + flex} ${der + 60} ${techo}`}
                fill="none" stroke={BLANCO} strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(0.28, 0.46)} opacity={t(0.28, 0.46) > 0 ? 1 : 0} />
              <Trazo d={`M${izq} ${techo} H${der}`} a={0.3} b={0.42} />
              <Trazo d={`M${cx - 70} ${suelo} V610 H${cx + 70} V${suelo}`} a={0.36} b={0.5} />
              <Trazo d={`M${der - 190} 420 V340 H${der - 120} V462`} a={0.42} b={0.52} />
            </>
          ) : (
            <>
              <path d={`M${izq} ${techo} Q ${cx} ${techo + flex * 2} ${der} ${techo}`} fill="none" stroke={BLANCO} strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(0.3, 0.44)} opacity={t(0.3, 0.44) > 0 ? 1 : 0} />
              <Trazo d={`M${cx - 45} ${suelo} V${suelo - 100} H${cx + 45} V${suelo}`} a={0.44} b={0.56} />
            </>
          )}
          {ventanas}
        </g>

        {/* cotas sin cifras: no hay medidas reales */}
        <g stroke={BLANCO} strokeWidth={2} fill="none" opacity={t(0.46, 0.56)}>
          <path d={`M${izq} 940 H${der} M${izq} 925 v30 M${der} 925 v30 M${izq + 18} 932 L${izq} 940 l18 8 M${der - 18} 932 L${der} 940 l-18 8`} />
          <path d={`M380 ${suelo} V${casa ? 300 : techo} M365 ${suelo} h30 M365 ${casa ? 300 : techo} h30`} />
        </g>
        <g fill={BLANCO} fontFamily={plex} fontSize={24} textAnchor="middle" opacity={t(0.5, 0.6)}>
          <text x={cx} y={978}>FRENTE</text>
          <text transform={`translate(350 ${(suelo + (casa ? 300 : techo)) / 2}) rotate(-90)`}>ALTURA</text>
        </g>

        {/* círculo de detalle */}
        <g opacity={t(0.55, 0.64)}>
          <circle cx={der} cy={techo} r={70} fill="none" stroke={BLANCO} strokeWidth={2} strokeDasharray="8 6" />
          <path d={`M${der + 52} ${techo - 48} L1560 300 H1760`} fill="none" stroke={BLANCO} strokeWidth={2} />
          <text x={1565} y={288} fill={BLANCO} fontFamily={plex} fontSize={24}>DETALLE A · CUBIERTA</text>
        </g>

        {/* escala gráfica */}
        <g opacity={t(0.56, 0.66)}>
          {[0, 1, 2, 3].map((i) => <rect key={i} x={100 + i * 60} y={985} width={60} height={14} fill={i % 2 ? "none" : BLANCO} stroke={BLANCO} />)}
          <text x={100} y={975} fill={BLANCO} fontFamily={plex} fontSize={20}>ESCALA GRÁFICA</text>
        </g>

        {/* 4. remate: esfuerzos y carga que cruza */}
        <g transform={`translate(0 ${(1 - flechas) * -60})`} opacity={Math.min(1, flechas)}>
          {[0.25, 0.5, 0.75].map((k) => {
            const x = izq + (der - izq) * k, y = casa ? techo - 200 + Math.abs(k - 0.5) * 440 - 40 : techo - 40;
            return <path key={k} d={`M${x} ${y - 70} V${y} m-14 -20 l14 20 l14 -20`} fill="none" stroke="#ffd23f" strokeWidth={6} />;
          })}
          <path d={`M${izq - 20} ${suelo - 120} h-110 m22 -14 l-22 14 l22 14 M${der + 20} ${suelo - 120} h110 m-22 -14 l22 14 l-22 14`} fill="none" stroke="#ff5a5f" strokeWidth={6} />
        </g>
        <g opacity={carga > 0 && carga < 1 ? 1 : 0}>
          <rect x={izq + (der - izq) * carga - 30} y={(casa ? 250 + Math.abs(carga - 0.5) * 340 : techo - 62) + flex} width={60} height={38} fill="#ffd23f" />
        </g>
        <g opacity={Math.min(1, flechas)} fontFamily={plex} fontSize={22} fill={BLANCO}>
          <rect x={100} y={880} width={28} height={8} fill="#ff5a5f" /><text x={140} y={892}>TENSIÓN</text>
          <rect x={100} y={915} width={28} height={8} fill="#ffd23f" /><text x={140} y={927}>COMPRESIÓN</text>
        </g>

        </g>

        <text x={100} y={250} fontFamily={plex} fontSize={30} fill={BLANCO}>
          {P.bajada.slice(0, Math.round(P.bajada.length * t(0.3, 0.6)))}
        </text>

        {/* rótulo */}
        <g transform="translate(1420 890)" opacity={t(0.5, 0.6)} fontFamily={plex} fill={BLANCO}>
          <rect width={440} height={130} fill="#0a2a55" stroke={BLANCO} strokeWidth={2.5} />
          <path d="M0 45 H440 M0 88 H440" stroke={BLANCO} strokeWidth={1.5} />
          <text x={16} y={31} fontSize={24} fontWeight={600}>{P.tipo}</text>
          <text x={16} y={75} fontSize={22}>{P.propietario.toUpperCase()}</text>
          <text x={16} y={118} fontSize={20}>LÁMINA 01 · ALZADO</text>
        </g>
        </g>

        {/* título: sello que cae desde muy grande */}
        <g opacity={selloOp} transform={`translate(${100 + anchoTitulo / 2} 140) scale(${sello}) translate(${-(100 + anchoTitulo / 2)} -140)`}>
          <text x={100} y={165} fontFamily={space} fontWeight={700} fontSize={tamTitulo} fill={BLANCO}>{P.titulo.toUpperCase()}</text>
          <Trazo d={`M100 190 H${100 + anchoTitulo}`} a={0.5} b={0.6} w={5} />
          <Trazo d={`M100 202 H${100 + anchoTitulo}`} a={0.52} b={0.62} w={2} />
        </g>
      </svg>
      {P.foto ? (
        <div style={{position: "absolute", left: 1430, top: 425, padding: 14, background: "#fff", boxShadow: "0 18px 40px rgba(0,0,0,0.4)", transform: "rotate(2deg)", opacity: fotoOp}}>
          <Img src={staticFile(P.foto)} style={{display: "block", width: 400, height: 420, objectFit: "cover", objectPosition: "50% 20%", filter: fotoFiltro}} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

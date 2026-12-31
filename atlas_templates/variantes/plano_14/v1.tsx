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
  const {fps, durationInFrames: D} = useVideoConfig();
  void fps;
  void D;
  void spring;
  // a, b en FRAMES absolutos (toda la entrada termina como máximo en el frame 80)
  const t = (a: number, b: number) =>
    interpolate(frame, [a, b], [0, 1], {...clamp, easing: Easing.inOut(Easing.quad)});

  const Trazo = ({d, a, b, w = 4, color = BLANCO, op = 1}: {d: string; a: number; b: number; w?: number; color?: string; op?: number}) => (
    <path d={d} fill="none" stroke={color} strokeWidth={w} strokeLinejoin="round" strokeLinecap="round"
      pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(a, b)} opacity={t(a, b) > 0 ? op : 0} />
  );

  const casa = P.forma === "casa";
  const izq = casa ? 560 : 700, der = casa ? 1360 : 1220;
  const techo = casa ? 500 : 330, suelo = 830;

  // remate: enorme en el centro y luego retrocede a su sitio
  const retro = interpolate(frame, [10, 40], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const escalaRemate = 2.2 - 1.2 * retro;
  const flechas = 1;
  const carga = t(8, 36);
  const flex = Math.sin(carga * Math.PI) * 16;   // la cubierta cede bajo la carga
  const cx = (izq + der) / 2;
  const tamTitulo = Math.min(96, Math.floor(1100 / (Math.max(P.titulo.length, 1) * 0.62)));

  // centro de pantalla en coordenadas locales del grupo escalado
  const centroX = P.foto ? 960 / 0.8 : 960;
  const centroY = P.foto ? (540 - 150) / 0.8 : 540;

  // máquina de escribir
  const titulo = P.titulo.toUpperCase();
  const nTitulo = Math.round(titulo.length * interpolate(frame, [24, 50], [0, 1], clamp));
  const palabras = P.bajada.split(" ");
  const lineas: string[] = [];
  let actual = "";
  palabras.forEach((w) => {
    if ((actual + " " + w).trim().length > 86 && actual) {
      lineas.push(actual);
      actual = w;
    } else {
      actual = (actual + " " + w).trim();
    }
  });
  if (actual) lineas.push(actual);
  let restantes = Math.round(P.bajada.length * interpolate(frame, [44, 68], [0, 1], clamp));

  const ventanas: React.ReactNode[] = [];
  const filas = casa ? 1 : 4, cols = casa ? 2 : 3;
  for (let f = 0; f < filas; f++)
    for (let c = 0; c < cols; c++) {
      const w = casa ? 150 : 90, h = casa ? 130 : 70;
      const x = casa ? (c === 0 ? izq + 80 : der - 80 - w) : izq + 70 + c * 145;
      const y = casa ? 590 : techo + 60 + f * 105;
      const k = 34 + (f * cols + c) * 0.8;
      ventanas.push(<Trazo key={`${f}-${c}`} d={`M${x} ${y} h${w} v${h} h${-w} Z M${x + w / 2} ${y} v${h} M${x} ${y + h / 2} h${w}`} a={k} b={k + 14} w={3} />);
    }

  const bg = t(62, 80);
  const rejilla = t(60, 76);

  // foto: enorme al centro, luego retrocede
  const pf = interpolate(frame, [8, 42], [0, 1], {...clamp, easing: Easing.inOut(Easing.cubic)});
  const fotoEsc = 2.4 - 1.4 * pf;
  const fotoDx = (960 - 1644) * (1 - pf);
  const fotoDy = (540 - 649) * (1 - pf);

  const tamPropietario = Math.min(22, Math.floor(400 / (Math.max(P.propietario.length, 1) * 0.62)));
  const tamTipo = Math.min(24, Math.floor(400 / (Math.max(P.tipo.length, 1) * 0.62)));

  return (
    <AbsoluteFill style={{background: "#000"}}>
      <div style={{position: "absolute", inset: 0, background: "radial-gradient(circle at 45% 40%, #1c5a9e, #0a2a55)", opacity: bg}} />
      <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{position: "absolute", left: 0, top: 0}}>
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
        </defs>
        <rect width={1920} height={1080} filter="url(#manchas)" opacity={0.25 * bg} style={{mixBlendMode: "soft-light"}} />
        <g opacity={rejilla}>
          <rect width={1920} height={1080} fill="url(#fina)" />
          <rect width={1920} height={1080} fill="url(#gruesa)" />
        </g>
        <rect x={40} y={40} width={1840} height={1000} fill="none" stroke={BLANCO} strokeWidth={3} opacity={0.6 * t(66, 80)} />

        <g transform={P.foto ? "translate(0 150) scale(0.8)" : undefined}>
        {/* guías y eje (de los últimos) */}
        <Trazo d={`M${izq} 260 V930`} a={52} b={66} w={1.5} op={0.35} />
        <Trazo d={`M${der} 260 V930`} a={54} b={68} w={1.5} op={0.35} />
        <Trazo d={`M300 ${techo} H1620`} a={56} b={70} w={1.5} op={0.35} />
        <line x1={cx} y1={270} x2={cx} y2={920} stroke={BLANCO} strokeWidth={1.5} strokeDasharray="30 8 4 8" opacity={0.5 * t(58, 70)} />

        <g filter="url(#brillo)">
          {/* terreno */}
          <Trazo d={`M180 ${suelo + 12} L${izq - 120} ${suelo} H${der + 120} L1740 ${suelo - 10}`} a={46} b={62} w={5} />
          {/* cimientos en línea oculta */}
          <path d={`M${izq + 20} ${suelo} v70 h120 v-70 M${der - 140} ${suelo} v70 h120 v-70`} fill="none" stroke={BLANCO} strokeWidth={2.5} strokeDasharray="10 8" opacity={0.7 * t(54, 64)} />
          {/* estructura */}
          <Trazo d={`M${izq} ${suelo} V${techo} M${der} ${suelo} V${techo}`} a={40} b={56} w={6} />
          {casa ? (
            <>
              <path d={`M${izq - 60} ${techo} Q ${(izq + cx) / 2} ${(techo + 300) / 2 + flex} ${cx} ${300 + flex} Q ${(der + cx) / 2} ${(techo + 300) / 2 + flex} ${der + 60} ${techo}`}
                fill="none" stroke={BLANCO} strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(26, 44)} opacity={t(26, 44) > 0 ? 1 : 0} />
              <Trazo d={`M${izq} ${techo} H${der}`} a={32} b={46} />
              <Trazo d={`M${cx - 70} ${suelo} V610 H${cx + 70} V${suelo}`} a={30} b={44} />
              <Trazo d={`M${der - 190} 420 V340 H${der - 120} V462`} a={28} b={42} />
            </>
          ) : (
            <>
              <path d={`M${izq} ${techo} Q ${cx} ${techo + flex * 2} ${der} ${techo}`} fill="none" stroke={BLANCO} strokeWidth={6} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t(26, 44)} opacity={t(26, 44) > 0 ? 1 : 0} />
              <Trazo d={`M${cx - 45} ${suelo} V${suelo - 100} H${cx + 45} V${suelo}`} a={30} b={44} />
            </>
          )}
          {ventanas}
        </g>

        {/* cotas sin cifras: no hay medidas reales */}
        <g stroke={BLANCO} strokeWidth={2} fill="none" opacity={t(24, 36)}>
          <path d={`M${izq} 940 H${der} M${izq} 925 v30 M${der} 925 v30 M${izq + 18} 932 L${izq} 940 l18 8 M${der - 18} 932 L${der} 940 l-18 8`} />
          <path d={`M380 ${suelo} V${casa ? 300 : techo} M365 ${suelo} h30 M365 ${casa ? 300 : techo} h30`} />
        </g>
        <g fill={BLANCO} fontFamily={plex} fontSize={24} textAnchor="middle" opacity={t(28, 38)}>
          <text x={cx} y={978}>FRENTE</text>
          <text transform={`translate(350 ${(suelo + (casa ? 300 : techo)) / 2}) rotate(-90)`}>ALTURA</text>
        </g>

        {/* círculo de detalle */}
        <g opacity={t(18, 28)}>
          <circle cx={der} cy={techo} r={70} fill="none" stroke={BLANCO} strokeWidth={2} strokeDasharray="8 6" />
          <path d={`M${der + 52} ${techo - 48} L1560 300 H1760`} fill="none" stroke={BLANCO} strokeWidth={2} />
          <text x={1565} y={288} fill={BLANCO} fontFamily={plex} fontSize={21}>DETALLE A · CUBIERTA</text>
        </g>

        {/* escala gráfica */}
        <g opacity={t(22, 32)}>
          {[0, 1, 2, 3].map((i) => <rect key={i} x={100 + i * 60} y={985} width={60} height={14} fill={i % 2 ? "none" : BLANCO} stroke={BLANCO} />)}
          <text x={100} y={975} fill={BLANCO} fontFamily={plex} fontSize={20}>ESCALA GRÁFICA</text>
        </g>

        {/* remate: primero, enorme en el centro y luego retrocede */}
        <g transform={`translate(${centroX} ${centroY}) scale(${escalaRemate}) translate(${-centroX} ${-centroY})`} opacity={flechas}>
          {[0.25, 0.5, 0.75].map((k) => {
            const x = izq + (der - izq) * k, y = casa ? techo - 200 + Math.abs(k - 0.5) * 440 - 40 : techo - 40;
            return <path key={k} d={`M${x} ${y - 70} V${y} m-14 -20 l14 20 l14 -20`} fill="none" stroke="#ffd23f" strokeWidth={6} />;
          })}
          <path d={`M${izq - 20} ${suelo - 120} h-110 m22 -14 l-22 14 l22 14 M${der + 20} ${suelo - 120} h110 m-22 -14 l22 14 l-22 14`} fill="none" stroke="#ff5a5f" strokeWidth={6} />
        </g>
        <g opacity={carga > 0 && carga < 1 ? 1 : 0}>
          <rect x={izq + (der - izq) * carga - 30} y={(casa ? 250 + Math.abs(carga - 0.5) * 340 : techo - 62) + flex} width={60} height={38} fill="#ffd23f" />
        </g>
        <g opacity={t(14, 26)} fontFamily={plex} fontSize={22} fill={BLANCO}>
          <rect x={100} y={880} width={28} height={8} fill="#ff5a5f" /><text x={140} y={892}>TENSIÓN</text>
          <rect x={100} y={915} width={28} height={8} fill="#ffd23f" /><text x={140} y={927}>COMPRESIÓN</text>
        </g>

        </g>

        {/* título: máquina de escribir */}
        <g>
          <text x={100} y={165} fontFamily={space} fontWeight={700} fontSize={tamTitulo} fill={BLANCO}>{titulo.slice(0, nTitulo)}</text>
          <Trazo d={`M100 190 H${100 + P.titulo.length * tamTitulo * 0.62}`} a={50} b={62} w={5} />
          <Trazo d={`M100 202 H${100 + P.titulo.length * tamTitulo * 0.62}`} a={52} b={64} w={2} />
        </g>
        <text x={100} y={250} fontFamily={plex} fontSize={30} fill={BLANCO}>
          {lineas.map((l, i) => {
            const n = Math.max(0, Math.min(l.length, restantes));
            restantes -= l.length + 1;
            return <tspan key={i} x={100} dy={i === 0 ? 0 : 38}>{l.slice(0, n)}</tspan>;
          })}
        </text>

        {/* rótulo */}
        <g transform="translate(1420 890)" opacity={t(14, 26)} fontFamily={plex} fill={BLANCO}>
          <rect width={440} height={130} fill="#0a2a55" stroke={BLANCO} strokeWidth={2.5} />
          <path d="M0 45 H440 M0 88 H440" stroke={BLANCO} strokeWidth={1.5} />
          <text x={16} y={31} fontSize={tamTipo} fontWeight={600}>{P.tipo}</text>
          <text x={16} y={75} fontSize={tamPropietario}>{P.propietario.toUpperCase()}</text>
          <text x={16} y={118} fontSize={20}>LÁMINA 01 · ALZADO</text>
        </g>
      </svg>
      {P.foto ? (
        <div style={{position: "absolute", left: 1430, top: 425, padding: 14, background: "#fff", boxShadow: "0 18px 40px rgba(0,0,0,0.4)", transform: `translate(${fotoDx}px, ${fotoDy}px) rotate(2deg) scale(${fotoEsc})`}}>
          <Img src={staticFile(P.foto)} style={{display: "block", width: 400, height: 420, objectFit: "cover", objectPosition: "50% 20%"}} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

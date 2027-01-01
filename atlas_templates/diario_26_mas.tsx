
// ── Otras tres páginas de periódico (31-12-2026): así un video no repite siempre la misma. La foto llega ya recortada con la cara entera.
const _suave = (f: number, a: number, b: number) => interpolate(f, [a, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: (x) => 1 - Math.pow(1 - x, 3) });

/** Parte el titular en renglones y da la letra más grande que cabe en ancho × alto. `fino`: ancho medio de una letra. */
const _renglones = (texto: string, ancho: number, alto: number, fino: number, tope: number) => {
  const w = texto.split(" ");
  let mejor = { talla: 0, filas: [texto] };
  for (let n = 1; n <= Math.min(4, w.length); n++) {
    const filas: string[] = [];
    let resto = [...w];
    for (let k = n; k > 0; k--) {
      const meta = resto.join(" ").length / k;
      let fila = resto.shift() as string;
      while (resto.length > k - 1 && (fila + " " + resto[0]).length <= meta + 2) fila += " " + resto.shift();
      if (k === 1 && resto.length) fila += " " + resto.join(" ");
      filas.push(fila);
    }
    const talla = Math.min(tope, ancho / (Math.max(...filas.map((x) => x.length)) * fino), alto / (n * 1.04));
    if (talla > mejor.talla) mejor = { talla: Math.floor(talla), filas };
  }
  return mejor;
};

const _Foto: React.FC<{ src: string; pos: string; w: number; h: number; f: number }> = ({ src, pos, w, h, f }) => (
  <div style={{ width: w, height: h, overflow: "hidden", position: "relative", background: "#777", flexShrink: 0 }}>
    <Img src={staticFile(src)} style={{ width: "100%", height: "100%", objectFit: "cover", objectPosition: pos, filter: "grayscale(1) contrast(1.25)", transform: `scale(${1 + f * 0.00025})`, transformOrigin: "50% 35%" }} />
    <div style={{ position: "absolute", inset: 0, backgroundImage: "radial-gradient(circle, rgba(0,0,0,0.5) 1.3px, transparent 1.4px)", backgroundSize: "5px 5px", mixBlendMode: "multiply", opacity: 0.6 }} />
  </div>
);

const _Lineas: React.FC<{ n: number; c?: string }> = ({ n, c = "#444" }) => (
  <>{Array.from({ length: n }, (_, i) => <div key={i} style={{ height: 8, marginTop: 11, width: `${[100, 96, 99, 91, 98, 64][i % 6]}%`, background: c, opacity: 0.25 }} />)}</>
);

/** Tabloide: titular blanco enorme sobre negro y foto grande a la derecha. */
const _Tabloide: React.FC<Periodico26Props> = (P) => {
  const f = useCurrentFrame(), e = _suave(f, 0, 16), t = _suave(f, 10, 24);
  const r = _renglones(P.titular, 690, 500, 0.47, 190);
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 40%, #565656, #181818)", alignItems: "center", justifyContent: "center" }}>
      <div style={{ width: 1620, height: 920, background: "#f4f2ec", boxShadow: "0 40px 90px rgba(0,0,0,.8)", transform: `translateY(${(1 - e) * 1000}px) rotate(${1.2 - e * 0.2}deg)`, display: "flex", flexDirection: "column" }}>
        <div style={{ height: 118, display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 38px", borderBottom: "10px solid #111" }}>
          <div style={{ background: "#111", color: "#fff", fontFamily: "'Arial Black', Arial, sans-serif", fontWeight: 900, fontSize: 52, padding: "4px 24px", transform: "skewX(-8deg)" }}>PRIMERA PÁGINA</div>
          <div style={{ fontFamily: "Arial, sans-serif", fontWeight: 700, fontSize: 24, color: "#222" }}>{P.fecha}</div>
        </div>
        <div style={{ flex: 1, display: "flex" }}>
          <div style={{ width: 780, background: "#121212", padding: "40px 45px", boxSizing: "border-box", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
            <div style={{ fontFamily: "Impact, 'Arial Black', sans-serif", color: "#fff", fontSize: r.talla, lineHeight: 1.04, transform: `translateX(${(1 - t) * -120}px)`, opacity: t }}>
              {r.filas.map((x, i) => <div key={i} style={{ whiteSpace: "nowrap" }}>{x}</div>)}
            </div>
            <div style={{ fontFamily: "Arial, sans-serif", fontSize: 28, lineHeight: 1.3, color: "#ddd", borderTop: "4px solid #fff", paddingTop: 18, opacity: _suave(f, 24, 36) }}>{P.bajada}</div>
          </div>
          <_Foto src={P.foto} pos={P.posFoto} w={840} h={792} f={f} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** Recorte: un trozo de periódico arrancado, inclinado sobre una mesa oscura, con letra clásica. */
const _Recorte: React.FC<Periodico26Props> = (P) => {
  const f = useCurrentFrame(), e = _suave(f, 0, 18);
  const r = _renglones(P.titular, 740, 390, 0.72, 128);
  const borde = Array.from({ length: 41 }, (_, i) => i / 40);
  const d = (i: number) => ((i * 37) % 11) / 7;
  const orilla = [...borde.map((x, i) => `${x * 100}% ${d(i)}%`), ...borde.map((x, i) => `${100 - d(i + 5) * 0.6}% ${x * 100}%`),
    ...borde.map((x, i) => `${100 - x * 100}% ${100 - d(i + 9)}%`), ...borde.map((x, i) => `${d(i + 3) * 0.6}% ${100 - x * 100}%`)].join(", ");
  return (
    <AbsoluteFill style={{ background: "repeating-linear-gradient(92deg, #1d1d1d 0 60px, #242424 60px 63px, #1a1a1a 63px 140px)", alignItems: "center", justifyContent: "center" }}>
      <div style={{ filter: "drop-shadow(0 26px 34px rgba(0,0,0,.85))", transform: `scale(${1.5 - e * 0.5}) rotate(${-9 + e * 6.5}deg)`, opacity: Math.min(1, f / 6) }}>
        <div style={{ width: 1500, height: 800, background: "linear-gradient(120deg, #dcdad4, #f1efe9 45%, #cfcdc6)", clipPath: `polygon(${orilla})`, padding: "62px 70px", boxSizing: "border-box", display: "flex", gap: 54 }}>
          <_Foto src={P.foto} pos={P.posFoto} w={560} h={670} f={f} />
          <div style={{ flex: 1, display: "flex", flexDirection: "column" }}>
            <div style={{ fontFamily: "Georgia, serif", fontSize: 24, letterSpacing: 5, color: "#333", borderBottom: "2px solid #222", paddingBottom: 12, marginBottom: 24 }}>ARCHIVO DE PRENSA</div>
            <div style={{ fontFamily: "Georgia, 'Times New Roman', serif", fontWeight: 700, fontSize: r.talla, lineHeight: 1.04, color: "#141414" }}>
              {r.filas.map((x, i) => <div key={i} style={{ whiteSpace: "nowrap", opacity: _suave(f, 14 + i * 5, 24 + i * 5) }}>{x}</div>)}
            </div>
            <div style={{ fontFamily: "Georgia, serif", fontStyle: "italic", fontSize: 28, lineHeight: 1.35, color: "#333", marginTop: 22, opacity: _suave(f, 30, 42) }}>{P.bajada}</div>
            <div style={{ flex: 1, overflow: "hidden", marginTop: 8 }}><_Lineas n={6} /></div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};

/** Portada: una hoja alta en el centro, con más ejemplares abiertos en abanico detrás. */
const _Portada: React.FC<Periodico26Props> = (P) => {
  const f = useCurrentFrame(), e = _suave(f, 0, 18), a = _suave(f, 8, 30);
  const r = _renglones(P.titular, 850, 170, 0.72, 104);
  const hoja: React.CSSProperties = { position: "absolute", left: 495, top: 75, width: 930, height: 930, background: "#efede6", boxShadow: "0 24px 60px rgba(0,0,0,.65)" };
  return (
    <AbsoluteFill style={{ background: "radial-gradient(circle at 50% 50%, #8a8a86, #3b3b39 75%)" }}>
      {[-15, 15, -7.5, 7.5].map((g, i) => (
        <div key={i} style={{ ...hoja, background: i < 2 ? "#b5b3ac" : "#d2d0c9", transformOrigin: "50% 115%", transform: `translateY(${(1 - e) * 1100}px) rotate(${g * a}deg)`, padding: 40, boxSizing: "border-box" }}>
          <div style={{ height: 74, background: "#333", opacity: 0.55 }} /><_Lineas n={28} />
        </div>
      ))}
      <div style={{ ...hoja, transform: `translateY(${(1 - e) * 1100}px)`, padding: "26px 40px", boxSizing: "border-box", display: "flex", flexDirection: "column" }}>
        <div style={{ textAlign: "center", fontFamily: "Didot, 'Bodoni 72', Georgia, serif", fontSize: 82, lineHeight: 1, color: "#151515" }}>Portada del Día</div>
        <div style={{ borderTop: "2px solid #222", borderBottom: "2px solid #222", margin: "14px 0 18px", padding: "5px 0", textAlign: "center", fontFamily: "Georgia, serif", fontSize: 19, letterSpacing: 3, color: "#333" }}>{P.fecha}</div>
        <_Foto src={P.foto} pos={P.posFoto} w={850} h={440} f={f} />
        <div style={{ height: 180, display: "flex", flexDirection: "column", justifyContent: "center", textAlign: "center", fontFamily: "'Helvetica Neue', Arial, sans-serif", fontWeight: 900, fontSize: r.talla, lineHeight: 1.02, letterSpacing: "-1px", color: "#111", opacity: _suave(f, 16, 28) }}>
          {r.filas.map((x, i) => <div key={i} style={{ whiteSpace: "nowrap" }}>{x}</div>)}
        </div>
        <div style={{ columnCount: 3, columnGap: 24, flex: 1, overflow: "hidden" }}><_Lineas n={18} /></div>
      </div>
    </AbsoluteFill>
  );
};

export const PeriodicoVario: React.FC<Periodico26Props & { pagina: number }> = (P) => {
  const Pagina = [Periodico26, _Tabloide, _Recorte, _Portada][P.pagina] ?? Periodico26;
  return <Pagina {...P} />;
};

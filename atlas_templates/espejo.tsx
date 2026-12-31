
// Composición en espejo: lo que estaba a la izquierda queda a la derecha; textos, fotos y videos se leen derechos.
import {AbsoluteFill as _Lienzo} from "remotion";
import {useLayoutEffect as _trasPintar, useRef as _ref} from "react";
const _Espejo = ({children}: {children: any}) => {
  const raiz = _ref<HTMLDivElement>(null);
  _trasPintar(() => {
    const derecho = (e: any) => { e.style.rotate = "y 180deg"; if (e instanceof SVGElement) { e.style.transformBox = "fill-box"; e.style.transformOrigin = "center"; } };
    const ver = (padre: Element) => {
      for (const h of Array.from(padre.children) as any[]) {
        const tag = h.tagName.toLowerCase();
        const texto = h instanceof HTMLElement && h.textContent!.trim() !== "";
        if (["img", "video", "canvas", "text", "image", "foreignobject"].includes(tag) || (h instanceof HTMLElement && h.style.backgroundImage.includes("url("))) derecho(h);   // también las fotos puestas como fondo
        else if (texto && (Array.from(h.children).some((c: any) => c.textContent.trim() && getComputedStyle(c).display.startsWith("inline")) ||(h.offsetWidth > 0 && h.offsetWidth < 1700) || Array.from(h.childNodes).some((n: any) => n.nodeType === 3 && n.textContent.trim()))) derecho(h);
        else ver(h);
      }
    };
    if (!raiz.current) return;
    raiz.current.querySelectorAll<HTMLElement>("*").forEach((e) => { if (e.style.rotate === "y 180deg") e.style.rotate = ""; });
    ver(raiz.current);
  });
  return <_Lienzo ref={raiz} style={{transform: "scaleX(-1)"}}>{children}</_Lienzo>;
};

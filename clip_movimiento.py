#!/usr/bin/env python3
"""clip_movimiento.py — ¿un clip de YouTube es VIDEO de verdad o una FOTO (quieta, con zoom o con paneo) que el otro canal puso en su video?

Entre cada par de fotogramas se descuenta el movimiento de cámara (zoom, paneo, giro). En una foto no queda nada; si alguien se mueve, sí.
Medido en 101 clips del Puma (2027-01-01): fotos 0,00–0,06; video de 0,87 para arriba.

  es_foto(clip) -> True | False | None (no se pudo medir)      Caché: <carpeta del clip>/_movimiento.json
  .venv_clip/bin/python clip_movimiento.py clip.mp4 [...]      # JSON {clip: medida}
"""
import json, pathlib, subprocess, sys

RAIZ = pathlib.Path(__file__).resolve().parent
LIMITE, W, H = 0.5, 192, 108


def _medir(clip):
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = (xx - W / 2) / W, (yy - H / 2) / W

    def mover(a, p):
        x, y = xx + W * (p[0] * cx - p[1] * cy) + p[2], yy + W * (p[1] * cx + p[0] * cy) + p[3]
        ok = (x >= 1) & (x < W - 2) & (y >= 1) & (y < H - 2)
        x, y = np.clip(x, 0, W - 2), np.clip(y, 0, H - 2)
        x0, y0 = x.astype(int), y.astype(int)
        fx, fy = x - x0, y - y0
        return a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy, ok

    def sobra(a, b):
        """% de la imagen que cambió y no lo explica la cámara."""
        p = np.zeros(4, np.float32)
        for _ in range(12):
            w, ok = mover(a, p)
            gy, gx = np.gradient(w)
            j = np.stack([W * (gx * cx + gy * cy), W * (-gx * cy + gy * cx), gx, gy], -1)[ok]
            e = (b - w)[ok]
            k = 1 / (1 + (e / 8) ** 2)
            try:
                d = np.linalg.solve((j * k[:, None]).T @ j + np.eye(4) * 1e-2, (j * k[:, None]).T @ e)
            except np.linalg.LinAlgError:
                break
            p += d
            if np.abs(d).max() < 1e-3:
                break
        w, ok = mover(a, p)
        if not ok.any():
            return 100.0
        gy, gx = np.gradient(b)
        return float((np.abs(b - w)[ok] > 6 + np.hypot(gx, gy)[ok]).mean() * 100)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(clip), "-vf", f"fps=3,scale={W}:{H},gblur=1,format=gray", "-f", "rawvideo", "-"],
                       capture_output=True, check=True).stdout
    q = np.frombuffer(r, np.uint8).reshape(-1, H, W).astype(np.float32)
    if len(q) < 3:
        return None
    # el 75 %: un cambio de plano suelto (foto -> otra foto) no cuenta como movimiento, pero un clip que es mitad video, sí
    return round(float(np.percentile([sobra(a, b) for a, b in zip(q, q[1:])], 75)), 3)


def es_foto(clip):
    clip = pathlib.Path(clip)
    try:
        st, f = clip.stat(), clip.parent / "_movimiento.json"
        clave = f"{clip.name}|{st.st_size}|{int(st.st_mtime)}"
        memo = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if clave not in memo:
            r = subprocess.run([str(RAIZ / ".venv_clip" / "bin" / "python"), __file__, str(clip)], capture_output=True, text=True, timeout=120, check=True)
            v = json.loads(r.stdout.strip().splitlines()[-1])[str(clip)]
            if v is None:
                return None
            memo = {**(json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}), clave: v}
            f.write_text(json.dumps(memo), encoding="utf-8")
        return memo[clave] < LIMITE
    except Exception as e:
        print(f"  ⚠ no pude medir si {clip.name} es foto o video ({str(e)[:80]}): se trata como video", flush=True)
        return None


if __name__ == "__main__":
    print(json.dumps({c: _medir(c) for c in sys.argv[1:]}))

#!/usr/bin/env python3
"""
build_clips_order_nicolasito.py

Lógica de clips_order para Nicolasito Maduro:
- Fotos animadas (grandes G + chicas alternadas) van primero hasta min ~2-3
- Después del min 3: cada 30s ~= cada 6 clips YT → insertar 1 foto
- Final del video: termina con fotos animadas (últimas ~8-10)
"""
import json, pathlib, random

CARPETA = pathlib.Path("riqueza/nicolasito_maduro")
FOTOS_DIR = CARPETA / "clips" / "fotos"
YT_DIR = CARPETA / "clips"

# --- Recopilar fotos animadas ---
fotos_grandes = sorted(FOTOS_DIR.glob("foto_g_*.mp4"))
fotos_chicas  = sorted(FOTOS_DIR.glob("foto_[0-9]*.mp4"))

print(f"Fotos grandes: {len(fotos_grandes)}")
print(f"Fotos chicas:  {len(fotos_chicas)}")

# Alternar chica/grande: chica, grande, chica, grande, chica, chica...
fotos_alternadas = []
gi = 0  # índice grandes
for i, chica in enumerate(fotos_chicas):
    fotos_alternadas.append(chica.name)
    if gi < len(fotos_grandes):
        fotos_alternadas.append(fotos_grandes[gi].name)
        gi += 1
# Agregar grandes restantes si quedan
while gi < len(fotos_grandes):
    fotos_alternadas.append(fotos_grandes[gi].name)
    gi += 1

print(f"Total fotos alternadas: {len(fotos_alternadas)}")

# --- Recopilar clips YT ---
yt_clips = sorted([
    f.name for f in YT_DIR.glob("clip_*.mp4")
])
random.shuffle(yt_clips)
print(f"Clips YT: {len(yt_clips)}")

# --- Construir clips_order ---
#
# Estructura:
#   [INTRO: primeras N fotos hasta ~min 2.5 = 30 clips de 5s]
#   Después: por cada 6 clips YT (~30s), 1 foto intercalada
#   Final: últimas 8 fotos

CLIPS_5S_HASTA_MIN3 = 30  # 30 clips × 5s = 150s = 2.5 min
FOTOS_FINAL = 8
YT_POR_FOTO = 6  # cada 30s un foto (6 clips × 5s)

# Fotos de intro (primeras hasta min 3)
n_fotos_intro = min(CLIPS_5S_HASTA_MIN3, len(fotos_alternadas) // 3)
fotos_intro = fotos_alternadas[:n_fotos_intro]
fotos_mid   = fotos_alternadas[n_fotos_intro:-FOTOS_FINAL] if len(fotos_alternadas) > n_fotos_intro + FOTOS_FINAL else []
fotos_fin   = fotos_alternadas[-FOTOS_FINAL:] if len(fotos_alternadas) >= FOTOS_FINAL else fotos_alternadas[n_fotos_intro:]

order = list(fotos_intro)

# Cuerpo: YT intercalado con fotos cada 30s
foto_mid_idx = 0
yt_idx = 0
while yt_idx < len(yt_clips) - len(fotos_fin) * YT_POR_FOTO:
    # Agregar 6 clips YT
    batch = yt_clips[yt_idx:yt_idx + YT_POR_FOTO]
    order.extend(batch)
    yt_idx += YT_POR_FOTO
    # Agregar 1 foto mid si quedan
    if foto_mid_idx < len(fotos_mid):
        order.append(fotos_mid[foto_mid_idx])
        foto_mid_idx += 1

# Clips YT restantes antes del final
order.extend(yt_clips[yt_idx:])

# Final: fotos animadas
order.extend(fotos_fin)

print(f"clips_order total: {len(order)}")
print(f"  - Fotos intro: {len(fotos_intro)}")
print(f"  - Fotos mid:   {foto_mid_idx}")
print(f"  - Fotos fin:   {len(fotos_fin)}")
print(f"  - Clips YT:    {len(yt_clips)}")

# --- Escribir metadata.json ---
meta_path = CARPETA / "metadata.json"
meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
meta["clips_order"] = order
meta["deleted_yt_clips"] = {}
meta["rejected_yt_clips"] = {}
meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
print(f"\n✓ metadata.json actualizado con clips_order ({len(order)} entradas)")

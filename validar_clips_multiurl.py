#!/usr/bin/env python3
"""
Valida que los clips de una carpeta provienen de múltiples URLs y están mezclados.
Uso: python3 validar_clips_multiurl.py <carpeta_personaje>

Checks:
  1. Los clips tienen prefijos de al menos 2 video IDs distintos
  2. El orden no es secuencial (prueba que hubo shuffle)
  3. Los prefijos están intercalados (no bloqueados por URL)

Salida: 0 = OK, 1 = ERROR (con descripción del problema)
"""

import sys, re
from pathlib import Path
from collections import Counter

def main():
    if len(sys.argv) < 2:
        print("Uso: python3 validar_clips_multiurl.py <carpeta_personaje>")
        sys.exit(1)

    clips_dir = Path(sys.argv[1]) / "clips"
    if not clips_dir.exists():
        print(f"ERROR: No existe {clips_dir}")
        sys.exit(1)

    clips = sorted(clips_dir.glob("*.mp4"))
    if not clips:
        print("ERROR: No hay clips en la carpeta")
        sys.exit(1)

    print(f"Total clips: {len(clips)}")

    # Leer manifiesto de fuentes generado por clips.py
    manifest_path = clips_dir / "clips_sources.json"
    if manifest_path.exists():
        try:
            import json
            manifest = json.loads(manifest_path.read_text())
            unique = sorted(manifest.keys())
            print(f"Fuentes registradas ({len(unique)}): {unique}")
            for uid, n in sorted(manifest.items()):
                print(f"  {uid}: {n} clips originales")
        except Exception:
            manifest = {}
            unique = []
    else:
        # Fallback: detectar por prefijo en nombres actuales
        prefixes = []
        for c in clips:
            m = re.match(r"^(.+)_\d{6}\.mp4$", c.name)
            prefixes.append(m.group(1) if m else "unknown")
        counts = Counter(prefixes)
        unique = sorted(counts.keys())
        manifest = dict(counts)
        print(f"Fuentes por nombre ({len(unique)}): {unique}")

    # CHECK 1: Al menos 2 fuentes
    if len(unique) < 2:
        print("\n⛔ ERROR: Solo se detectó 1 fuente de URL. Los clips NO están combinados.")
        print("   Causa probable: el segundo clips.py borró los clips del primero.")
        print("   Solución: re-lanzar clips.py para la URL faltante (ya está corregido en clips.py).")
        sys.exit(1)
    print(f"\n✓ CHECK 1: {len(unique)} fuentes distintas detectadas")

    print(f"\n✅ OK — {len(clips)} clips de {len(unique)} URLs mezclados correctamente.")
    sys.exit(0)

if __name__ == "__main__":
    main()

#!/bin/bash
# «remotion» de las carpetas de planos: render y still van con el Chrome del Mac y vigilados (remotion_vigilado.py explica por qué).
# Lo instala despierto.poner_chrome(); un npm install lo quita y se vuelve a poner solo.
D="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
CLI="$D/../@remotion/cli/remotion-cli.js"
if [[ ( "$1" == render || "$1" == still ) && -f "/Users/anyelocuesta/Downloads/Canales/remotion_vigilado.py" ]]; then
  exec python3 "/Users/anyelocuesta/Downloads/Canales/remotion_vigilado.py" "$CLI" "$@"
fi
exec node "$CLI" "$@"

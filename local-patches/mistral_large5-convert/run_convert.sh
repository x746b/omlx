#!/bin/zsh
# Run the saved convert.py against the installed oMLX, then fix config.json for the merged loader.
# Usage: run_convert.sh --src <official Mistral dir> --dst <new MLX dir> [--trunk-bits 8|16] [--no-mtp]
set -euo pipefail
HERE=${0:A:h}
PY=${OMLX_PY:-/opt/homebrew/opt/omlx/libexec/bin/python3}  # override with OMLX_PY=...
"$PY" -I -c '
import importlib.util, sys
name = "omlx.patches.mistral_large5.convert"   # imported as part of the installed package (relative imports)
spec = importlib.util.spec_from_file_location(name, sys.argv[1])
mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod; spec.loader.exec_module(mod)
sys.argv = ["convert"] + sys.argv[2:]; mod.main()
' "$HERE/convert.py" "$@"
DST=""; prev=""; for a in "$@"; do [[ $prev == --dst ]] && DST=$a; prev=$a; done
python3 -I "$HERE/fix_quant_config.py" "$DST"

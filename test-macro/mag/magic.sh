#!/usr/bin/env bash
# Usage: ./mag/magic.sh frame | gui | export
set -euo pipefail
cd "$(dirname "$0")"
source ../env.sh
[ -f "$MAGICRC" ] || { echo "Magic rc not found: $MAGICRC"; exit 1; }
case "${1:-}" in
  frame)  magic -dnull -noconsole -rcfile "$MAGICRC" < draw_frame.tcl ;;
  export) magic -dnull -noconsole -rcfile "$MAGICRC" < export_macro.tcl ;;
  gui)    magic -d "${MAGIC_DISPLAY:-XR}" -rcfile "$MAGICRC" dummy_macro ;;
  *) echo "usage: $0 frame | gui | export"; echo "(if 'gui' errors about OpenGL: MAGIC_DISPLAY=X11 $0 gui)";;
esac

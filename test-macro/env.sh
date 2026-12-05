#!/usr/bin/env bash
# Usage:  source ./env.sh      (from the project root)
export PDK="${PDK:-sky130A}"

# Find the PDK if PDK_ROOT is not already set correctly
if [ -z "${PDK_ROOT:-}" ] || [ ! -d "$PDK_ROOT/$PDK" ]; then
  for d in "$HOME/.ciel" "$HOME/.volare" /foss/pdks /usr/local/share/pdk /usr/share/pdk "$HOME/pdk"; do
    if [ -d "$d/$PDK" ]; then export PDK_ROOT="$d"; break; fi
  done
fi

export PROJ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export MAGICRC="${PDK_ROOT:-/nonexistent}/$PDK/libs.tech/magic/${PDK}.magicrc"
export NETGEN_SETUP="${PDK_ROOT:-/nonexistent}/$PDK/libs.tech/netgen/${PDK}_setup.tcl"

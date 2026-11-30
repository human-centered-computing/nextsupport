#!/usr/bin/env bash
set -euo pipefail
config="${NEXTCONFIG_DIR:-$(cd "$(dirname "$0")/.." && pwd)/nextconfig}"
if [[ ! -f "$config/harran.edu.tr/NextSupport/run.sh" ]]; then echo "Clone human-centered-computing/nextconfig beside this repository or set NEXTCONFIG_DIR." >&2; exit 1; fi
exec bash "$config/harran.edu.tr/NextSupport/run.sh" "$@"

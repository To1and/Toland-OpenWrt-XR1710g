#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tree=$(realpath "${1:?Prepared OpenWrt tree required}")
variant=${XR_PROFILE:-$(sed -n 's/^profile=//p' "$tree/files/etc/xr-build")}
out=$(realpath -m "${2:-$root/out}")
jobs=${JOBS:-$(nproc)}
cd "$tree"
"$root/scripts/check-config.sh" "$tree"
make -j"$jobs" download
make -j"$jobs" || make -j1 V=s
python3 "$root/scripts/verify.py" "$tree" "$out"
python3 "$root/tests/check-variant.py" "$tree" "$out" "$variant"

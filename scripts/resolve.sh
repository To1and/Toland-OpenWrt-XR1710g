#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
case "${1:-main}" in
    main) rev=$(git ls-remote https://github.com/openwrt/openwrt.git refs/heads/main | cut -f1) ;;
    locked) rev=$(cat "$root/config/openwrt.ref") ;;
    *) rev="$1" ;;
esac
[[ "$rev" =~ ^[0-9a-f]{40}$ ]] || { echo "Invalid upstream commit" >&2; exit 2; }
printf '%s\n' "$rev"

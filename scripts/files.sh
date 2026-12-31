#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tree=$(realpath "${1:?Supply an OpenWrt build tree}")
profile=${2:-tuned}
[[ -f "$tree/target/linux/airoha/image/an7581.mk" ]]
mkdir -p "$tree/files"
cp -a "$root/files/." "$tree/files/"
if [[ "$profile" == performance ]]; then
    cp -a "$root/profiles/performance/." "$tree/files/"
fi
{
    echo 'Toland-OpenWrt-XR1710g'
    echo "profile=$profile"
    echo "openwrt=$(git -C "$tree" rev-parse HEAD)"
    echo "nikki=$(git -C "$tree/feeds/nikki" rev-parse HEAD)"
    echo "hardware=$(sha256sum "$root/hardware/SHA256SUMS" | cut -c1-16)"
    if [[ "$profile" == performance ]]; then
        echo "performance=$(sha256sum "$root/hardware/performance/SHA256SUMS" | cut -c1-16)"
        echo 'fresh_lan=lan2 lan3 wan'
        echo 'fresh_wan=lan4'
    fi
} > "$tree/files/etc/xr-build"

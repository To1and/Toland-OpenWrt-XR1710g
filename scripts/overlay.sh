#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tree=$(realpath "${1:?Supply the OpenWrt tree}")
profile=${2:-tuned}
case "$profile" in tuned|baseline) ;; *) exit 2 ;; esac
cd "$tree"
git diff --quiet HEAD -- target/linux/airoha || { echo "Use a fresh OpenWrt checkout"; exit 1; }
test -f target/linux/airoha/dts/an7581-gemtek_xr1710g-ubi.dts
grep -qx 'KERNEL_PATCHVER:=6.18' target/linux/airoha/Makefile || { echo "Re-evaluate kernel series"; exit 1; }
grep -qx 'define Device/gemtek_xr1710g-ubi' target/linux/airoha/image/an7581.mk
if [[ "$profile" = tuned ]]; then
    (cd "$root/hardware" && sha256sum -c SHA256SUMS)
    patches=target/linux/airoha/patches-6.18
    if compgen -G "$patches/98[01]*" >/dev/null; then echo "Review patch numbering"; exit 1; fi
    git apply --check "$root/hardware/xr1710g-dts.diff"
    git apply "$root/hardware/xr1710g-dts.diff"
    cp "$root"/hardware/*.patch "$patches/"
fi

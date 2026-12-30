#!/usr/bin/env bash
set -euo pipefail
cd "${1:?OpenWrt build directory required}"
grep -qx 'CONFIG_TARGET_PROFILE="DEVICE_gemtek_xr1710g-ubi"' .config
for pkg in nikki mihomo-meta luci-app-nikki luci-i18n-nikki-zh-cn tailscale luci-app-tailscale-community luci-i18n-tailscale-community-zh-cn kmod-inet-diag kmod-nft-tproxy kmod-nft-socket kmod-tun kmod-dummy luci-ssl kmod-mt7996e rtl826x-firmware airoha-en7581-mt7996-npu-firmware; do
    grep -Fxq "CONFIG_PACKAGE_$pkg=y" .config || { echo "Missing $pkg in .config"; exit 1; }
done
if grep -Eq '^CONFIG_PACKAGE_(sing-box|mihomo-alpha)=y$' .config; then echo "Unexpected alternate core"; exit 1; fi

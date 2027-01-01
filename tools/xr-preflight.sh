#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Run via SSH on the *current* OpenWrt. Read metadata only, never flash.
set -u
root=
target=gemtek,xr1710g-ubi
review=0
issue() { printf 'CHECK %s\n' "$1"; review=1; }
read_attr() { cat "$1" 2>/dev/null || :; }
printf '%s\n' 'XR1710G 只读检查。请勿根据本结果直接刷机。'
[ -r "$root/etc/openwrt_release" ] && [ -x "$root/sbin/sysupgrade" ] ||
    issue '未确认 OpenWrt 升级环境'
# A recovery initramfs can present the same device tree and UBI volumes.
awk '$2 == "/rom" && $3 == "squashfs" { rom=1 }
     $2 == "/" && $3 == "overlay" { overlay=1 }
     END { exit !(rom && overlay) }' "$root/proc/mounts" 2>/dev/null ||
    issue '未确认常规 SquashFS 和 overlay 挂载，可能处于救援或自定义系统'
if [ "$(read_attr "$root/tmp/sysinfo/board_name")" = "$target" ]; then
    echo "board=$target"
else
    issue 'board_name 缺失或不匹配 gemtek,xr1710g-ubi'
fi
dt="$root/proc/device-tree/compatible"
if [ -r "$dt" ] && [ "$(tr '\000' '\n' < "$dt" | head -n 1)" = "$target" ]; then
    echo "dt_compatible=$target"
else
    issue '运行中设备树的首个 compatible 缺失或不匹配'
fi

# an7581-gemtek-common.dtsi. MTD sysfs exposes decimal byte counts.
ubi_mtd=
partition() {
    label=$1
    found=0
    for entry in "$root"/sys/class/mtd/mtd[0-9]*; do
        [ "$(read_attr "$entry/name")" = "$label" ] || continue
        found=$((found+1))
        if [ "$(read_attr "$entry/offset")" != "$2" ] || [ "$(read_attr "$entry/size")" != "$3" ]; then
            issue "MTD $label 偏移或大小无法核实"
        elif [ "$label" = ubi ]; then
            ubi_mtd=${entry##*/mtd}
        fi
    done
    [ "$found" = 1 ] || issue "MTD $label 缺失或重复"
}
partition vendor 0 6291456
partition chainloader 6291456 1048576
partition ubi 7340032 460324864
partition reserved_bmt 467664896 69206016

# Restrict the volume check to the UBI device bound to the matched MTD.
device=
count=0
for entry in "$root"/sys/class/ubi/ubi[0-9]*; do
    [ -n "$ubi_mtd" ] && [ "$(read_attr "$entry/mtd_num")" = "$ubi_mtd" ] || continue
    device=$entry
    count=$((count+1))
done
if [ "$count" = 1 ]; then
    echo 'ubi_offset=0x700000 ubi_size=0x1b700000'
    [ "$(read_attr "$device/ro_mode")" = 0 ] || issue 'UBI 处于只读模式或状态未知'
    for volume in ubootenv ubootenv2 fit factory; do
        n=0
        for name in "$device"_[0-9]*/name; do
            [ "$(read_attr "$name")" = "$volume" ] && n=$((n+1))
        done
        [ "$n" = 1 ] || issue "UBI 卷 $volume 缺失或重复"
    done
else
    issue '无法确认 ubi 分区对应的唯一 UBI 设备'
fi

# Avoid printing custom interface names, IPs, MACs, credentials or identifiers.
get_device() { uci -q get "network.$1.device" 2>/dev/null || :; }
member() { [ -e "$root/sys/class/net/br-lan/brif/$1" ]; }
layout=unknown
uplink=$(get_device wan)
v6=$(get_device wan6)
if [ "$(get_device lan)" = br-lan ] && member lan2 && member lan3 &&
    [ -d "$root/sys/class/net/wan" ] && [ -d "$root/sys/class/net/lan4" ]; then
    if [ "$uplink" = wan ] && member lan4 && ! member wan; then
        layout=original
    elif [ "$uplink" = lan4 ] && member wan && ! member lan4; then
        layout=performance
    fi
fi
case "$v6" in ''|@wan|"$uplink") ;; *) layout=unknown ;; esac
printf 'current_layout=%s\n' "$layout"
[ "$layout" != unknown ] || issue '请人工核对当前 WAN、WAN6、VLAN 和 LAN 网桥'
if [ "$review" != 0 ]; then
    echo 'result=review 请暂停升级，先核对以上项目。'
    exit 1
fi
echo 'result=metadata_match 仅已检查的标识和布局相符。'
echo '仍需确认引导、分区与校准备份、恢复路径及具体镜像兼容性。'

#!/usr/bin/env bash
# Standalone fixtures. Optionally pass an interpreter, e.g. qemu-aarch64 -L ... busybox ash.
set -euo pipefail
base=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
if (( $# == 0 )); then set -- sh; fi
shell=("$@")
sed 's|^root=$|root=./fixture|' "$base/tools/xr-preflight.sh" > check.sh
export PATH="$tmp/bin:$PATH"
net=fixture/sys/class/net
mtd=fixture/sys/class/mtd
ubi=fixture/sys/class/ubi
bridge=$net/br-lan/brif
mkdir -p bin fixture/{etc,sbin,tmp/sysinfo,proc/device-tree} "$bridge" "$net"/{wan,lan2,lan3,lan4} "$ubi/ubi2"
printf '%s\n' gemtek,xr1710g-ubi > fixture/tmp/sysinfo/board_name
printf 'gemtek,xr1710g-ubi\0airoha,an7581\0' > fixture/proc/device-tree/compatible
printf '%s\n' '/dev/root /rom squashfs ro 0 0' 'overlayfs:/overlay / overlay rw 0 0' > fixture/proc/mounts
touch fixture/etc/openwrt_release "$bridge"/{lan2,lan3,lan4}
cat > fixture/sbin/sysupgrade <<'MOCK'
#!/bin/sh
touch unexpected
exit 1
MOCK
cat > bin/uci <<'MOCK'
#!/bin/sh
case "$*" in
    '-q get network.lan.device') echo br-lan ;;
    '-q get network.wan.device') echo "${WAN:-wan}" ;;
    '-q get network.wan6.device') echo "${V6:-@wan}" ;;
    *) touch unexpected; exit 1 ;;
esac
MOCK
chmod +x bin/uci fixture/sbin/sysupgrade
part() {
    mkdir -p "$mtd/mtd$1"
    echo "$2" > "$mtd/mtd$1/name"
    echo "$3" > "$mtd/mtd$1/offset"
    echo "$4" > "$mtd/mtd$1/size"
}
part 1 vendor 0 6291456
part 2 chainloader 6291456 1048576
part 3 ubi 7340032 460324864
part 4 reserved_bmt 467664896 69206016
echo 3 > "$ubi/ubi2/mtd_num"
echo 0 > "$ubi/ubi2/ro_mode"
id=0
for name in ubootenv ubootenv2 fit factory personal-data; do
    mkdir -p "$ubi/ubi2_$id"
    echo "$name" > "$ubi/ubi2_$id/name"
    id=$((id+1))
done
check() {
    local status=0
    "${shell[@]}" check.sh > report || status=$?
    if [[ "$status" != "$1" ]] || ! grep -Fq "$2" report ||
        grep -Fq 'personal-data' report || [[ -e unexpected ]]; then
        cat report
        echo "Expected $1 and $2, got $status" >&2
        exit 1
    fi
    if [[ "$status" == 0 ]]; then grep -q '^result=metadata_match ' report
    else grep -q '^result=review ' report; fi
}
check 0 current_layout=original
mv fixture/proc/mounts saved-mounts
echo 'tmpfs / tmpfs rw 0 0' > fixture/proc/mounts
check 1 'CHECK 未确认常规 SquashFS'
mv saved-mounts fixture/proc/mounts
mv "$bridge/lan4" "$bridge/wan"
export WAN=lan4
check 0 current_layout=performance
V6=wan check 1 current_layout=unknown
touch "$bridge/lan4"
check 1 current_layout=unknown
rm "$bridge/lan4"
echo 1 > "$ubi/ubi2/ro_mode"
check 1 'CHECK UBI'
echo 0 > "$ubi/ubi2/ro_mode"
mv "$ubi/ubi2_3" "$ubi/ubi0_3"
check 1 'CHECK UBI 卷 factory'
mv "$ubi/ubi0_3" "$ubi/ubi2_3"
echo 5 > "$ubi/ubi2/mtd_num"
check 1 'CHECK 无法确认'
echo 3 > "$ubi/ubi2/mtd_num"
echo 0 > "$mtd/mtd3/offset"
check 1 'CHECK MTD ubi'
echo 7340032 > "$mtd/mtd3/offset"
echo 0 > "$mtd/mtd3/size"
check 1 'CHECK MTD ubi'
echo 460324864 > "$mtd/mtd3/size"
part 6 ubi 7340032 460324864
check 1 'CHECK MTD ubi 缺失或重复'
mv "$mtd/mtd6" extra
printf 'wrong\0gemtek,xr1710g-ubi\0' > fixture/proc/device-tree/compatible
check 1 'CHECK 运行中设备树'
printf 'gemtek,xr1710g-ubi\0' > fixture/proc/device-tree/compatible
echo personal-data > fixture/tmp/sysinfo/board_name
check 1 'CHECK board_name'
rm fixture/tmp/sysinfo/board_name
check 1 'CHECK board_name'
echo 'PASS: XR1710G preflight on two port layouts and 12 mismatch cases'

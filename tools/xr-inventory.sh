#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Additional metadata for an independently identified XR1710G. Never evaluate release files.
set -u
root=
read_attr() { cat "$1" 2>/dev/null || :; }
number() {
    value=$(read_attr "$1")
    case "$value" in ''|*[!0-9]*) printf '?' ;; *) printf '%s' "$value" ;; esac
}
present() { if [ -e "$1" ]; then printf yes; else printf no; fi; }
first_string() { tr '\000' '\n' < "$1" 2>/dev/null | head -n 1; }

target=gemtek,xr1710g-ubi
dt="$root/proc/device-tree"
if [ "$(read_attr "$root/tmp/sysinfo/board_name")" != "$target" ] ||
    [ ! -r "$dt/compatible" ] || [ "$(first_string "$dt/compatible")" != "$target" ]; then
    echo 'CHECK 未确认目标板及设备树，停止扩展采集。'
    exit 1
fi
printf 'board=%s\n' "$target"
case "$(first_string "$dt/model" 2>/dev/null)" in
    'Gemtek XR1710G (UBI)') echo 'model=Gemtek XR1710G (UBI)' ;;
    'Gemtek XR1710G') echo 'model=Gemtek XR1710G' ;;
    *) echo 'model=unconfirmed' ;;
esac
# This is a reported version, not proof of the installed loader or a recovery path.
if [ -r "$dt/chosen/u-boot,version" ]; then
    first_string "$dt/chosen/u-boot,version" | awk -F- '
    NF == 5 && $1 == "XR1710G" && $2 ~ /^20[0-9][0-9]$/ &&
    $3 ~ /^[0-9][0-9]?$/ && $4 ~ /^[0-9][0-9]?$/ &&
    length($5) == 13 && $5 ~ /^g[0-9a-f]+$/ {print "reported_uboot=" $0}'
fi
# Print only recognized release fields. Do not source arbitrary shell or dump ubus.
release="$root/etc/openwrt_release"
if [ -r "$release" ]; then
    awk -F"'" '
    $1=="DISTRIB_ID=" && $2 ~ /^(OpenWrt|ImmortalWrt|iStoreOS)$/ {print "distribution=" $2}
    $1=="DISTRIB_ID=" && $2=="ImmortalWrt naoki66 XR1710G" {naoki=1; print "distribution=" $2}
    naoki && $1=="DISTRIB_RELEASE=" && length($2)==17 &&
        $2 ~ /^20[0-9]+-[0-9a-f]+$/ && index($2,"-")==9 {print "release=" $2}
    $1=="DISTRIB_RELEASE=" && $2 ~ /^(SNAPSHOT|[0-9]+\.[0-9]+(\.[0-9]+)?(-rc[0-9]+|-SNAPSHOT)?)$/ {print "release=" $2}
    $1=="DISTRIB_REVISION=" && $2 ~ /^r[0-9]+-[0-9a-f]+$/ {print "revision=" $2}
    $1=="DISTRIB_TARGET=" && $2=="airoha/an7581" {print "target=" $2}
    ' "$release"
fi
awk -F'[-+ ]' '$1 ~ /^[0-9]+\.[0-9]+\.[0-9]+$/ {print "kernel=" $1}' "$root/proc/sys/kernel/osrelease" 2>/dev/null
awk '/^processor[[:space:]]*:/ {n++} /^CPU part[[:space:]]*:[[:space:]]*0xd03$/ {a++}
     END {if (n) print "cpus=" n, "cortex_a53_parts=" a+0}' "$root/proc/cpuinfo" 2>/dev/null
awk '$1=="MemTotal:" && $2 ~ /^[0-9]+$/ {print "mem_total_kib=" $2}' "$root/proc/meminfo" 2>/dev/null

# No raw partition reads, boot environment access or full kernel command line.
printf 'fit0=%s ' "$(present "$root/dev/fit0")"
awk '{for(i=1;i<=NF;i++){if($i=="ubi.block=0,fit") fit=1; if($i=="root=/dev/fit0") rootfit=1}}
     END {print "ubi_block_0_fit=" fit+0, "root_fit0=" rootfit+0}' "$root/proc/cmdline" 2>/dev/null || echo 'cmdline=unknown'
disk="$dt/chosen/rootdisk"
matches=0
for part in "$root"/sys/class/mtd/mtd[0-9]*; do
    [ -d "$part" ] || continue
    id=${part##*/mtd}
    case "$id" in ''|*[!0-9]*) continue ;; esac
    name=$(read_attr "$part/name")
    case "$name" in vendor|chainloader|ubi|reserved_bmt) ;; *) name=other ;; esac
    printf 'mtd%s %s offset=%s size=%s erase=%s bad_blocks=%s ecc_failures=%s corrected_bits=%s\n' \
        "$id" "$name" "$(number "$part/offset")" "$(number "$part/size")" \
        "$(number "$part/erasesize")" "$(number "$part/bad_blocks")" "$(number "$part/ecc_failures")" \
        "$(number "$part/corrected_bits")"
    [ "$name" = ubi ] && [ -r "$disk" ] || continue
    for vol in "$part"/of_node/volumes/*; do
        [ -r "$vol/volname" ] && [ "$(first_string "$vol/volname")" = fit ] || continue
        [ -r "$vol/phandle" ] && cmp -s "$disk" "$vol/phandle" 2>/dev/null || continue
        [ "$(wc -c < "$disk")" -eq 4 ] && matches=$((matches + 1))
    done
done
printf 'rootdisk_ubi_fit_matches=%s\n' "$matches"
for node in "$root"/sys/class/ubi/ubi[0-9]*; do
    [ -d "$node" ] || continue
    id=${node##*/ubi}
    case "$id" in ''|*[!0-9_]*) continue ;; esac
    if [ -r "$node/mtd_num" ]; then
        printf 'ubi%s mtd=%s ro=%s leb_size=%s total_leb=%s free_leb=%s bad_peb=%s\n' \
            "$id" "$(number "$node/mtd_num")" "$(number "$node/ro_mode")" \
            "$(number "$node/eraseblock_size")" "$(number "$node/total_eraseblocks")" \
            "$(number "$node/avail_eraseblocks")" "$(number "$node/bad_peb_count")"
    elif [ -r "$node/name" ]; then
        name=$(read_attr "$node/name")
        case "$name" in ubootenv|ubootenv2|fit|factory|recovery|rootfs_data|rootfs) ;; *) name=other ;; esac
        printf 'ubi%s %s bytes=%s reserved_leb=%s corrupted=%s update_marker=%s\n' \
            "$id" "$name" "$(number "$node/data_bytes")" "$(number "$node/reserved_ebs")" \
            "$(number "$node/corrupted")" "$(number "$node/upd_marker")"
    fi
done

for iface in lan wan wan6; do
    dev=$(uci -q get "network.$iface.device" 2>/dev/null || :)
    proto=$(uci -q get "network.$iface.proto" 2>/dev/null || :)
    case "$dev" in br-lan|wan|lan2|lan3|lan4|@wan) ;; *) dev=custom_or_unset ;; esac
    case "$proto" in static|dhcp|dhcpv6|pppoe|none) ;; *) proto=custom_or_unset ;; esac
    printf 'configured_%s device=%s proto=%s\n' "$iface" "$dev" "$proto"
done
for port in wan lan2 lan3 lan4; do
    net="$root/sys/class/net/$port"
    printf '%s br_lan=%s carrier=%s speed_mbps=%s mtu=%s\n' "$port" \
        "$(present "$root/sys/class/net/br-lan/brif/$port")" "$(number "$net/carrier")" \
        "$(number "$net/speed")" "$(number "$net/mtu")"
done
# Compare local netdevs without emitting addresses. A match does not imply
# bridge membership. The DSA conduit is identified independently via iflink.
same_mac() {
    awk -F: '
        NF != 6 || $0 == "00:00:00:00:00:00" || $1 !~ /^[[:xdigit:]][02468aAcCeE]$/ {bad=1}
        {for (i=1; i<=NF; i++) if ($i !~ /^[[:xdigit:]][[:xdigit:]]$/) bad=1}
        NR==1 {first=tolower($0)}
        END {if (bad || NR!=2) print "?"; else print (first==tolower($0) ? "yes" : "no")}
    ' <<EOF
$(read_attr "$root/sys/class/net/$1/address")
$(read_attr "$root/sys/class/net/$2/address")
EOF
}
for port in eth0 lan2 lan3 lan4 wan br-lan; do
    net="$root/sys/class/net/$port"
    printf 'mac_check=%s ifindex=%s iflink=%s assign_type=%s same_as_eth0=%s same_as_bridge=%s\n' \
        "$port" "$(number "$net/ifindex")" "$(number "$net/iflink")" \
        "$(number "$net/addr_assign_type")" "$(same_mac "$port" eth0)" "$(same_mac "$port" br-lan)"
done
for module in airoha_eth airoha_npu mt76 mt7996e realtek fitblk; do
    printf 'sys_module_%s=%s\n' "$module" "$(present "$root/sys/module/$module")"
done
for script in platform.sh fit.sh nand.sh fwtool.sh sysupgrade validate_firmware_image; do
    case "$script" in
        sysupgrade) file="$root/sbin/$script" ;;
        validate_firmware_image) file="$root/usr/libexec/$script" ;;
        *) file="$root/lib/upgrade/$script" ;;
    esac
    [ -r "$file" ] || continue
    sha256sum "$file" 2>/dev/null | awk -v file="$script" 'length($1)==64 && $1 ~ /^[0-9a-f]+$/ {print "sha256_" file "=" $1}'
done
echo '仅为元数据。未知项需核实，不能据此确认引导器、备份或升级安全。'

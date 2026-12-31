#!/usr/bin/env bash
# Source-only tests for read-only diagnostics, live layout detection and tuning guards.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export PATH="$tmp/bin:$PATH" TMP_FIXTURE="$tmp"
mkdir -p "$tmp/bin" "$tmp/net/br-lan/brif" "$tmp/rates"
echo gemtek,xr1710g-ubi > "$tmp/board"
for port in wan lan2 lan3 lan4; do
    mkdir -p "$tmp/net/$port/statistics"
    echo 10000 > "$tmp/net/$port/speed"
    echo 1 > "$tmp/net/$port/carrier"
done
for f in xr-netcheck xr-tune; do
    sed -e "s@/sys/class/net@$tmp/net@g;s@/tmp/sysinfo/board_name@$tmp/board@g" \
        -e "s@/etc/init.d/packet_steering@$tmp/bin/packet_steering@g" \
        -e "s@/proc/net/nf_conntrack@$tmp/conntrack@g" \
        "$root/profiles/performance/usr/sbin/$f" > "$tmp/bin/$f"
done
cat > "$tmp/bin/uci" <<'SH'
#!/bin/sh
[ "$1" != -q ] || shift
case "$1:$2" in
    get:network.wan.device) echo "$WAN_PORT";;
    get:network.wan6.device) echo "${WAN6_PORT:-@wan}";;
    get:network.lan.device) echo br-lan;;
    get:wireless.radio1) echo wifi-device;;
    get:wireless.radio1.band) echo "${BAND:-5g}";;
    get:wireless.radio1.country) echo "${REGION:-US}";;
    get:wireless.radio1.htmode) echo EHT80;;
    get:wireless.radio1.disabled) echo "${DISABLED:-0}";;
    'get:network.@globals[0]') echo globals;;
    changes:*) echo "${PENDING:-}";;
    set:*|commit:*|delete:*) echo "$*" >> "$TMP_FIXTURE/writes";;
    *) exit 1;;
esac
SH
for f in iw ethtool packet_steering wifi; do
    printf '#!/bin/sh\nexit 0\n' > "$tmp/bin/$f"
done
chmod +x "$tmp/bin/"*
cd "$tmp/net/br-lan/brif"
touch wan lan2 lan3
WAN_PORT=lan4 xr-netcheck > "$tmp/out"
grep -q 'live_layout=performance' "$tmp/out"
if WAN6_PORT=wan WAN_PORT=lan4 xr-netcheck > "$tmp/out"; then exit 1; fi
grep -q 'live_layout=unknown' "$tmp/out"
touch lan4
if WAN_PORT=lan4 xr-netcheck > "$tmp/out"; then exit 1; fi
grep -q 'live_layout=unknown' "$tmp/out"
rm wan
if WAN_PORT=wan xr-netcheck > "$tmp/out"; then exit 1; fi
grep -q 'live_layout=original' "$tmp/out"
if BAND=6g xr-tune width radio1 EHT160; then exit 1; fi
if REGION=00 xr-tune width radio1 EHT160; then exit 1; fi
if DISABLED=1 xr-tune width radio1 EHT160; then exit 1; fi
if PENDING=yes xr-tune width radio1 EHT160; then exit 1; fi
if xr-tune width radio1 EHT320; then exit 1; fi
if xr-tune steering 7; then exit 1; fi
if PENDING=yes xr-tune steering 1; then exit 1; fi
test ! -e "$tmp/writes"
xr-tune width radio1 EHT160
xr-tune steering 1
printf '%s\n' 'set wireless.radio1.htmode=EHT160' 'commit wireless' \
    'set network.@globals[0].packet_steering=1' 'commit network' | diff -u - "$tmp/writes"
echo 'PASS: port detection and reversible settings (simulated)'

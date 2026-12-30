#!/usr/bin/env bash
# Run in a disposable unprivileged Linux workspace, on your own trusted build only.
# QEMU user mode is not a sandbox. This executes programs from the firmware.
set -euo pipefail
script_dir=$(cd "$(dirname "$0")" && pwd)
cd "${1:?Directory containing build.json and the verified image}"
sha256sum -c SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
q="$tmp/root"
mkdir -p "$tmp/home" "$tmp/delta"
export HOME="$tmp/home" GOMAXPROCS=2
python3 - "$tmp/root.sqfs" <<'PY'
import json,sys
from pathlib import Path
b=json.loads(Path("build.json").read_text())
entry,=[v for k,v in b["components"].items() if k.startswith("rootfs")]
with open(b["file"],"rb") as f:
    f.seek(entry["offset"])
    Path(sys.argv[1]).write_bytes(f.read(entry["size"]))
PY
"${UNSQUASHFS:-unsquashfs}" -no-progress -no-xattrs -processors 2 -d "$q" "$tmp/root.sqfs" \
    lib usr/lib sbin/uci usr/libexec/mihomo usr/bin/yq usr/sbin/tailscaled \
    etc/config/nikki etc/config/tailscale etc/uci-defaults/98-toland-xr >/dev/null
run_arm() { qemu-aarch64 -L "$q" "$@"; }
run_arm "$q/usr/libexec/mihomo" -v
run_arm "$q/usr/sbin/tailscaled" --version
run_arm -0 tailscale "$q/usr/sbin/tailscaled" version
run_arm "$q/usr/bin/yq" --version
cat > "$tmp/home/test.yaml" <<'YAML'
mode: rule
allow-lan: false
dns:
  enable: false
proxies: []
rules:
  - MATCH,DIRECT
YAML
run_arm "$q/usr/libexec/mihomo" -t -d "$tmp/home" -f "$tmp/home/test.yaml"
python3 "$script_dir/loopback.py" "$q" "$tmp/home"
uci() { run_arm "$q/sbin/uci" -c "$q/etc/config" -t "$tmp/delta" "$@"; }
provision() ( source "$q/etc/uci-defaults/98-toland-xr" )
provision
test "$(uci get nikki.config.enabled)" = 0
test "$(uci get nikki.proxy.tcp_mode)" = tproxy
test "$(uci get nikki.proxy.udp_mode)" = tproxy
test "$(uci get nikki.proxy.router_proxy)" = 0
test "$(uci get nikki.proxy.lan_proxy)" = 1
test "$(uci get nikki.mixin.tun_enabled)" = 0
test "$(uci get nikki.mixin.api_listen)" = 127.0.0.1:9090
test "$(uci get tailscale.settings.dns_mode)" = disabled
test -z "$(uci -q get nikki.config.init || :)"
key=$(uci get nikki.mixin.api_secret)
pass=$(uci get 'nikki.@authentication[0].password')
test "${#key}" = 36 && test "${#pass}" = 36 || exit 1
test "$key" != "$pass"
uci set nikki.config.enabled=1
uci commit nikki
provision
test "$(uci get nikki.config.enabled)" = 1
test "$(uci get nikki.mixin.api_secret)" = "$key"
test "$(uci get 'nikki.@authentication[0].password')" = "$pass"
echo 'PASS: ARM64 executables, offline config validation and UCI provisioning twice'

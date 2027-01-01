# Sourced in a subshell by smoke.sh. Use only temporary board and UCI data.
set -eo pipefail
cd "$tmp"
mkdir wifi delta-wifi
CFG="$tmp/board.json"
jshn() { run_arm "$q/usr/bin/jshn" "$@"; }
uci() { run_arm "$q/sbin/uci" -c "$tmp/wifi" -t "$tmp/delta-wifi" "$@"; }

# Use the image's jshn and ucidef helpers under bash. Skip absolute shell imports.
sed '/^\. \/lib\/functions.sh$/d; /^\. \/usr\/share\/libubox\/jshn.sh$/d' \
    "$q/lib/functions/uci-defaults.sh" > functions.sh
sed '/^\. \/lib\/functions\/uci-defaults.sh$/d' "$q/etc/board.d/90-xr-country" > country.sh
board() (
    set +eu
    source "$q/usr/share/libubox/jshn.sh"
    source ./functions.sh
    board_name() { echo "$model"; }
    source ./country.sh
)

# Redirect board/sysfs reads and the cursor in a temporary copy of the actual generator.
sed -e "s|^import { board_wlan } from 'wifi.utils';|function board_wlan() { return json(readfile('board.json')).wlan; }|" \
    -e 's|uci.cursor()|uci.cursor("wifi", "delta-wifi", "")|' \
    -e 's|/sys/class/ieee80211/|./sys/|' "$q/lib/wifi/mac80211.uc" > generate.uc
mkdir -p sys/phy0
echo 02:00:00:00:00:01 > sys/phy0/macaddress
generate() {
    touch wifi/wireless
    run_arm "$q/usr/bin/ucode" -L "$q/usr/lib/ucode" generate.uc > batch
    if [[ -s batch ]]; then uci batch < batch; fi
}

# Model a single wiphy with three radios, including an optional earlier bootloader hint.
fresh() {
    echo "$1" > "$CFG"
    model=gemtek,xr1710g-ubi board
    python3 - "$CFG" <<'PY'
import json, sys
from pathlib import Path
board = Path(sys.argv[1])
data = json.loads(board.read_text())
assert data["wlan"]["defaults"]["country"] == "CA"
assert data["model"]["id"] == "fixture"
bands = {band: {"eht": True, "max_width": width}
         for band, width in [("2G", 40), ("5G", 160), ("6G", 320)]}
radios = [{"index": i, "bands": {name: {}}} for i, name in enumerate(bands)]
data["wlan"]["phy0"] = {"path": "test", "info": {"bands": bands, "radios": radios}}
board.write_text(json.dumps(data))
PY
    rm -f wifi/wireless
    generate
    test "$(uci get wireless.radio0.band)" = 2g
    test "$(uci get wireless.radio1.band)" = 5g
    test "$(uci get wireless.radio2.band)" = 6g
    for i in 0 1 2; do
        test "$(uci get wireless.radio$i.country)" = CA
        test "$(uci get wireless.default_radio$i.disabled)" = 1
    done
}

model=gemtek,w1700k-ubi board
test ! -e "$CFG"
fresh '{"model":{"id":"fixture"}}'
cp wifi/wireless reference
uci set wireless.radio0.country=US
uci delete wireless.radio1.country
uci commit wireless
cp wifi/wireless preserved
generate
test ! -s batch
cmp preserved wifi/wireless
rm wifi/wireless
generate
cmp reference wifi/wireless
fresh '{"model":{"id":"fixture"},"wlan":{"defaults":{"country":"HK"}}}'
cmp reference wifi/wireless
echo 'PASS: CA on 2g/5g/6g, other model untouched, reset, regeneration and preserved UCI'

#!/usr/bin/env bash
# Always start with a clean checkout. Never auto-merge complete downstream trees.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
dest=$(realpath -m "${1:?Specify a new OpenWrt directory}")
rev=${2:-$(cat "$root/config/openwrt.ref")}
profile=${3:-tuned}
[[ "$rev" = main ]] && rev=$(git ls-remote https://github.com/openwrt/openwrt.git refs/heads/main | cut -f1)
[[ $rev =~ ^[0-9a-f]{40}$ ]] || { echo "Expected main or a full Git SHA"; exit 2; }
[[ ! -e "$dest" && ! -L "$dest" && ! "$dest" =~ [[:space:]] ]] || { echo "Provide a new directory without spaces"; exit 2; }
git init -q "$dest"
cd "$dest"
git remote add origin https://github.com/openwrt/openwrt.git
git fetch -q --depth=1 --no-tags origin "$rev"
git checkout -q --detach FETCH_HEAD
test "$(git rev-parse HEAD)" = "$rev"
"$root/scripts/overlay.sh" "$dest" "$profile"
cp "$root/config/feeds.conf" feeds.conf
./scripts/feeds update -a
while read -r type name url; do
    [[ "$type" == src-git ]] || continue
    test "$(git -C "feeds/$name" rev-parse HEAD)" = "${url##*^}"
done < feeds.conf
./scripts/feeds install -a
cp "$root/config/router.seed" .config
if [[ "$profile" == performance ]]; then cat "$root/config/performance.seed" >> .config; fi
if [[ -n "${XR_GO_ROOT:-}" ]]; then
    [[ -x "$XR_GO_ROOT/bin/go" && "$XR_GO_ROOT" =~ ^/[a-zA-Z0-9_./+-]+$ ]]
    printf 'CONFIG_GOLANG_EXTERNAL_BOOTSTRAP_ROOT="%s"\n# CONFIG_GOLANG_BUILD_BOOTSTRAP is not set\n' "$XR_GO_ROOT" >>.config
fi
make defconfig
"$root/scripts/check-config.sh" "$dest" "$profile"
"$root/scripts/files.sh" "$dest" "$profile"
printf 'OpenWrt %s (%s)\n' "$rev" "$profile"

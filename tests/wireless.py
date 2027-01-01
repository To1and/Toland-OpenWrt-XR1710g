#!/usr/bin/env python3
"""Check the shared overlay, then optionally an extracted OpenWrt root."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HOOK = Path("etc/board.d/90-xr-country")
# Include alternate inputs to cfg80211 and hostapd, but not e.g. uhttpd's TLS country.
WRITER = re.compile(
    r"ucidef_set_country|\bowrt_country\b|\biw\s+reg\s+set|ieee80211_regdom|"
    r"\b(?:regdomain|country_code)\b|\bwireless\..*?\.country\b|"
    r"\boption\s+['\"]?country\b|json_add_string\s+country\b", re.I)


def check_init(base):
    for folder in ("etc/board.d", "etc/uci-defaults", "etc/hotplug.d", "etc/init.d",
                   "etc/modules.d", "etc/modprobe.d", "lib/preinit", "etc/rc.local"):
        path = base / folder
        for file in ([path] if path.is_file() else path.rglob("*")):
            if not file.is_file() or file.is_symlink() or file.relative_to(base) == HOOK:
                continue
            for line in file.read_text().splitlines():
                if line.lstrip().startswith("#") or not WRITER.search(line):
                    continue
                # The stock optional U-Boot input runs before our board default.
                if (file.relative_to(base).as_posix() == "etc/board.d/05_fw_defaults"
                        and 'ucidef_set_country "$(cat /var/run/uboot-env/owrt_country)"' in line):
                    continue
                sys.exit(f"Review unexpected wireless country writer in {file}")
    for name in ("etc/config/wireless", "etc/board-base.json",
                 "usr/share/ucode/provision.uc", "usr/lib/ucode/provision.so"):
        if (base/name).exists():
            sys.exit(f"Review conflicting input: {base/name}")


def check_sources():
    shared = ROOT / "files"
    hook = (shared/HOOK).read_text()
    if re.findall(r"^ucidef_set_country\s+(\S+)", hook, re.M) != ["CA"]:
        sys.exit("Expected one shared CA default")
    for layer in [shared, *(p for p in (ROOT/"profiles").iterdir() if p.is_dir())]:
        check_init(layer)
        if layer != shared and (layer/HOOK).exists():
            sys.exit("Profile overrides the shared country hook")
        for name in ("lib/firmware/regulatory.db", "lib/wifi/mac80211.uc", "sbin/wifi",
                     "lib/netifd/wireless/mac80211.sh", "usr/share/hostap/wifi-detect.uc"):
            if (layer/name).exists():
                sys.exit(f"Unexpected wireless overlay: {layer/name}")
    for patch in (ROOT/"hardware").rglob("*"):
        if patch.suffix in (".patch", ".diff") and re.search(
                r"^(?:\+\+\+|---) .*?(?:/wireless/|/mt76|/mac80211|/cfg80211|/regdb)|"
                r"^\+.*(?:REGULATORY_|NO_IR|ieee80211_regdom|regulatory\.db|iw reg set)",
                patch.read_text(), re.M | re.I):
            sys.exit(f"Review wireless changes in {patch}")
    print("PASS: shared CA board default, no competing profile or regulatory patch")


if __name__ == "__main__":
    check_sources()
    if len(sys.argv) > 1:
        image = Path(sys.argv[1])
        check_init(image)
        for name, marker in [
                ("lib/preinit/82_config_generate", "/bin/board_detect"),
                ("etc/hotplug.d/ieee80211/10-wifi-detect", "/sbin/wifi config"),
                ("sbin/wifi", "ucode /lib/wifi/mac80211.uc | uci -q batch"),
                ("usr/share/hostap/wifi-detect.uc", "/etc/board-base.json"),
                ("usr/share/ucode/wifi/utils.uc", 'json_file_read("/etc/board.json")?.wlan')]:
            if marker not in (image/name).read_text():
                sys.exit(f"Review wireless detection in {name}")
        boot = (image/"etc/init.d/boot").read_text()
        if not (boot.index("/sbin/wifi config") < boot.index("\n\t/sbin/kmodloader")
                < boot.index("\n\tuci_apply_defaults")):
            sys.exit("Review boot order")
        print("PASS: image initialization order and country inputs")

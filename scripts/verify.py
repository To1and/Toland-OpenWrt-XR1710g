#!/usr/bin/env python3
"""Inspect the final sysupgrade FIT and its actual rootfs. Export no private keys."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zlib


def check(condition, message):
    if not condition:
        raise SystemExit(message)


def run(*args):
    return subprocess.check_output([str(a) for a in args])


def fdt(f, node, prop=None, fmt="s"):
    if prop is None:
        return run("fdtget", "-l", f, node).decode().split()
    return run("fdtget", "-t", fmt, f, node, prop).decode().strip()


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def check_wireless(extract, manifest):
    # Pin the reviewed OpenWrt database, including its CA rules. Re-audit on upgrade.
    version = "2026.09.03-r1"
    check("wireless-regdb - " + version in manifest.read_text().splitlines(),
          "Review wireless-regdb version and Canadian limits")
    db = hashlib.sha256(extract("lib/firmware/regulatory.db")).hexdigest()
    check(db == "c682b8e0f2f61385929586409f092638ba84dd795503d220be15b5c3d16dd75d",
          "Unreviewed regulatory.db in SquashFS")
    hook = "etc/board.d/90-xr-country"
    script = extract(hook)
    check(script == (Path(__file__).resolve().parents[1]/"files"/hook).read_bytes(),
          "Missing or overridden XR1710G country default")
    defaults = [line.split() for line in script.decode().splitlines()
                if line.startswith("ucidef_set_country ")]
    check(defaults == [["ucidef_set_country", "CA"]], "Unexpected board country")
    return {"wireless-regdb": version, "regulatory_db_sha256": db,
            "country_default": defaults[0][1], "radio_tested": False}


def component(fit, raw, node):
    path = "/images/" + node
    pos = int(fdt(fit, path, "data-position", "u"))
    size = int(fdt(fit, path, "data-size", "u"))
    check(pos > 0 and size > 0 and pos + size <= len(raw), "FIT bounds")
    blob = raw[pos:pos+size]
    verified = []
    for child in fdt(fit, path):
        if not child.startswith("hash"):
            continue
        algo = fdt(fit, path+"/"+child, "algo")
        value = bytes(int(i, 16) for i in fdt(fit, path+"/"+child, "value", "bx").split())
        actual = (zlib.crc32(blob).to_bytes(4, "big") if algo == "crc32"
                  else hashlib.new(algo, blob).digest())
        check(value == actual, "Invalid FIT hash for " + node)
        verified.append(algo)
    check(any(s.startswith("sha") for s in verified), "Missing FIT hash")
    return blob, {"offset": pos, "size": size, "verified": verified}


def main(tree, out):
    bindir = tree/"bin/targets/airoha/an7581"
    profile = "gemtek_xr1710g-ubi"
    board = "gemtek,xr1710g-ubi"
    fit, = bindir.glob("*-"+profile+"-squashfs-sysupgrade.itb")
    manifest = fit.with_name(fit.name.replace("-squashfs-sysupgrade.itb", ".manifest"))
    if not manifest.exists():
        manifest, = bindir.glob("*.manifest")
    pkgs = {s.split()[0] for s in manifest.read_text().splitlines() if s.strip()}
    need = {"tailscale", "luci-app-tailscale-community", "nikki", "luci-app-nikki",
            "mihomo-meta", "kmod-nft-socket", "kmod-nft-tproxy", "kmod-dummy",
            "kmod-tun", "ip-full", "yq", "rtl826x-firmware", "kmod-mt7996e",
            "airoha-en7581-mt7996-npu-firmware", "luci-i18n-nikki-zh-cn",
            "wireless-regdb", "wifi-scripts", "wpad-basic-mbedtls", "kmod-cfg80211", "kmod-mac80211"}
    check(need <= pkgs, "Missing packages " + str(need-pkgs))
    check(not pkgs.intersection({"mihomo-alpha","sing-box"}), "Unexpected core")
    tools = tree/"staging_dir/host/bin"
    raw = fit.read_bytes()
    rev = run("git","-C",tree,"rev-parse","HEAD").decode().strip()
    report = {"openwrt": rev, "file": fit.name, "sha256": digest(fit), "bytes": len(raw),
              "package_count": len(pkgs), "required": sorted(need), "components": {}}
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        run(tools/"fwtool", "-i", tmp/"metadata.json", fit)
        meta = json.loads((tmp/"metadata.json").read_bytes())
        check(board in meta["supported_devices"], "Device mismatch in fwtool metadata")
        report["supported_devices"] = meta["supported_devices"]
        nodes = fdt(fit, "/images")
        for kind in ["kernel", "fdt", "rootfs"]:
            node, = [n for n in nodes if n.startswith(kind)]
            data, report["components"][node] = component(fit, raw, node)
            if kind=="fdt":
                (tmp/"board.dtb").write_bytes(data)
            if kind=="rootfs":
                check(data[:4]==b"hsqs", "Missing SquashFS")
                (tmp/"root.sqfs").write_bytes(data)
        dtb = tmp/"board.dtb"
        check(board in fdt(dtb, "/", "compatible").split(), "Wrong DTB")
        dt = run("dtc", "-q", "-I", "dtb", "-O", "dts", dtb).decode()
        import re
        opt = sorted(n for n,b in re.findall(r'ethernet-phy@(\w+) \{([^{}]*)\}',dt)
                     if "realtek,patch-rtk-serdes;" in b)
        report["serdes_phy"] = opt
        unsq = tools/"unsquashfs4"
        if not unsq.exists():
            unsq = Path(shutil.which("unsquashfs") or "unsquashfs")
        def extract(name):
            return run(unsq,"-processors","1","-cat",tmp/"root.sqfs",name)
        report["wireless"] = check_wireless(extract, manifest)
        info = extract("etc/xr-build").decode()
        check("openwrt="+rev in info,"Stale source identity")
        check(extract("etc/xr-build") == (tree/"files/etc/xr-build").read_bytes(),"Stale build profile")
        profile_name = dict(line.split("=",1) for line in info.splitlines() if "=" in line)["profile"]
        check(profile_name in ("tuned","baseline","performance"),"Unknown build variant")
        check(opt == (["5","8"] if profile_name!="baseline" else []),"Unexpected SerDes flags")
        report["variant"] = profile_name
        board_script = extract("etc/board.d/02_network").decode()
        # Evaluate just the case dispatch with mocked ucidef calls. No board writes.
        fn = "an7581_setup_interfaces()" + board_script.split("an7581_setup_interfaces()", 1)[1].split("\n}", 1)[0] + "\n}"
        def mapping(model):
            cmd = fn + """
ucidef_set_interfaces_lan_wan() { printf '%s|%s' "$1" "$2"; }
an7581_setup_interfaces "$1"
"""
            return run("sh", "-ec", cmd, "ports", model).decode()
        layout = mapping(board)
        check(mapping("gemtek,w1700k-ubi") == "lan2 lan3 lan4|wan", "Unexpected W1700K modification")
        fast = profile_name == "performance"
        check(layout == ("lan2 lan3 wan|lan4" if fast else "lan2 lan3 lan4|wan"), "Wrong LAN/WAN defaults")
        lan, wan = layout.split("|")
        report["fresh_install"] = {"lan":lan.split(), "wan":wan}
        if fast:
            more = {"ip-bridge", "iw-full", "iwinfo", "ethtool", "iperf3", "kmod-nft-offload"}
            check(more <= pkgs, "Missing performance packages " + str(more-pkgs))
            report["required"] = sorted(need | more)
            for name in ("usr/sbin/xr-netcheck","usr/sbin/xr-tune"):
                check(extract(name)==(tree/"files"/name).read_bytes(), "Bad performance helper: "+name)
            check("fresh_wan=lan4" in info, "Wrong port metadata")
            check("CONFIG_MT7996_NPU=y" in (tree/"package/kernel/mt76/Makefile").read_text(), "MT7996 NPU change")
            kernel_version, = [line.split()[-1].split("~")[0] for line in manifest.read_text().splitlines()
                               if line.startswith("kernel - ")]
            check(re.fullmatch(r"[0-9.]+",kernel_version), "Unexpected kernel release format")
            report["wifi_modules"] = {}
            for module in ["mt76", "mt7996e"]:
                ko = extract("lib/modules/"+kernel_version+"/"+module+".ko")
                check(ko[:4] == b"\x7fELF" and ko[18:20] == b"\xb7\x00", "Wrong radio module arch")
                for symbol in (b"mt76_npu_init", b"mt76_npu_check_ppe"):
                    check(symbol in ko, "Missing NPU support in "+module)
                report["wifi_modules"][module] = hashlib.sha256(ko).hexdigest()
            (src,) = (tree/"build_dir").glob("target-*/linux-airoha_an7581/linux-*/drivers/net/ethernet/airoha/airoha_ppe.c")
            ppe = src.read_text()
            check("REG_PPE_MTU(i, index)" in ppe and "spin_lock(&ppe_mtu_lock)" in ppe and
                  "i < eth->soc->num_ppe" in ppe, "Missing PPE patch in kernel build")
            obj = src.with_suffix(".o")
            check(obj.is_file() and obj.read_bytes()[18:20] == b"\xb7\x00", "Missing AArch64 PPE object")
            report["ppe_source_sha256"] = digest(src)
            report["ppe_object_sha256"] = digest(obj)
            report["hardware_throughput_tested"] = False
        for name in ("usr/libexec/mihomo","usr/sbin/tailscaled"):
            binary = extract(name)
            check(binary[:4]==b"\x7fELF" and binary[18:20]==b"\xb7\x00","Wrong ELF " + name)
            report[name] = {"bytes":len(binary),"sha256":hashlib.sha256(binary).hexdigest()}
        for name in ["etc/uci-defaults/98-toland-xr","usr/sbin/xr-status"]:
            check(extract(name) == (tree/"files"/name).read_bytes(),"Custom file mismatch: " + name)
        check(b"subscription" in extract("www/luci-static/resources/view/nikki/profile.js"),
              "Missing Nikki subscription UI")
        check(extract("www/luci-static/resources/view/tailscale.js"),"Missing Tailscale UI")
        check(b"option 'enabled' '0'" in extract("etc/config/nikki"),"Nikki must start disabled")
        check(not out.exists(), "Output directory must be new")
        out.mkdir(parents=True)
        shutil.copyfile(tmp/"metadata.json",out/"metadata.json")
    for f in [fit,manifest,bindir/"feeds.buildinfo",bindir/"version.buildinfo"]:
        shutil.copy2(f,out/f.name)
    if report["variant"]=="performance":
        shutil.copyfile(Path(__file__).resolve().parents[1]/"profiles/performance-notice.txt", out/"READ-ME-FIRST.txt")
    (out/"build.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"SHA256SUMS").write_text("".join(digest(p)+"  "+p.name+"\n" for p in sorted(out.iterdir())))
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())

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
            "airoha-en7581-mt7996-npu-firmware", "luci-i18n-nikki-zh-cn"}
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
        info = extract("etc/xr-build").decode()
        check("openwrt="+rev in info,"Stale source identity")
        profile_name = dict(line.split("=",1) for line in info.splitlines() if "=" in line)["profile"]
        check(profile_name in ("tuned","baseline"),"Unknown build variant")
        check(opt == (["5","8"] if profile_name=="tuned" else []),"Unexpected SerDes flags")
        report["variant"] = profile_name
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
    (out/"build.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"SHA256SUMS").write_text("".join(digest(p)+"  "+p.name+"\n" for p in sorted(out.iterdir())))
    print(json.dumps(report,indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())

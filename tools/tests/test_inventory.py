# SPDX-License-Identifier: GPL-2.0-only
"""Run the read-only inventory against a synthetic OpenWrt filesystem."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class InventoryTests(unittest.TestCase):
    def write(self, path, data):
        path = self.root / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        script = (Path(__file__).resolve().parents[1] / "xr-inventory.sh").read_text()
        self.assertEqual(script.count("\nroot=\n"), 1)
        self.script = script.replace("\nroot=\n", "\nroot=./fixture\n")
        self.write("bin/uci", """#!/bin/sh
case "$*" in
    '-q get network.lan.device') echo br-lan ;;
    '-q get network.wan.device') echo lan4 ;;
    '-q get network.wan6.device') echo @wan ;;
    '-q get network.lan.proto') echo private-value ;;
    '-q get network.wan.proto') echo dhcp ;;
    '-q get network.wan6.proto') echo dhcpv6 ;;
    *) touch unexpected; exit 1 ;;
esac
""")
        (self.root / "bin/uci").chmod(0o755)
        for cmd in ["sysupgrade", "fw_printenv", "fw_setenv", "reboot", "dd", "ubus", "mtd"]:
            self.write("bin/" + cmd, "#!/bin/sh\ntouch unexpected\nexit 1\n")
            (self.root / "bin" / cmd).chmod(0o755)
        self.write("fixture/tmp/sysinfo/board_name", "gemtek,xr1710g-ubi\n")
        self.write("fixture/proc/device-tree/compatible", b"gemtek,xr1710g-ubi\0airoha,an7581\0")
        self.write("fixture/proc/device-tree/model", b"Gemtek XR1710G (UBI)\0")
        self.write("fixture/proc/device-tree/chosen/rootdisk", b"\0\0\0\x12")
        self.write("fixture/proc/cmdline", "ubi.block=0,fit root=/dev/fit0 private-value")
        self.write("fixture/proc/cpuinfo", "processor : 0\nCPU part : 0xd03\nSerial : private-value")
        self.write("fixture/proc/meminfo", "MemTotal: 1950000 kB\n")
        self.write("fixture/proc/sys/kernel/osrelease", "6.18.71-private-value")
        self.write("fixture/etc/openwrt_release", """DISTRIB_ID='OpenWrt'
DISTRIB_RELEASE='SNAPSHOT'
DISTRIB_REVISION='r0-50ca576'
DISTRIB_DESCRIPTION='private-value'
touch unexpected
""")
        self.write("fixture/dev/fit0", b"")
        self.write("fixture/sys/class/mtd/mtd3/name", "ubi")
        self.write("fixture/sys/class/mtd/mtd3/offset", "7340032")
        self.write("fixture/sys/class/mtd/mtd4/name", "private-value")
        self.vol = "fixture/sys/class/mtd/mtd3/of_node/volumes/ubi-volume-fit/"
        self.write(self.vol + "volname", b"fit\0")
        self.write(self.vol + "phandle", b"\0\0\0\x12")
        self.write("fixture/sys/class/ubi/ubi0/mtd_num", "3")
        self.write("fixture/sys/class/ubi/ubi0_3/name", "factory")
        self.write("fixture/sys/class/ubi/ubi0_3/data_bytes", "65536")
        self.write("fixture/sys/class/ubi/ubi0_3/corrupted", "0")
        self.write("fixture/sys/class/ubi/ubi0_3/upd_marker", "1")
        self.write("fixture/sys/class/ubi/ubi0_4/name", "private-value")
        self.write("fixture/sys/class/net/br-lan/brif/wan", "")
        self.write("fixture/sys/class/net/wan/speed", "10000")
        self.write("fixture/sys/class/net/lan4/speed", "private-value")
        self.write("fixture/lib/upgrade/fit.sh", "touch unexpected")

    def collect(self, status=0):
        env = dict(os.environ, PATH=str(self.root / "bin") + ":" + os.environ["PATH"])
        r = subprocess.run(["sh", "-s"], input=self.script, text=True,
                           cwd=self.root, env=env, capture_output=True, check=False)
        self.assertEqual(r.returncode, status, r.stderr)
        self.assertFalse((self.root / "unexpected").exists())
        self.assertNotIn("private-value", r.stdout + r.stderr)
        return r.stdout

    def test_inventory(self):
        result = self.collect()
        for field in ["distribution=OpenWrt", "revision=r0-50ca576", "kernel=6.18.71",
                      "cpus=1 cortex_a53_parts=1", "mem_total_kib=1950000",
                      "fit0=yes ubi_block_0_fit=1 root_fit0=1", "rootdisk_ubi_fit_matches=1",
                      "mtd3 ubi offset=7340032", "ubi0 mtd=3", "ubi0_3 factory bytes=65536",
                      "corrupted=0 update_marker=1", "ubi0_4 other", "wan br_lan=yes",
                      "configured_wan6 device=@wan proto=dhcpv6", "speed_mbps=10000",
                      "sha256_fit.sh=" + hashlib.sha256(b"touch unexpected").hexdigest()]:
            self.assertIn(field, result)

    def test_shared_mac_does_not_imply_membership(self):
        net = "fixture/sys/class/net/"
        for port in ("eth0", "lan2", "lan3", "lan4", "br-lan"):
            self.write(net + port + "/address", "02:00:00:00:00:ab\n")
        self.write(net + "wan/address", "02:00:00:00:00:ac\n")
        self.write(net + "eth0/ifindex", "2\n")
        self.write(net + "lan4/iflink", "2\n")
        self.write(net + "lan4/addr_assign_type", "0\n")
        result = self.collect()
        self.assertIn("lan4 br_lan=no", result)
        self.assertIn("mac_check=lan4 ifindex=? iflink=2 assign_type=0 "
                      "same_as_eth0=yes same_as_bridge=yes", result)
        self.assertIn("wan br_lan=yes", result)
        self.assertIn("same_as_eth0=no same_as_bridge=no", result)
        self.assertNotIn("02:00:", result)

    def test_unknown_addresses_never_compare_equal(self):
        self.assertIn("same_as_eth0=? same_as_bridge=?", self.collect())
        for value in ("private-value", "00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff"):
            for port in ("eth0", "br-lan", "lan4"):
                self.write("fixture/sys/class/net/" + port + "/address", value)
            result = self.collect()
            self.assertEqual(result.count("same_as_eth0=? same_as_bridge=?"), 6)
            self.assertNotIn(value, result)

    def test_rootdisk_mismatch(self):
        self.write(self.vol + "phandle", b"\0\0\0\x13")
        self.assertIn("rootdisk_ubi_fit_matches=0", self.collect())
        self.write(self.vol + "phandle", b"")
        self.write("fixture/proc/device-tree/chosen/rootdisk", b"")
        self.assertIn("rootdisk_ubi_fit_matches=0", self.collect())

    def test_community_image_metadata(self):
        self.write("fixture/proc/device-tree/model", b"Gemtek XR1710G\0")
        self.write("fixture/proc/device-tree/chosen/u-boot,version",
                   b"XR1710G-2026-9-2-gf39d75bc85dc\0private-value")
        self.write("fixture/etc/openwrt_release",
                   "DISTRIB_ID='ImmortalWrt naoki66 XR1710G'\nDISTRIB_RELEASE='20260923-ba2d9bc4'\n")
        self.write("fixture/sys/class/mtd/mtd3/corrected_bits", "2\n")
        scripts = ("sbin/sysupgrade", "usr/libexec/validate_firmware_image", "lib/upgrade/fwtool.sh")
        for script in scripts:
            self.write("fixture/" + script, "touch unexpected")
        result = self.collect()
        for line in ("model=Gemtek XR1710G", "distribution=ImmortalWrt naoki66 XR1710G",
                     "release=20260923-ba2d9bc4", "reported_uboot=XR1710G-2026-9-2-gf39d75bc85dc"):
            self.assertIn(line, result.splitlines())
        self.assertIn("corrected_bits=2", result)
        for script in scripts:
            self.assertIn("sha256_" + Path(script).name + "=" +
                          hashlib.sha256(b"touch unexpected").hexdigest(), result)

    def test_unrecognized_metadata_is_not_echoed(self):
        self.write("fixture/proc/device-tree/model", b"Gemtek XR1710G private-value\0")
        self.write("fixture/proc/device-tree/chosen/u-boot,version",
                   b"XR1710G-2026-9-2-gf39d75bc85dc-private-value\0")
        self.write("fixture/etc/openwrt_release",
                   "DISTRIB_ID='ImmortalWrt naoki66 XR1710G'\nDISTRIB_RELEASE='20260923-private-value'\n")
        self.write("fixture/sys/class/mtd/mtd3/corrected_bits", "private-value")
        result = self.collect()
        self.assertIn("model=unconfirmed", result)
        self.assertNotIn("reported_uboot=", result)
        self.assertNotIn("release=", result)
        self.assertIn("corrected_bits=?", result)

    def test_other_board(self):
        self.write("fixture/proc/device-tree/compatible", b"private-value\0gemtek,xr1710g-ubi\0")
        self.assertNotIn("configured_", self.collect(1))


if __name__ == "__main__":
    unittest.main()

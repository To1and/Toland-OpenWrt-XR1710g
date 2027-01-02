# SPDX-License-Identifier: GPL-2.0-only
"""Exercise the real guard with synthetic macOS commands. No sudo or network."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


path = Path(__file__).resolve().parents[1] / "xr-mac-ssh.py"
spec = importlib.util.spec_from_file_location("mac", path)
mac = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mac)

CONFIG = "user root\nhostname 10.9.8.1\nport 22\nhostkeyalias example\n"
FAKE = r"""
networksetup() {
    echo "(*) USB device"
    echo "(Hardware Port: USB device, Device: en9)"
}
ifconfig() {
    if [ "$#" = 1 ]; then
        echo "status: active"
        if [ -e address ]; then echo 'inet 10.9.8.2 netmask 0xffffff00'; fi
    else
        echo "$*" >> actions
        case "$*" in
            *" -alias") rm address ;;
            *" alias") touch address ;;
        esac
    fi
}
netstat() { echo 'default gateway UG en0'; }
scutil() { echo 'nameserver[0] : resolver'; }
route() { echo 'interface: en9'; }
sleep() { :; }
"""


class MacLinkTests(unittest.TestCase):
    def test_target(self):
        with patch.object(mac, "read", side_effect=[CONFIG, "inet 10.9.0.5 netmask 0xffffff00", "key"]):
            self.assertEqual(mac.target("en9", "10.9.8.2", "example")[:2], ("10.9.8.1", "22"))

    def test_reject_unsafe_or_conflicting_targets(self):
        for dev, ip, config in [
                ("en0;bad", "10.9.8.2", CONFIG), ("en9", "10.9.8.1", CONFIG),
                ("en9", "10.9.8.0", CONFIG), ("en9", "10.9.7.1", CONFIG),
                ("en9", "10.9.8.2", CONFIG.replace("example", "unknown")),
                ("en9", "10.9.8.2", CONFIG.replace("root", "unknown")),
                ("en9", "10.9.8.2", CONFIG)]:
            with self.subTest(dev=dev, ip=ip, config=config), self.assertRaises(ValueError):
                with patch.object(mac, "read", side_effect=[config, "inet 10.9.7.50 netmask 0xffff0000"]):
                    mac.target(dev, ip, "example")

    def guard(self, overrides="", preexisting=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if preexisting:
                (root / "address").touch()
            result = subprocess.run(["/bin/bash", "-c", FAKE + overrides + "\n" + mac.GUARD,
                                     "test", "en9", "10.9.8.2", "10.9.8.1"],
                                    cwd=tmp, input="check\n", capture_output=True, text=True, timeout=5)
            self.assertEqual((root / "address").exists(), preexisting, result.stderr)
            actions = root / "actions"
            return result, actions.read_text().splitlines() if actions.exists() else []

    def test_cleanup_after_eof_or_failed_route(self):
        for override, status in [("", 0), ("route() { echo 'interface: en0'; }", 6),
                                 ("scutil() { echo 'nameserver[0] : '$(test -f address && echo changed || echo before); }", 6)]:
            result, actions = self.guard(override)
            self.assertEqual(result.returncode, status, result.stderr)
            self.assertEqual(result.stdout, "" if status else "READY\n")
            self.assertEqual(actions, ["en9 inet 10.9.8.2 netmask 255.255.255.0 alias",
                                       "en9 inet 10.9.8.2 -alias", "en9 down"])

    def test_no_change_on_enabled_service_or_existing_ip(self):
        for override, address in [("networksetup() { echo '(1) USB device'; }", False), ("", True)]:
            result, actions = self.guard(override, address)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(actions, [])


if __name__ == "__main__":
    unittest.main()

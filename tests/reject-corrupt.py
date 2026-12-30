#!/usr/bin/env python3
"""Verify that one corrupt bit in rootfs is caught, without changing the artifact."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify


def main(tree, bundle):
    report = json.loads((bundle/"build.json").read_text())
    image = bundle / report["file"]
    if verify.digest(image) != report["sha256"]:
        raise SystemExit("Expected known-good input")
    root, = [k for k in report["components"] if k.startswith("rootfs")]
    data = bytearray(image.read_bytes())
    data[report["components"][root]["offset"] + 128] ^= 1
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        target = tmp / "bin/targets/airoha/an7581"
        target.mkdir(parents=True)
        (target/image.name).write_bytes(data)
        for m in bundle.glob("*.manifest"):
            (target/m.name).symlink_to(m)
        for item in [".git", "staging_dir", "files"]:
            (tmp/item).symlink_to(tree/item)
        result = subprocess.run([sys.executable, verify.__file__, tmp, tmp/"out"],
                                capture_output=True)
        if result.returncode == 0 or (tmp/"out").exists() or b"crc error" not in result.stderr.lower():
            raise SystemExit("Missing expected fwtool CRC error")
        print("PASS: fwtool rejected corrupt image before export")
        try:
            verify.component(target/image.name, data, root)
        except SystemExit as err:
            if str(err) != "Invalid FIT hash for " + root:
                raise
            print("PASS:", err)
        else:
            raise SystemExit("FIT component checksum should have failed")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())

#!/usr/bin/env python3
"""Verify the requested variant and the compiled board metadata. The radio needs a real client."""
import json
from pathlib import Path
import subprocess
import sys

tree, folder, requested = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
if requested not in {"performance", "tuned", "baseline"}:
    raise SystemExit("Unknown variant")
report = json.loads((folder/"build.json").read_text())
fast = requested == "performance"
expected = {"lan":["lan2","lan3","wan"],"wan":"lan4"} if fast else {"lan":["lan2","lan3","lan4"],"wan":"wan"}
if report["variant"] != requested or report["fresh_install"] != expected:
    raise SystemExit("Wrong hardware or network preset")
if (folder/"READ-ME-FIRST.txt").is_file() != fast:
    raise SystemExit("Missing or unexpected port warning")
if report["openwrt"] != subprocess.check_output(["git","-C",tree,"rev-parse","HEAD"],text=True).strip():
    raise SystemExit("Unexpected source")
if fast and (not report.get("ppe_object_sha256") or report["hardware_throughput_tested"]):
    raise SystemExit("PPE verification error")
if fast:
    (src,) = (tree/"build_dir").glob("target-*/linux-airoha_an7581/linux-*/drivers/net/ethernet/airoha/airoha_ppe.c")
    subprocess.run([sys.executable,Path(__file__).with_name("ppe-mtu.py"),src],check=True)
print("PASS:", requested, expected)

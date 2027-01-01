# SPDX-License-Identifier: GPL-2.0-only
"""Check metric semantics without generating any network traffic."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


class BenchTests(unittest.TestCase):
    def bench(self, path="wired", reverse_bps=9e9, host="192.0.2.1", seconds=30):
        script = Path(__file__).resolve().parents[1] / "xr-bench.py"
        self.calls = []

        def iperf(cmd, **kwargs):
            self.calls.append(cmd)
            bps = reverse_bps if "-R" in cmd else 9.1e9
            data = {"end": {"sum_received": {"seconds": seconds, "bits_per_second": bps},
                            "sum_sent": {"retransmits": 1}}}
            return subprocess.CompletedProcess(cmd, 0, json.dumps(data), "")

        with tempfile.TemporaryDirectory() as d:
            output = Path(d) / "report.json"
            args = [str(script), host, "--path", path, "--services", "off", "--out", str(output)]
            with patch.object(sys, "argv", args), patch.object(subprocess, "run", side_effect=iperf), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                runpy.run_path(str(script), run_name="__main__")
            return json.loads(output.read_text())

    def test_threshold_uses_unrounded_receiver_rate(self):
        host = "192.168.100.2"
        below = self.bench(host=host, reverse_bps=8_999_999_999)
        self.assertEqual(below["medians"]["server_to_client_8"], 9.0)
        self.assertFalse(below["both_8stream_medians_at_least_9Gbps"])
        self.assertTrue(self.bench(host=host)["both_8stream_medians_at_least_9Gbps"])
        self.assertEqual(len(self.calls), 12)
        self.assertNotIn(host, json.dumps(below))

    def test_routed_is_separate(self):
        report = self.bench(path="routed", host="10.0.0.2")
        self.assertEqual(report["path"], "routed")
        self.assertNotIn("both_8stream_medians_at_least_9Gbps", report)

    def test_bad_measurements(self):
        for kwargs in [dict(seconds=1), dict(reverse_bps=0), dict(reverse_bps=float("nan"))]:
            with self.assertRaises(SystemExit):
                self.bench(host="10.0.0.2", **kwargs)

    def test_rejected_endpoints(self):
        for host in ["192.0.2.1", "198.18.0.1", "100.64.0.1", "127.0.0.1", "example.org"]:
            with self.assertRaises(SystemExit):
                self.bench(path="routed", host=host)
            self.assertFalse(self.calls)


if __name__ == "__main__":
    unittest.main()

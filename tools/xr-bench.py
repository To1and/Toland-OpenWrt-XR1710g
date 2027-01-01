#!/usr/bin/env python3
"""Measure TCP goodput to a private iperf3 endpoint on a controlled test path."""
import argparse
from datetime import datetime, timezone
from ipaddress import ip_address, ip_network
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys


def endpoint(s):
    try:
        ip = ip_address(s)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use an explicit private IP") from exc
    if ip.is_loopback or any(ip in ip_network(net) for net in
                             ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")):
        return str(ip)
    raise argparse.ArgumentTypeError("Use the NAS's LAN address (not a public, Tailscale or Fake-IP address)")


def run_test(args, streams, reverse):
    cmd = ["iperf3", "-c", args.host, "-p", str(args.port), "-P", str(streams),
           "-t", str(args.seconds), "-O", str(args.omit), "-J"]
    if reverse:
        cmd.append("-R")
    result = subprocess.run(cmd, text=True, capture_output=True, timeout=args.seconds+args.omit+25)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "iperf3 failed. Check the endpoint, route and port.")
    data = json.loads(result.stdout)
    if "error" in data:
        raise RuntimeError(data["error"])
    end = data["end"]
    rx = end["sum_received"]
    if (not math.isfinite(rx["seconds"]) or rx["seconds"] < args.seconds * 0.8 or
            not math.isfinite(rx["bits_per_second"]) or rx["bits_per_second"] <= 0):
        raise ValueError("Incomplete measurement")
    return {"direction":"server_to_client" if reverse else "client_to_server", "streams":streams,
            "receiver_bps":rx["bits_per_second"],
            "receiver_gbps":round(rx["bits_per_second"]/1e9, 4),
            "retransmits":end["sum_sent"].get("retransmits"),
            "local_cpu_pct":end.get("cpu_utilization_percent",{}).get("host_total"),
            "remote_cpu_pct":end.get("cpu_utilization_percent",{}).get("remote_total")}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", type=endpoint)
    p.add_argument("--port", type=int, default=5201)
    p.add_argument("--path", choices=["wired", "wifi", "routed", "control"], required=True,
                   help="Label only. Use routed for an isolated private WAN/LAN test.")
    p.add_argument("--services", choices=["off", "on", "busy"], required=True,
                   help="Label only. This script never modifies the router.")
    p.add_argument("--seconds", type=int, default=30)
    p.add_argument("--omit", type=int, default=3)
    p.add_argument("--repeat", type=int, default=3)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not (0 < a.port < 65536 and 1 <= a.seconds <= 300 and 0 <= a.omit <= 30 and 1 <= a.repeat <= 10):
        p.error("Check port/time/repetitions")
    if a.out.exists():
        p.error("Choose a new output file")
    if ip_address(a.host).is_loopback and a.path != "control":
        p.error("Loopback only permitted for control tests")
    report = {"utc": datetime.now(timezone.utc).isoformat(), "path":a.path, "services":a.services,
              "seconds":a.seconds, "omit":a.omit, "repeat":a.repeat, "measurements":[], "medians":{}}
    for i in range(a.repeat):
        for streams in (1, 8):
            for reverse in (False, True):
                item = run_test(a, streams, reverse)
                item["round"] = i+1
                report["measurements"].append(item)
                print(i+1, streams, item["direction"], item["receiver_gbps"], "Gbps", flush=True)
    medians_bps = {}
    for direction in ["client_to_server", "server_to_client"]:
        for n in (1,8):
            values = [r["receiver_bps"] for r in report["measurements"]
                      if r["direction"] == direction and r["streams"] == n]
            medians_bps[direction+"_"+str(n)] = statistics.median(values)
    report["medians_bps"] = medians_bps
    report["medians"] = {key: round(value/1e9, 4) for key, value in medians_bps.items()}
    if a.path == "wired" and a.repeat >= 3 and a.seconds >= 20:
        report["both_8stream_medians_at_least_9Gbps"] = all(
            v >= 9_000_000_000 for k,v in medians_bps.items() if k.endswith("_8"))
    with a.out.open("x", encoding="utf-8") as f:
        json.dump(report,f,indent=2)
        f.write("\n")
    print(json.dumps(report["medians"],indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.TimeoutExpired, ValueError, RuntimeError, KeyError) as error:
        print(f"Measurement aborted: {error}",file=sys.stderr)
        sys.exit(1)

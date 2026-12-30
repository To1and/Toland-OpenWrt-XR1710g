#!/usr/bin/env python3
"""Exercise the trusted image's Mihomo over local loopback only. No subscription."""
from contextlib import closing
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import ipaddress
from pathlib import Path
import socket
import struct
import subprocess
import sys
import threading
import time

LOCAL = "127.0.0.1"


def free_port(kind):
    with closing(socket.socket(socket.AF_INET, kind)) as sock:
        sock.bind((LOCAL, 0))
        return sock.getsockname()[1]


class Echo(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"XR1710G loopback")

    def log_message(self, *args):
        pass


def test(root, home):
    with HTTPServer((LOCAL, 0), Echo) as web:
        port = free_port(socket.SOCK_STREAM)
        dns = free_port(socket.SOCK_DGRAM)
        upstream = free_port(socket.SOCK_DGRAM)
        cfg = home / "offline.yaml"
        cfg.write_text(f"""mode: rule
mixed-port: {port}
allow-lan: false
bind-address: 127.0.0.1
log-level: warning
dns:
  enable: true
  listen: 127.0.0.1:{dns}
  enhanced-mode: fake-ip
  fake-ip-range: 198.18.0.1/16
  nameserver:
    - 127.0.0.1:{upstream}
proxies: []
rules:
  - MATCH,DIRECT
""")
        threading.Thread(target=web.serve_forever, daemon=True).start()
        proc = subprocess.Popen(["qemu-aarch64", "-L", root, root/"usr/libexec/mihomo",
                                 "-d", home, "-f", cfg])
        try:
            query = struct.pack("!6H", 42, 256, 1, 0, 0, 0) + b"\x04demo\x07example\0\0\x01\0\x01"
            with closing(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) as s:
                s.connect((LOCAL, dns))
                s.settimeout(.35)
                for i in range(45):
                    if proc.poll() is not None:
                        raise RuntimeError("Mihomo exited early")
                    try:
                        s.send(query)
                        reply = s.recv(2048)
                        break
                    except (TimeoutError, ConnectionRefusedError):
                        time.sleep(.15)
                else:
                    raise RuntimeError("No local DNS reply")
            ident, flags, _, count, _, _ = struct.unpack("!6H", reply[:12])
            address = ipaddress.ip_address(reply[-4:])
            if (ident != 42 or flags & 15 or count != 1 or
                    address not in ipaddress.ip_network("198.18.0.0/16")):
                raise RuntimeError("Invalid synthetic A response")
            print(f"PASS: local DNS demo.example -> {address}")
            with closing(http.client.HTTPConnection(LOCAL, port, timeout=5)) as proxy:
                proxy.request("GET", f"http://127.0.0.1:{web.server_port}/test")
                resp = proxy.getresponse()
                if resp.status != 200 or resp.read() != b"XR1710G loopback":
                    raise RuntimeError("Loopback proxy failed")
            print("PASS: local HTTP via Mihomo mixed port and DIRECT rule")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            web.shutdown()


if __name__ == "__main__":
    test(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())

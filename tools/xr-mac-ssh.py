#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One temporary management address on a disabled, dedicated Mac USB adapter."""
import ipaddress
from pathlib import Path
import re
import subprocess
import sys


# Only this fixed program runs as root. Closing the owner's pipe ends the lease,
# even if the SSH client fails or the unprivileged Python process is killed.
GUARD = r"""
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
dev=$1 ip=$2 peer=$3
disabled() {
    networksetup -listnetworkserviceorder | awk -v dev="$dev" '
        /^\(\*\) / {off=1; next}
        {if (off && $0 ~ /^\(Hardware Port: USB/ && $0 ~ (", Device: " dev "\\)$")) found=1; off=0}
        END {exit !found}'
}
has_ip() { ifconfig "$dev" | awk -v ip="$ip" '$1=="inet" && $2==ip {yes=1} END {exit !yes}'; }
network() {
    netstat -rn -f inet | awk '$1=="default" || $1=="0/1" || $1=="128.0/1" {print $1,$2,$3,$4}'
    netstat -rn -f inet6 | awk '$1=="default" {print $1,$2,$3,$4}'
    scutil --dns | awk '/nameserver\[[[:digit:]]+\] :/{print $3}'
}
cleanup() {
    trap - EXIT
    trap '' INT HUP TERM
    if has_ip; then ifconfig "$dev" inet "$ip" -alias; fi
    if disabled && ! ifconfig "$dev" | grep -Eq '(^|[[:space:]])inet6? '; then
        ifconfig "$dev" down
    fi
    if has_ip; then exit 2; fi
}
disabled || exit 3
state=$(ifconfig "$dev")
if echo "$state" | grep -Eq '(<UP[,>]|(^|[[:space:]])inet6? )'; then exit 4; fi
before=$(network)
trap cleanup EXIT
trap 'exit 5' INT HUP TERM
ifconfig "$dev" inet "$ip" netmask 255.255.255.0 alias
for i in 1 2 3 4 5 6 7 8; do
    sleep 1
    if ifconfig "$dev" | grep -q 'status: active'; then break; fi
done
check() {
    disabled && has_ip && [ "$(network)" = "$before" ] &&
        ifconfig "$dev" | grep -q 'status: active' &&
        route -n get "$peer" | grep -Eq "interface: $dev$"
}
check || exit 6
echo READY
while IFS= read -r -t 20 line; do
    [ "$line" = check ] && check || exit 7
done
"""


def read(*args):
    return subprocess.check_output(args, text=True)


def target(dev, ip, alias):
    if not re.fullmatch(r"en[0-9]+", dev) or not re.fullmatch(r"[a-zA-Z0-9][\w.-]*", alias):
        raise ValueError("请使用 en 接口和已核验的 SSH 别名")
    config = dict(line.split(" ", 1) for line in
                  read("/usr/bin/ssh", "-G", "-T", alias).splitlines() if " " in line)
    if config.get("user") != "root" or config.get("hostkeyalias") != alias:
        raise ValueError("需要 root 和与别名相同的 HostKeyAlias")
    client = ipaddress.IPv4Interface(str(ipaddress.IPv4Address(ip)) + "/24")
    peer = ipaddress.IPv4Address(config["hostname"])
    net = client.network
    reserved = {net.network_address, net.broadcast_address}
    if (not any(net.subnet_of(ipaddress.IPv4Network(s)) for s in
                ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
            or peer not in net or client.ip == peer or reserved & {peer, client.ip}):
        raise ValueError("请用同一私有 /24 的两个不同主机地址")
    for addr, mask in re.findall(r"\binet ([\d.]+) netmask (0x[\da-f]+)", read("/sbin/ifconfig", "-a")):
        prefix = ipaddress.IPv4Network((addr, bin(int(mask, 16)).count("1")), strict=False)
        if prefix.overlaps(net):
            raise ValueError("管理网段和现有接口重叠")
    known = str(Path.home() / ".ssh/known_hosts")
    read("/usr/bin/ssh-keygen", "-F", alias, "-f", known)
    return str(peer), config["port"], known


def connect(dev, ip, alias, command):
    peer, port, known = target(dev, ip, alias)
    args = ["/usr/bin/ssh", "-F", "/dev/null", "-4", "-b", ip, "-p", port,
            "-o", "HostKeyAlias=" + alias, "-o", "StrictHostKeyChecking=yes",
            "-o", "UserKnownHostsFile=" + known, "-o", "UpdateHostKeys=no",
            "-o", "PreferredAuthentications=password", "-o", "IdentityAgent=none",
            "-o", "IdentityFile=none", "-o", "ConnectTimeout=8",
            "-o", "ServerAliveInterval=10", "root@" + peer, *command]
    with subprocess.Popen(["/usr/bin/sudo", "/bin/bash", "--noprofile", "--norc",
                           "-c", GUARD, "xr-link", dev, ip, peer],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as lease:
        if lease.stdout.readline() != "READY\n":
            raise RuntimeError("直连失败。检查 Mac 授权、USB 服务停用状态、网线和路由")
        with subprocess.Popen(args) as ssh:
            try:
                while ssh.poll() is None:
                    if lease.poll() is not None:
                        raise RuntimeError("直连已中断，请核对网络")
                    try:
                        ssh.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        lease.stdin.write("check\n")
                        lease.stdin.flush()
            finally:
                if ssh.poll() is None:
                    ssh.terminate()
        lease.stdin.close()
        if lease.wait() != 0:
            raise RuntimeError("网络状态异常，请检查 USB 网卡地址")
        return ssh.returncode


if __name__ == "__main__":
    if sys.platform != "darwin" or len(sys.argv) < 4:
        sys.exit("macOS: xr-mac-ssh.py <enN> <临时 IPv4> <SSH 别名> [远程命令 ...]")
    try:
        sys.exit(connect(*sys.argv[1:4], sys.argv[4:]))
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        sys.exit(130)

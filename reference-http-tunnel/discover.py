# discover.py — tự tìm server C2 khi IP hai máy ngẫu nhiên (DHCP / khác lớp).
# Server : discover.announce(VALID_TOKENS, C2_PORT, PROXY_PORT)  -> UDP 18444 trả lời "C2DISCOVER <token>"
# Agent  : discover.find(TOKEN) -> {"host","c2_port","proxy_port"} | None  (broadcast trước, quét /24 sau)
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request

UDP_PORT = int(os.environ.get("DISC_PORT", "18444"))
C2_PORT = int(os.environ.get("C2_PORT", "18443"))
PROXY_PORT = int(os.environ.get("PROXY_PORT", "18081"))


def local_networks():
    """[(ip, broadcast, cidr)] cho các interface IPv4 đang bật — stdlib, không cần psutil."""
    out = []
    if sys.platform.startswith("linux"):
        try:
            txt = subprocess.run(["ip", "-4", "-o", "addr", "show", "scope", "global"],
                                 capture_output=True, text=True, timeout=5).stdout
            for m in re.finditer(r"inet (\d+\.\d+\.\d+\.\d+)/(\d+)", txt):
                iface = ipaddress.IPv4Interface(f"{m.group(1)}/{m.group(2)}")
                out.append((str(iface.ip), str(iface.network.broadcast_address), str(iface.network)))
        except Exception:
            pass
    if not out:
        # Windows / khác: IP đi route mặc định, giả định /24
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            net = ipaddress.IPv4Network(ip + "/24", strict=False)
            out.append((ip, str(net.broadcast_address), str(net)))
        except Exception:
            pass
    if not out:
        out.append(("127.0.0.1", "255.255.255.255", "127.0.0.0/8"))
    return out


def _broadcast_targets():
    t = ["255.255.255.255"]
    for _, brd, _ in local_networks():
        if brd not in t:
            t.append(brd)
    return t


def announce(tokens, c2_port=None, proxy_port=None, udp_port=None):
    """Chạy nền trên server: nghe UDP broadcast, trả IP của interface nhìn thấy máy hỏi."""
    c2_port = c2_port or C2_PORT
    proxy_port = proxy_port or PROXY_PORT
    udp_port = udp_port or UDP_PORT
    valid = set(tokens)

    def loop():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("0.0.0.0", udp_port))
        except OSError:
            return                   # đã có server khác chiếm cổng discover
        s.settimeout(1.0)
        while True:
            try:
                data, addr = s.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break
            p = data.decode("utf-8", "ignore").split()
            if len(p) < 2 or p[0] != "C2DISCOVER" or p[1] not in valid:
                continue
            src = "127.0.0.1"
            try:
                tmp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                tmp.connect(addr)            # chỉ để tra IP interface, không gửi gì
                src = tmp.getsockname()[0]
                tmp.close()
            except OSError:
                pass
            rep = json.dumps({"service": "c2", "host": src, "c2_port": c2_port,
                              "proxy_port": proxy_port}).encode()
            try:
                s.sendto(rep, addr)
            except OSError:
                pass

    threading.Thread(target=loop, daemon=True).start()


def _probe_http(host, port, token):
    """Xác minh host là C2 thật qua GET /discover (không đụng session agent)."""
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with op.open(f"http://{host}:{port}/discover?token={token}", timeout=2) as r:
            d = json.loads(r.read().decode("utf-8"))
        if d.get("service") == "c2":
            return d
    except Exception:
        pass
    return None


def scan(token, c2_port=None, timeout=0.15):
    """Dự phòng khi broadcast bị chặn: quét cổng C2 trong các subnet nội bộ."""
    c2_port = c2_port or C2_PORT
    hosts = []
    for ip, _, cidr in local_networks():
        net = ipaddress.IPv4Network(cidr, strict=False)
        if net.prefixlen < 22:                 # docker /16 … → cắt /24 cho khỏi quét cả /16
            net = ipaddress.IPv4Network(ip + "/24", strict=False)
        for h in net.hosts():
            hosts.append(str(h))
    if not hosts:
        return None
    from concurrent.futures import ThreadPoolExecutor

    def probe(h):
        try:
            with socket.socket() as c:
                c.settimeout(timeout)
                return h if c.connect_ex((h, c2_port)) == 0 else None
        except OSError:
            return None

    found = []
    with ThreadPoolExecutor(max_workers=128) as ex:
        for h in ex.map(probe, hosts):
            if h:
                found.append(h)
    for h in found:
        d = _probe_http(h, c2_port, token)
        if d:
            d.setdefault("host", h)
            d.setdefault("c2_port", c2_port)
            return d
    return None


def find(token, timeout=2.5, c2_port=None, udp_port=None):
    c2_port = c2_port or C2_PORT
    udp_port = udp_port or UDP_PORT
    msg = ("C2DISCOVER " + token).encode()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.settimeout(0.3)
    for t in _broadcast_targets():
        try:
            s.sendto(msg, (t, udp_port))
        except OSError:
            pass
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            data, addr = s.recvfrom(512)
        except socket.timeout:
            continue
        except OSError:
            break
        try:
            r = json.loads(data.decode("utf-8"))
        except Exception:
            continue
        if r.get("service") == "c2":
            s.close()
            return r
    s.close()
    return scan(token, c2_port)

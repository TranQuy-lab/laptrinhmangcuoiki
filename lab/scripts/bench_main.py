#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thí nghiệm 1–2 — đo thực nghiệm trên lab chính (chạy từ container att).

  - Tải 2 MiB qua CONNECT + TLS tới portal (pivot2) 3 lần: thời gian, tốc độ,
    số poll, số frame, byte đã chuyển (đọc /status trước/sau).
  - 20 request HTTP nhỏ qua proxy absolute-URI (pivot1 -> wiki): độ trễ median/p95.
  - 4 tunnel đồng thời (mỗi tunnel tải 2 MiB) để thấy mô hình multiplexing
    nhiều tunnel trên cùng kênh HTTP long-poll.

In JSON ra stdout; bench_netem.py/exp_reject.py chạy riêng.
"""
from __future__ import annotations

import concurrent.futures
import http.client
import json
import os
import socket
import ssl
import statistics
import time
import urllib.request

C2 = os.environ.get("BENCH_C2", "172.28.10.10")
PROXY_PORT = int(os.environ.get("BENCH_PROXY_PORT", "8081"))
WIKI = os.environ.get("BENCH_WIKI", "172.28.20.30")
PORTAL = os.environ.get("BENCH_PORTAL", "172.28.40.60")
TOKEN = os.environ.get("PIVOT_TOKEN", "pivot-lab-token-2026")
CA = os.environ.get("PIVOT_CA", "/certs/ca.pem")


def status(port: int) -> dict:
    req = urllib.request.Request(f"http://{C2}:{port}/status", headers={"X-Agent-Token": TOKEN})
    return json.loads(urllib.request.urlopen(req, timeout=5).read())


def connect_http_get(host: str, path: str = "/", tls_name: str | None = None, size: int = 0) -> dict:
    ctx = ssl.create_default_context(cafile=CA)
    t0 = time.perf_counter()
    s = socket.create_connection((C2, PROXY_PORT), timeout=20)
    s.sendall(f"CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n".encode())
    hdr = b""
    while b"\r\n\r\n" not in hdr:
        hdr += s.recv(1)
    if b"200" not in hdr.split(b"\r\n")[0]:
        raise RuntimeError("CONNECT lỗi: " + hdr[:100].decode("latin-1"))
    t_connect = time.perf_counter() - t0
    ss = ctx.wrap_socket(s, server_hostname=tls_name or host)
    t_tls = time.perf_counter() - t0
    ss.sendall(f"GET {path} HTTP/1.1\r\nHost: {tls_name or host}\r\nConnection: close\r\n\r\n".encode())
    total = 0
    head = b""
    in_body = False
    t_first = None
    while True:
        chunk = ss.recv(65536)
        if not chunk:
            break
        if in_body:
            if t_first is None:
                t_first = time.perf_counter() - t0
            total += len(chunk)
        else:
            head += chunk
            if b"\r\n\r\n" in head:
                h, rest = head.split(b"\r\n\r\n", 1)
                status_line = h.split(b"\r\n")[0]
                if b" 200 " not in status_line:
                    raise RuntimeError("HTTP lỗi: " + status_line[:80].decode("latin-1"))
                in_body = True
                total += len(rest)
                if rest and t_first is None:
                    t_first = time.perf_counter() - t0
    t_end = time.perf_counter() - t0
    ss.close()
    return {"status": 200, "bytes": total, "connect_s": round(t_connect, 4), "tls_done_s": round(t_tls, 4),
            "ttfb_s": round(t_first or 0, 4), "total_s": round(t_end, 4),
            "bps": round(total / t_end) if total else 0, "expect": size}


def http_via_proxy(n: int = 20) -> dict:
    lat = []
    size = 0
    for _ in range(n):
        t0 = time.perf_counter()
        c = http.client.HTTPConnection(C2, PROXY_PORT, timeout=20)
        c.request("GET", f"http://{WIKI}/", headers={"Host": WIKI})
        r = c.getresponse()
        body = r.read()
        lat.append((time.perf_counter() - t0) * 1000)
        size = len(body)
        c.close()
    lat_sorted = sorted(lat)
    p95 = lat_sorted[min(len(lat_sorted) - 1, int(round(0.95 * (len(lat) - 1))))]
    return {"n": n, "body_bytes": size, "median_ms": round(statistics.median(lat), 2),
            "min_ms": round(min(lat), 2), "p95_ms": round(p95, 2),
            "mean_ms": round(statistics.mean(lat), 2)}


def main() -> None:
    out: dict = {"config": {"c2": C2, "proxy_port": PROXY_PORT, "wiki": WIKI, "portal": PORTAL}}
    big = os.environ.get("BENCH_BIG_BYTES")
    size = int(big) if big else 2 * 1024 * 1024

    # --- 1. throughput 1 tunnel, 3 lần
    s0 = status(8082)
    runs = []
    t_all = time.perf_counter()
    for _ in range(3):
        runs.append(connect_http_get(PORTAL, "/big.bin", tls_name="portal.internal", size=size))
    t_all = time.perf_counter() - t_all
    s1 = status(8082)
    assert all(r["bytes"] == size for r in runs), [r["bytes"] for r in runs]
    out["throughput"] = {
        "file_bytes": size, "runs": runs,
        "median_total_s": round(statistics.median(r["total_s"] for r in runs), 3),
        "median_bps": round(statistics.median(r["bps"] for r in runs)),
        "median_kbps": round(statistics.median(r["bps"] for r in runs) / 1000, 1),
        "pivot2_polls_delta": s1["polls"] - s0["polls"],
        "frames_tx_delta": s1["stats"]["frames_tx"] - s0["stats"]["frames_tx"],
        "frames_rx_delta": s1["stats"]["frames_rx"] - s0["stats"]["frames_rx"],
        "down_bytes_delta": s1["stats"]["down_bytes"] - s0["stats"]["down_bytes"],
        "idle_polls_delta": s1["stats"].get("idle_polls", 0) - s0["stats"].get("idle_polls", 0),
    }

    # --- 2. độ trễ HTTP nhỏ qua proxy absolute-URI (pivot1 -> wiki)
    out["small_http"] = http_via_proxy(20)

    # --- 3. 4 tunnel đồng thời, mỗi tunnel 2 MiB
    s0 = status(8082)
    t0 = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(connect_http_get, PORTAL, "/big.bin", "portal.internal", size) for _ in range(4)]
        results = [f.result() for f in futs]
    dt = time.perf_counter() - t0
    s1 = status(8082)
    assert all(r["bytes"] == size for r in results), [r["bytes"] for r in results]
    total = size * 4
    out["concurrent4"] = {
        "tunnels": 4, "each_bytes": size, "total_bytes": total, "wall_s": round(dt, 3),
        "aggregate_bps": round(total / dt), "aggregate_kbps": round(total / dt / 1000, 1),
        "per_tunnel_total_s": [r["total_s"] for r in results],
        "pivot2_polls_delta": s1["polls"] - s0["polls"],
        "down_bytes_delta": s1["stats"]["down_bytes"] - s0["stats"]["down_bytes"],
        "idle_polls_delta": s1["stats"].get("idle_polls", 0) - s0["stats"].get("idle_polls", 0),
    }

    # --- 4. kiểm tra chặn LAN: att không có route trực tiếp tới wiki/portal
    direct = {}
    for name, ip in (("wiki", WIKI), ("portal", PORTAL)):
        try:
            s = socket.create_connection((ip, 80), timeout=2)
            s.close()
            direct[name] = "unexpected-open"
        except OSError as exc:
            direct[name] = type(exc).__name__ + ": " + str(exc)
    out["direct_blocked"] = direct
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

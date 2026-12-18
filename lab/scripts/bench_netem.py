#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thí nghiệm 3 — ảnh hưởng của RTT tới throughput kênh HTTP long-poll.

Chạy TỪ container att (đã ở mạng edge). Script tự bật tc netem trên eth0 của
chính container att (chỉ ảnh hưởng chiều att -> c2, tức chiều request/ACK),
lần lượt các mức RTT, đo tốc độ tải 2 MiB qua CONNECT + TLS tới portal
(172.28.40.60/ big.bin, pivot2) rồi tắt netem.

Mỗi mức RTT đo 3 lần, lấy trung vị. In JSON: [{rtt_ms, samples, median_bps, kbps}].
"""
from __future__ import annotations

import json
import os
import socket
import ssl
import statistics
import subprocess
import sys
import time

C2 = os.environ.get("BENCH_HOST", "172.28.10.10")
PORT = int(os.environ.get("BENCH_PORT", "8081"))
TARGET = os.environ.get("BENCH_TARGET", "172.28.40.60")
PATH = os.environ.get("BENCH_PATH", "/big.bin")
TLS_NAME = os.environ.get("BENCH_TLS_NAME", "")   # SNI khi cert cấp cho tên khác IP đích
IFACE = os.environ.get("BENCH_IFACE", "eth0")
SIZE = int(os.environ.get("BENCH_SIZE", str(2 * 1024 * 1024)))
LEVELS = [0, 20, 80]          # ms RTT (mỗi chiều level/2)
REPEATS = 3


def netem_ms(ms: float) -> None:
    subprocess.run(["tc", "qdisc", "del", "dev", IFACE, "root"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if ms > 0:
        subprocess.run(["tc", "qdisc", "add", "dev", IFACE, "root", "netem",
                        "delay", f"{ms / 2:.1f}ms", "limit", "10000"], check=True)


def fetch_once() -> dict:
    ctx = ssl.create_default_context(cafile="/certs/ca.pem")
    t0 = time.perf_counter()
    s = socket.create_connection((C2, PORT), timeout=20)
    s.sendall(f"CONNECT {TARGET}:443 HTTP/1.1\r\nHost: {TARGET}:443\r\n\r\n".encode())
    hdr = b""
    while b"\r\n\r\n" not in hdr:
        hdr += s.recv(1)
    t_connect = time.perf_counter() - t0
    if b"200" not in hdr.split(b"\r\n")[0]:
        raise RuntimeError("CONNECT lỗi: " + hdr[:80].decode("latin-1"))
    ss = ctx.wrap_socket(s, server_hostname=TLS_NAME or TARGET)
    t_tls = time.perf_counter() - t0
    ss.sendall(f"GET {PATH} HTTP/1.1\r\nHost: {TARGET}\r\nConnection: close\r\n\r\n".encode())
    total = 0
    head = b""
    in_body = False
    t_first = None
    while True:
        chunk = ss.recv(65536)
        if not chunk:
            break
        if not in_body:
            head += chunk
            if b"\r\n\r\n" in head:
                h, rest = head.split(b"\r\n\r\n", 1)
                assert b" 200 " in h.split(b"\r\n")[0], h[:80]
                in_body = True
                total += len(rest)
                if rest and t_first is None:
                    t_first = time.perf_counter() - t0
        else:
            if t_first is None:
                t_first = time.perf_counter() - t0
            total += len(chunk)
    t_end = time.perf_counter() - t0
    ss.close()
    assert total == SIZE, f"nhận {total} byte, mong đợi {SIZE}"
    return {"bytes": total, "connect_s": t_connect, "tls_s": t_tls,
            "ttfb_s": t_first or 0, "total_s": t_end, "bps": total / t_end}


def main() -> None:
    out = []
    try:
        for ms in LEVELS:
            netem_ms(ms)
            samples = []
            for _ in range(REPEATS):
                samples.append(fetch_once())
            # Đo RTT thực của kết nối TCP att->c2 (SYN/SYN-ACK) với netem đang bật
            rtt_samples = []
            for _ in range(5):
                t0 = time.perf_counter()
                s = socket.create_connection((C2, PORT), timeout=5)
                rtt_samples.append((time.perf_counter() - t0) * 1000)
                s.close()
            bps = [x["bps"] for x in samples]
            out.append({
                "netem_ms": ms,
                "tcp_connect_rtt_ms": round(statistics.median(rtt_samples), 2),
                "runs": [{k: round(v, 4) if isinstance(v, float) else v for k, v in x.items()} for x in samples],
                "median_total_s": round(statistics.median(x["total_s"] for x in samples), 3),
                "median_bps": round(statistics.median(bps)),
                "kbps": round(statistics.median(bps) / 1000, 1),
            })
            print(f"netem={ms}ms  RTT={out[-1]['tcp_connect_rtt_ms']:.1f}ms  "
                  f"total={out[-1]['median_total_s']}s  {out[-1]['kbps']} KB/s", file=sys.stderr, flush=True)
    finally:
        netem_ms(0)
    print(json.dumps({"iface": IFACE, "size": SIZE, "levels": out}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thí nghiệm 1a — baseline trực tiếp trong lab (không qua đường hầm).

Chạy BÊN TRONG container đứng cạnh target (np-agent2: thấy portal; np-agent1:
thấy wiki), đo ping TCP + tải 2 MiB trực tiếp. Dùng làm mốc so sánh với số
đo qua đường hầm ở bench_main.py.

  docker exec -i np-agent2 python3 /scripts/exp_baseline.py http://172.28.40.60 2097152
  docker exec -i np-agent1 python3 /scripts/exp_baseline.py http://172.28.20.30
"""
from __future__ import annotations

import http.client
import json
import statistics
import sys
import time
import urllib.parse

base = sys.argv[1] if len(sys.argv) > 1 else "http://172.28.40.60"
size = int(sys.argv[2]) if len(sys.argv) > 2 else 0
u = urllib.parse.urlsplit(base)

lat = []
body = b""
for _ in range(20):
    t0 = time.perf_counter()
    c = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=10)
    c.request("GET", "/")
    r = c.getresponse()
    body = r.read()
    lat.append((time.perf_counter() - t0) * 1000)
    c.close()
lat.sort()

out = {"target": base, "small_http": {"n": len(lat), "body_bytes": len(body),
       "median_ms": round(statistics.median(lat), 2),
       "p95_ms": round(lat[min(len(lat) - 1, int(round(0.95 * (len(lat) - 1))))], 2)}}

if size:
    runs = []
    for _ in range(3):
        t0 = time.perf_counter()
        c = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=30)
        c.request("GET", "/big.bin")
        r = c.getresponse()
        n = 0
        while True:
            chunk = r.read(65536)
            if not chunk:
                break
            n += len(chunk)
        dt = time.perf_counter() - t0
        c.close()
        assert n == size, n
        runs.append({"bytes": n, "total_s": round(dt, 4), "bps": round(n / dt)})
    out["throughput"] = {"runs": runs, "median_total_s": round(statistics.median(r["total_s"] for r in runs), 4),
                         "median_bps": round(statistics.median(r["bps"] for r in runs)),
                         "median_kbps": round(statistics.median(r["bps"] for r in runs) / 1000, 1)}
print(json.dumps(out, indent=1))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Thí nghiệm 4 — từ chối khi sai token và khi certificate pin sai.

Chạy TỪ container att (hoặc máy có route tới c2). Mỗi kịch bản spawn một tiến
trình con chạy agent.Agent() thật với biến môi trường thay đổi, đếm số lần poll
thành công trước khi agent tự dừng.

  A. token đúng, pin đúng              -> agent chạy (baseline)
  B. token sai,  pin đúng              -> C2 trả 404 -> agent dừng, 0 poll thành công
  C. token đúng, pin sai (0...0)        -> certificate pin mismatch -> agent dừng
  D. token đúng, CA lab, không pin      -> TLS vẫn xác thực chuỗi CA + hostname -> OK
  N4. C2 nhận token sai, gọi /exec      -> 404, không thực thi

In JSON ra stdout: danh sách {case, polls, alive, rejected, error}.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TUNNEL = os.path.dirname(HERE)
DRIVER = r"""
import json, os, sys, time
sys.path.insert(0, sys.argv[1])
import agent as A
A.HTTP_TIMEOUT = 3.0
a = A.Agent()
start = time.time()
polls = 0
err = ''
orig = a.c2.post_json
def wrap(path, obj):
    global polls
    r = orig(path, obj)
    polls += 1
    return r
a.c2.post_json = wrap
try:
    while time.time() - start < float(sys.argv[2]) and a.alive:
        try:
            busy = a.poll_once()
        except A.Rejected:
            a.rejected = True; a.alive = False; err = 'rejected (HTTP 404)'; break
        except Exception as e:
            err = type(e).__name__ + ': ' + str(e)[:180]
            time.sleep(0.2); continue
        if not busy:
            time.sleep(0.05)
except KeyboardInterrupt:
    pass
print(json.dumps({'polls': polls, 'alive': a.alive, 'rejected': a.rejected, 'error': err}))
"""


def run_case(name: str, env_extra: dict, wait: float = 2.5) -> dict:
    env = os.environ.copy()
    env.update(env_extra)
    env["PIVOT_C2"] = env.get("PIVOT_C2_PROBE", "https://c2.edge.lab:8443")
    env["PIVOT_CA"] = env.get("PIVOT_CA", "/certs/ca.pem")
    env["PIVOT_SID"] = "probe-" + name
    env["PIVOT_MAX_BYTES"] = "4096"
    proc = subprocess.run([sys.executable, "-c", DRIVER, TUNNEL, str(wait)], env=env,
                          capture_output=True, text=True, timeout=wait + 20)
    out = (proc.stdout.strip().splitlines() or ["{}"])[-1]
    try:
        res = json.loads(out)
    except ValueError:
        res = {"polls": 0, "alive": True, "rejected": False,
               "error": "parse: " + out[:120] + " | " + proc.stderr[-200:]}
    res["case"] = name
    return res


def main() -> None:
    base = {
        "PIVOT_TOKEN": os.environ.get("PIVOT_TOKEN", "pivot-lab-token-2026"),
        "PIVOT_PIN": os.environ.get("PIVOT_PIN", ""),
    }
    cases = [
        ("A-dung-het", {}),
        ("B-sai-token", {"PIVOT_TOKEN": "sai-token-123"}),
        ("C-sai-pin", {"PIVOT_PIN": "0" * 64}),
        ("D-chi-CA-khong-pin", {"PIVOT_PIN": ""}),
    ]
    results = [run_case(name, dict(base, **over)) for name, over in cases]
    print(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

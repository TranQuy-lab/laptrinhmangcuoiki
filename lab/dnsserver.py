#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DNS responder tối giản cho lab (chỉ thư viện chuẩn, UDP + TCP).

Phục vụ bản ghi A cho vài tên nội bộ; tên ngoài vùng -> NOERROR rỗng.
Dùng thay cho dnsmasq để lab chạy hoàn toàn offline trong mạng nội bộ Docker.
"""
from __future__ import annotations

import os
import socket
import struct
import threading

ZONE: dict[str, str] = {}
for item in os.environ.get(
    "PIVOT_DNS",
    "wiki.dmz.lab=172.28.20.30,portal.internal=172.28.40.60,"
    "vault.core=172.28.61.1,c2.edge.lab=172.28.10.10",
).split(","):
    if "=" in item:
        name, _, ip = item.partition("=")
        ZONE[name.strip().lower().rstrip(".")] = ip.strip()


def parse_question(data: bytes) -> tuple[int, str, int, int] | None:
    if len(data) < 12:
        return None
    (qid,) = struct.unpack("!H", data[:2])
    pos = 12
    labels: list[str] = []
    while pos < len(data):
        n = data[pos]
        pos += 1
        if n == 0:
            break
        if n & 0xC0:
            return None
        labels.append(data[pos:pos + n].decode("ascii", "replace"))
        pos += n
    if pos + 4 > len(data):
        return None
    qtype, qclass = struct.unpack("!HH", data[pos:pos + 4])
    return qid, ".".join(labels).lower(), qtype, qclass


def build_reply(req: bytes, qid: int, name: str, qtype: int, qclass: int) -> bytes:
    question = req[12:req.index(b"\x00", 12) + 5] if b"\x00" in req[12:] else b""
    ip = ZONE.get(name)
    answers = b""
    count = 0
    if ip and qtype == 1 and qclass == 1:
        answers = b"\xc0\x0c" + struct.pack("!HHIH", 1, 1, 60, 4) + socket.inet_aton(ip)
        count = 1
    flags = 0x8180 if ip or qtype in (1, 28) else 0x8183
    header = struct.pack("!HHHHHH", qid, flags, 1, count, 0, 0)
    return header + question + answers


def handle_udp(sock: socket.socket) -> None:
    while True:
        try:
            data, addr = sock.recvfrom(4096)
            parsed = parse_question(data)
            if not parsed:
                continue
            reply = build_reply(data, *parsed)
            sock.sendto(reply, addr)
        except Exception:  # noqa: BLE001
            continue


def handle_tcp(conn: socket.socket) -> None:
    try:
        head = conn.recv(2)
        if len(head) < 2:
            return
        (n,) = struct.unpack("!H", head)
        data = b""
        while len(data) < n:
            chunk = conn.recv(n - len(data))
            if not chunk:
                return
            data += chunk
        parsed = parse_question(data)
        if not parsed:
            return
        reply = build_reply(data, *parsed)
        conn.sendall(struct.pack("!H", len(reply)) + reply)
    finally:
        conn.close()


def main():
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    udp.bind(("0.0.0.0", 53))
    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    tcp.bind(("0.0.0.0", 53))
    tcp.listen(16)
    print(f"[dns] zone={ZONE}", flush=True)
    threading.Thread(target=handle_udp, args=(udp,), daemon=True).start()
    while True:
        conn, _ = tcp.accept()
        threading.Thread(target=handle_tcp, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()

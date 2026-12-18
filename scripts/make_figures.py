#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Vẽ toàn bộ hình minh hoạ cho báo cáo NetPivot (PNG, tiếng Việt).

Đọc số đo thực từ report_assets/*.json để các biểu đồ luôn khớp số liệu.
Chạy:  python3 scripts/make_figures.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report_assets"
OUT.mkdir(exist_ok=True)
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#123B63"; BLUE = "#2D6CDF"; TEAL = "#0E9F8A"; AMBER = "#D98B1F"
RED = "#C94A4A"; LIGHT = "#F2F6FB"; GRAY = "#5B6573"; INK = "#1F2937"; PURPLE = "#7C4DCC"


def load(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def canvas(w=12, h=6.2, xlim=(0, 12), ylim=None):
    fig, ax = plt.subplots(figsize=(w, h), dpi=180)
    ax.set_xlim(*xlim); ax.set_ylim(*(ylim if ylim is not None else (0, h))); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, body="", fc=LIGHT, ec=NAVY, tc=INK, fs=10.5, bfs=8.6):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.14",
                       linewidth=1.6, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(p)
    if body:
        ax.text(x + w / 2, y + h * 0.70, title, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=tc, zorder=3)
        ax.text(x + w / 2, y + h * 0.32, body, ha="center", va="center",
                fontsize=bfs, color=GRAY, zorder=3, linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=tc, zorder=3, linespacing=1.3)
    return p


def arrow(ax, p1, p2, text="", color=BLUE, lw=1.8, style="-|>", rad=0.0,
          fs=8.4, label_off=(0, 0.16), ls="-", ha="center"):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=14, linewidth=lw,
                        color=color, connectionstyle=f"arc3,rad={rad}", zorder=4,
                        linestyle=ls, shrinkA=3, shrinkB=3)
    ax.add_patch(a)
    if text:
        mx = (p1[0] + p2[0]) / 2 + label_off[0]
        my = (p1[1] + p2[1]) / 2 + label_off[1]
        ax.text(mx, my, text, ha=ha, va="center", fontsize=fs, color=color,
                bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.92), zorder=5)


def save(fig, name: str):
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  ->", name)


# ---------------------------------------------------------------- 1. NAT
def fig_nat():
    fig, ax = canvas(12, 6.0)
    ax.text(6, 5.62, "NAT/PAT: kết nối đi ra tạo mục ánh xạ, kết nối đi vào không hẹn bị chặn",
            ha="center", fontsize=12.6, fontweight="bold", color=NAVY)
    box(ax, 0.35, 2.05, 3.0, 2.3, "Máy trong LAN", "10.0.0.5:53422\n(agent / pivot host)", fc="#EAF2FF", ec=BLUE)
    box(ax, 4.5, 1.9, 3.0, 2.6, "NAT / Firewall", "Bảng ánh xạ tạm thời\n10.0.0.5:53422\n⇄ 203.0.113.7:61001", fc="#FFF6E6", ec=AMBER)
    box(ax, 8.65, 2.05, 3.0, 2.3, "Server ngoài Internet", "203.0.113.10:443\n(C2 / proxy relay)", fc="#E9F8F4", ec=TEAL)
    arrow(ax, (3.35, 3.85), (4.5, 3.85), "SYN → 203.0.113.10:443", color=BLUE, label_off=(0, 0.22))
    arrow(ax, (7.5, 3.65), (8.65, 3.65), "src 203.0.113.7:61001", color=BLUE, label_off=(0, -0.22))
    arrow(ax, (8.65, 2.75), (7.5, 2.75), "SYN-ACK quay về", color=TEAL, label_off=(0, -0.22))
    arrow(ax, (4.5, 2.55), (3.35, 2.55), "dnat → 10.0.0.5:53422", color=TEAL, label_off=(0, -0.22))
    arrow(ax, (10.15, 1.55), (5.95, 0.95), "Kết nối mới từ ngoài vào 10.0.0.5: không có mục trong bảng → bị bỏ",
          color=RED, rad=-0.15, ls=(0, (4, 3)), label_off=(0, -0.05), fs=8.2)
    ax.text(6, 0.28, "Hệ quả thiết kế: phía sau NAT phải là bên chủ động mở kết nối ra ngoài (reverse tunnel / polling).",
            ha="center", fontsize=9.3, color=INK, style="italic")
    save(fig, "fig1_nat.png")


# ---------------------------------------------------------------- 2. HTTP proxy absolute-URI / CONNECT
def fig_http_proxy():
    fig, ax = canvas(12, 6.6, ylim=(0, 6.6))
    ax.text(6, 6.2, "Hai chế độ của HTTP proxy: absolute-URI (HTTP) và CONNECT (tunnel TCP)",
            ha="center", fontsize=12.6, fontweight="bold", color=NAVY)
    box(ax, 0.35, 3.9, 2.7, 1.55, "curl / trình duyệt", "client", fc="#EAF2FF", ec=BLUE)
    box(ax, 4.6, 3.9, 2.8, 1.55, "HTTP proxy", ":8081", fc="#FFF6E6", ec=AMBER)
    box(ax, 8.9, 3.9, 2.7, 1.55, "Server đích", "wiki :80", fc="#E9F8F4", ec=TEAL)
    arrow(ax, (3.05, 4.78), (4.6, 4.78), "GET http://172.28.20.30/ HTTP/1.1", color=BLUE, label_off=(0, 0.24), fs=8)
    arrow(ax, (7.4, 4.5), (8.9, 4.5), "GET / HTTP/1.1", color=BLUE, label_off=(0, -0.22), fs=8)
    arrow(ax, (8.9, 4.12), (7.4, 4.12), "200 OK + body", color=TEAL, label_off=(0, -0.22), fs=8)
    ax.text(6, 3.48, "Proxy đọc được URL, method, header — HTTP không mã hoá đầu-cuối",
            ha="center", fontsize=8.8, color=GRAY, style="italic")
    box(ax, 0.35, 0.85, 2.7, 1.7, "curl / trình duyệt", "TLS client", fc="#EAF2FF", ec=BLUE)
    box(ax, 4.6, 0.85, 2.8, 1.7, "HTTP proxy", "chỉ chuyển byte", fc="#FFF6E6", ec=AMBER)
    box(ax, 8.9, 0.85, 2.7, 1.7, "Server đích", "portal :443", fc="#E9F8F4", ec=TEAL)
    arrow(ax, (3.05, 2.0), (4.6, 2.0), "CONNECT 172.28.40.60:443", color=BLUE, label_off=(0, 0.24), fs=8)
    arrow(ax, (4.6, 1.55), (3.05, 1.55), "200 Connection Established", color=TEAL, label_off=(0, -0.24), fs=8)
    arrow(ax, (3.05, 1.2), (8.9, 1.2), "TLS handshake + dữ liệu mã hoá đầu-cuối (proxy chỉ thấy byte)",
          color=NAVY, rad=-0.16, label_off=(0, -0.42), fs=8.2)
    ax.text(6, 0.28, "CONNECT biến HTTP proxy thành ống dẫn TCP trong suốt; TLS vẫn do hai đầu tự xác thực.",
            ha="center", fontsize=9.3, color=INK, style="italic")
    save(fig, "fig1_http_proxy.png")


# ---------------------------------------------------------------- 3. Kiến trúc NetPivot
def fig_architecture():
    fig, ax = canvas(13.2, 7.2, xlim=(0, 13.2), ylim=(0, 7.2))
    ax.text(6.6, 6.86, "Kiến trúc NetPivot: C2 long-poll đa pivot + HTTP proxy + tunnel CONNECT nhiều luồng",
            ha="center", fontsize=12.4, fontweight="bold", color=NAVY)
    # zones
    ax.add_patch(Rectangle((0.2, 0.55), 4.25, 5.9, fc="#F7FAFD", ec="#B7C7DA", lw=1.2, ls="--", zorder=0))
    ax.text(2.32, 6.22, "Vùng Internet / C2  (edge 172.28.10.0/24)", ha="center", fontsize=8.6, color=NAVY, fontweight="bold")
    ax.add_patch(Rectangle((4.73, 0.55), 3.45, 5.9, fc="#F4FBF9", ec="#9ED8CB", lw=1.2, ls="--", zorder=0))
    ax.text(6.45, 6.22, "Pivot hosts (2 chân)", ha="center", fontsize=8.6, color=TEAL, fontweight="bold")
    ax.add_patch(Rectangle((8.46, 0.55), 4.55, 5.9, fc="#FFFBF3", ec="#E6C893", lw=1.2, ls="--", zorder=0))
    ax.text(10.73, 6.22, "Phân đoạn nội bộ cách ly (DMZ / Core)", ha="center", fontsize=8.6, color="#8A5A12", fontweight="bold")

    # server box
    box(ax, 0.42, 3.05, 3.82, 2.9, "", "", fc="#EAF2FF", ec=BLUE)
    ax.text(2.33, 5.68, "server.py — C2 + Egress proxy", ha="center", fontsize=9.6, fontweight="bold", color=INK)
    ax.plot([0.62, 4.04], [5.50, 5.50], color="#B7C7DA", lw=0.9)
    ax.text(0.62, 5.26, "C2 long-poll (2 listener riêng):", fontsize=7.7, color=INK, fontweight="bold", va="center")
    ax.text(0.62, 4.90, ":8080 / :8443  → pivot1\n:8082 / :8442  → pivot2", fontsize=7.6, color=GRAY, family="DejaVu Sans Mono", va="center")
    ax.plot([0.62, 4.04], [4.58, 4.58], color="#B7C7DA", lw=0.9)
    ax.text(0.62, 4.38, "HTTP proxy :8081 — absolute-URI + CONNECT", fontsize=7.7, color=INK, fontweight="bold", va="center")
    ax.text(0.62, 4.04, "route CIDR: longest-prefix\n172.28.20/24→pivot1  DMZ\n172.28.40/24→pivot2  Core", fontsize=7.5, color=GRAY, va="center", family="DejaVu Sans Mono")
    ax.text(0.62, 3.36, "AgentState: tunnels{cid}, tasks, cond, stats", fontsize=7.4, color=GRAY, va="center")

    box(ax, 0.42, 0.95, 3.82, 1.55, "att — máy tấn công (chỉ ở edge)", "curl -x http://172.28.10.10:8081\nkhông có route tới DMZ / Core", fc="#FDECEC", ec=RED, fs=9.4, bfs=8.0)

    # agents
    box(ax, 4.95, 3.85, 3.0, 2.05, "", "", fc="#E9F8F4", ec=TEAL)
    ax.text(6.45, 5.42, "agent1 — pivot1 (DMZ)", ha="center", fontsize=9.4, fontweight="bold", color=INK)
    ax.text(6.45, 4.90, "eth dmz 172.28.20.11\neth edge 172.28.10.11\nPOST /agent/poll (HTTPS+pin)\nroute: 172.28.20.0/24", ha="center", fontsize=7.6, color=GRAY, va="center", family="DejaVu Sans Mono", linespacing=1.5)
    box(ax, 4.95, 1.25, 3.0, 2.05, "", "", fc="#E9F8F4", ec=TEAL)
    ax.text(6.45, 2.82, "agent2 — pivot2 (Core)", ha="center", fontsize=9.4, fontweight="bold", color=INK)
    ax.text(6.45, 2.30, "eth core 172.28.40.11\neth edge 172.28.10.12\nPOST /agent/poll (HTTPS+pin)\nroute: 172.28.40.0/24", ha="center", fontsize=7.6, color=GRAY, va="center", family="DejaVu Sans Mono", linespacing=1.5)

    # targets
    box(ax, 8.72, 5.05, 4.05, 0.95, "wiki — 172.28.20.30", "HTTP :80 / HTTPS :443 (nginx)", fc="#FFF0D9", ec=AMBER, fs=8.8, bfs=7.8)
    box(ax, 8.72, 3.42, 4.05, 0.95, "portal — 172.28.40.60", "HTTP :80 / HTTPS :443 + big.bin 2 MiB", fc="#FFF0D9", ec=AMBER, fs=8.8, bfs=7.6)
    box(ax, 8.72, 1.79, 4.05, 0.95, "vault — 172.28.40.61", "HTTPS :443 (chứng chỉ DMZ/Core CA)", fc="#FFF0D9", ec=AMBER, fs=8.8, bfs=7.6)

    # arrows
    arrow(ax, (2.33, 2.50), (2.33, 3.05), "absolute-URI / CONNECT", color=RED, label_off=(1.05, 0), fs=7.8)
    arrow(ax, (4.24, 5.05), (4.95, 5.05), "", color=BLUE, rad=0.0)
    arrow(ax, (4.95, 4.35), (4.24, 4.35), "", color=TEAL, rad=0.0)
    arrow(ax, (4.24, 2.45), (4.95, 2.45), "", color=BLUE, rad=0.0)
    arrow(ax, (4.95, 1.75), (4.24, 1.75), "", color=TEAL, rad=0.0)

    arrow(ax, (7.95, 5.05), (8.72, 4.62), "TCP socket\n(open → data)", color=AMBER, rad=-0.12, label_off=(0.05, 0.50), fs=7.2)
    arrow(ax, (7.95, 2.45), (8.72, 2.28), "TCP socket (portal/vault)", color=AMBER, rad=0.10, label_off=(0.0, -0.34), fs=7.2)
    ax.text(6.6, 0.80, "Agent không lắng nghe cổng nào; mọi đường hầm đi ngược theo response poll (không cần port-forward / IP công khai).",
            ha="center", fontsize=8.2, color=INK, style="italic")
    save(fig, "fig2_architecture.png")


# ---------------------------------------------------------------- 4. Tuần tự
def fig_sequence():
    fig, ax = canvas(12.4, 8.8, xlim=(0, 12.4), ylim=(0, 8.8))
    ax.text(6.2, 8.46, "Sơ đồ tuần tự: một request HTTP absolute-URI (1 pivot) và một tunnel CONNECT (2 pivot)",
            ha="center", fontsize=12.0, fontweight="bold", color=NAVY)
    xs = {"att": 1.0, "proxy": 3.45, "c2": 5.85, "agent": 8.3, "target": 11.05}
    names = [("att", "att / curl"), ("proxy", "Proxy :8081"), ("c2", "C2 state"), ("agent", "agent1/agent2"), ("target", "wiki / portal")]
    for key, label in names:
        x = xs[key]
        box(ax, x - 0.98, 7.58, 1.96, 0.5, label, "", fc="#EAF2FF" if key in ("att", "proxy", "c2") else "#E9F8F4",
            ec=BLUE if key in ("att", "proxy", "c2") else TEAL, fs=8.6)
        ax.plot([x, x], [0.55, 7.58], color="#9FB3C8", lw=1.0, ls=(0, (3, 3)), zorder=1)

    y = 7.18

    def msg(a, b, label, color=BLUE, dy=0.30, rad=0.0, fs=7.0):
        nonlocal y
        arrow(ax, (xs[a], y), (xs[b], y), label, color=color, rad=rad, fs=fs, label_off=(0, 0.20))
        y -= dy

    ax.text(0.25, y + 0.02, "A. GET http://wiki.dmz.lab/ — proxy chọn pivot1 theo route 172.28.20.0/24, rồi tunnel absolute-URI",
            fontsize=8.3, color=NAVY, fontweight="bold", va="center")
    y -= 0.30
    msg("att", "proxy", "GET http://172.28.20.30/   (absolute-URI)", AMBER)
    msg("proxy", "c2", "select_agent(172.28.20.30) = pivot1 → Tunnel(cid), up.put(request)", BLUE, 0.32, fs=6.9)
    msg("c2", "agent", "response poll kế tiếp: {cmd:open,cid,host,port} + {cid,d:b64}", BLUE, 0.32, fs=6.9)
    msg("agent", "target", "socket.create_connection(172.28.20.30:80) + send request", TEAL, 0.30)
    msg("target", "agent", "200 OK + body (368 B)", TEAL, 0.30)
    msg("agent", "c2", "poll kế tiếp: rx=[{cid,d:b64}, {cid,e:1}]", BLUE, 0.32, fs=6.9)
    msg("c2", "proxy", "tun.down → ghi nguyên byte ra att", BLUE, 0.30)
    msg("proxy", "att", "HTTP/1.1 200 OK + body", AMBER, 0.46)

    ax.text(0.25, y + 0.02, "B. CONNECT 172.28.40.60:443 — proxy chọn pivot2 (route 172.28.40.0/24); TLS xuyên suốt client↔portal",
            fontsize=8.3, color=NAVY, fontweight="bold", va="center")
    y -= 0.30
    msg("att", "proxy", "CONNECT 172.28.40.60:443", AMBER)
    msg("proxy", "c2", "Tunnel(cid) → chờ event opened (frame open đi trong response poll)", BLUE, 0.32, fs=6.9)
    msg("proxy", "att", "200 Connection Established", AMBER, 0.30)
    msg("att", "target", "TLS ClientHello → portal → ServerHello/Cert ...  (proxy/agent chỉ thấy byte)", NAVY, 0.32, fs=6.9)
    msg("att", "agent", "data(cid) → proxy → response poll (base64) → agent ghi vào socket target", NAVY, 0.32, fs=6.9)
    msg("agent", "att", "target → read 32 KiB → rx frame → tun.down → proxy ghi ra att", NAVY, 0.32, fs=6.9)
    msg("target", "att", "EOF → agent gửi e:1 → proxy half-close → close {cmd:close} khi cả 2 chiều xong", GRAY, 0.30, fs=6.9)
    ax.text(6.2, 0.30, "Ở CONNECT, agent chỉ mở socket và chuyển byte thô; bản thân frame nằm trong HTTPS tới C2 (mã hoá giữa hai đầu khi bật TLS).",
            ha="center", fontsize=8.2, color=GRAY, style="italic")
    save(fig, "fig2_sequence.png")


# ---------------------------------------------------------------- 5. Đóng khung / multiplexing
def fig_frames():
    fig, ax = canvas(12, 6.4, ylim=(0, 6.4))
    ax.text(6, 6.06, "Đóng khung JSON + base64: nhiều tunnel TCP chen trong cùng một response poll",
            ha="center", fontsize=12.4, fontweight="bold", color=NAVY)
    # request poll (agent -> server)
    ax.text(0.45, 5.45, "POST /agent/poll  (agent → C2):  header X-Agent-Token  +  body JSON", fontsize=8.8,
            color=NAVY, fontweight="bold", ha="left")
    rx = [
        ('{"cid":"a1...","d":"<base64>","e":1}', "#E3F1FF", BLUE, "rx: dữ liệu target→att"),
    ]
    box(ax, 0.45, 4.3, 5.5, 0.95, '{"sid":"agent-dmz-01", "rx":[...], "results":[...]}', "", fc="#E3F1FF", ec=BLUE, fs=8.6)
    box(ax, 6.15, 4.3, 5.4, 0.95, '{"tx":[...], "tasks":[...], "more":false}', "", fc="#E9F8F4", ec=TEAL, fs=8.8)
    ax.text(3.2, 4.05, "agent → server (mỗi ≤ 512 KiB rx)", ha="center", fontsize=7.6, color=GRAY)
    ax.text(8.85, 4.05, "response poll: server → agent (tx ≤ 48 frame, ≤ 1 MiB)", ha="center", fontsize=7.6, color=GRAY)

    labels = [
        ("open cid=a1", "#E9F8F4", TEAL),
        ("data cid=a1", "#E3F1FF", BLUE),
        ("data cid=b2", "#FFF0D9", AMBER),
        ("data cid=a1", "#E3F1FF", BLUE),
        ("close cid=b2", "#EEF1F5", GRAY),
    ]
    x0, w, gap = 0.55, 2.18, 0.14
    for i, (lab, fc, ec) in enumerate(labels):
        x = x0 + i * (w + gap)
        box(ax, x, 2.55, w, 0.95, lab, "", fc=fc, ec=ec, fs=9.2)
        if i < len(labels) - 1:
            arrow(ax, (x + w + 0.01, 3.02), (x + w + gap - 0.01, 3.02), "", color="#9FB3C8", lw=1.2)

    ax.text(6, 2.16, "Một response poll là danh sách frame. Frame = đơn vị tự mô tả: cid (khoá tunnel), d (dữ liệu base64), e (EOF một chiều), cmd (open/close).",
            ha="center", fontsize=8.2, color=INK)
    box(ax, 0.45, 0.85, 5.6, 1.05, "Tunnel a1 (172.28.20.30:80)", "open → data → data → … → close\nluồng của wiki nằm xen kẽ với b2", fc="#E9F8F4", ec=TEAL, fs=9.2, bfs=8.0)
    box(ax, 6.3, 0.85, 5.25, 1.05, "Tunnel b2 (172.28.40.60:443)", "open → data → close\nheader, hello TLS, byte đã mã hoá — agent không giải mã", fc="#FFF7E8", ec=AMBER, fs=9.2, bfs=8.0)
    ax.text(6, 0.40, "Giới hạn: head-of-line blocking khi nhiều tunnel chia sẻ hàng đợi; JSON + base64 phình payload ~33%; bù lại dễ quan sát và debug.",
            ha="center", fontsize=8.2, color=GRAY, style="italic")
    save(fig, "fig2_frames.png")


# ---------------------------------------------------------------- 6. Lab Docker 3 phân đoạn
def fig_docker():
    fig, ax = canvas(12.6, 6.8, xlim=(0, 12.6), ylim=(0, 6.8))
    ax.text(6.3, 6.48, "Lab Docker: 3 mạng nội bộ tách biệt — att chỉ nằm trên mạng edge",
            ha="center", fontsize=12.4, fontweight="bold", color=NAVY)
    # edge zone (left)
    ax.add_patch(Rectangle((0.25, 0.75), 3.55, 5.1, fc="#F7FAFD", ec="#B7C7DA", lw=1.2, ls="--", zorder=0))
    ax.text(2.02, 5.62, "edge 172.28.10.0/24", ha="center", fontsize=8.8, color=NAVY, fontweight="bold")
    box(ax, 0.45, 3.9, 3.15, 1.4, "np-c2  (172.28.10.10)", "server.py: C2 :8080/:8443 (pivot1)\nC2 :8082/:8442 (pivot2)\nproxy :8081", fc="#EAF2FF", ec=BLUE, fs=8.8, bfs=7.4)
    box(ax, 0.45, 2.65, 3.15, 0.85, "np-dns  (172.28.10.53)", "dnsserver.py — A record nội bộ", fc="#EAF2FF", ec=BLUE, fs=8.6, bfs=7.4)
    box(ax, 0.45, 1.0, 3.15, 1.25, "np-att  (172.28.10.20)", "máy tấn công\nkhông có interface ở DMZ/Core", fc="#FDECEC", ec=RED, fs=9.0, bfs=7.6)
    arrow(ax, (3.6, 1.65), (3.6, 4.35), "", color=RED, rad=0.0)
    ax.text(3.52, 1.3, "proxy", rotation=90, fontsize=6.8, color=RED, va="center", ha="right")

    # dmz zone (top right)
    ax.add_patch(Rectangle((4.1, 3.7), 8.25, 2.15, fc="#F4FBF9", ec="#9ED8CB", lw=1.2, ls="--", zorder=0))
    ax.text(4.35, 5.62, "dmz 172.28.20.0/24", ha="left", fontsize=8.8, color=TEAL, fontweight="bold")
    box(ax, 4.35, 3.95, 3.35, 1.4, "np-agent1  (dual-homed)", "eth dmz 172.28.20.11\neth edge 172.28.10.11\nPIVOT_SID agent-dmz-01", fc="#E9F8F4", ec=TEAL, fs=8.8, bfs=7.3)
    box(ax, 8.75, 3.95, 3.35, 1.4, "np-wiki  (172.28.20.30)", "nginx :80 / :443\n(cert dmz.pem)", fc="#FFF0D9", ec=AMBER, fs=8.8, bfs=7.4)
    arrow(ax, (7.7, 4.65), (8.75, 4.65), "socket :80/:443", color=AMBER, label_off=(0, 0.26), fs=7.4)
    arrow(ax, (4.35, 5.1), (3.6, 5.1), "poll :8443", color=BLUE, label_off=(0, 0.26), fs=7.4)

    # core zone (bottom right)
    ax.add_patch(Rectangle((4.1, 0.75), 8.25, 2.55, fc="#FFFBF3", ec="#E6C893", lw=1.2, ls="--", zorder=0))
    ax.text(4.35, 3.02, "core 172.28.40.0/24", ha="left", fontsize=8.8, color="#8A5A12", fontweight="bold")
    box(ax, 4.35, 1.05, 3.35, 1.7, "np-agent2  (dual-homed)", "eth core 172.28.40.11\neth edge 172.28.10.12\nPIVOT_SID agent-core-02", fc="#E9F8F4", ec=TEAL, fs=8.8, bfs=7.3)
    box(ax, 8.75, 2.0, 3.35, 0.85, "np-portal  (172.28.40.60)", "nginx :80/:443 + big.bin 2 MiB", fc="#FFF0D9", ec=AMBER, fs=8.8, bfs=7.4)
    box(ax, 8.75, 1.0, 3.35, 0.85, "np-vault  (172.28.40.61)", "nginx :443 (cert vault.pem)", fc="#FFF0D9", ec=AMBER, fs=8.8, bfs=7.4)
    arrow(ax, (7.7, 2.3), (8.75, 2.4), "", color=AMBER, label_off=(0, 0.26), fs=7.4)
    arrow(ax, (7.7, 1.55), (8.75, 1.45), "", color=AMBER)
    arrow(ax, (4.35, 1.55), (3.6, 1.9), "poll :8442", color=BLUE, label_off=(0, 0.28), fs=7.4)
    ax.text(6.35, 0.35, "Docker: mỗi mạng internal: true; att không có route tới DMZ/Core (connect thử → ENETUNREACH). Chỉ agent chuyển tiếp được qua tunnel.",
            ha="center", fontsize=8.0, color=GRAY, style="italic")
    save(fig, "fig4_docker.png")


# ---------------------------------------------------------------- 7. Độ trễ: tối ưu long-poll
def fig_latency():
    d = load("latency_optimization.json")["steps"]
    labels = ["HOLD=1,0 s\n(long-poll giữ 1 s)", "ACTIVE_HOLD=0,05 s\n+ TCP_NODELAY + trả ngay khi có rx", "ACTIVE_HOLD=0,02 s\n(cấu hình cuối)"]
    med = [s["median_ms"] for s in d]
    lo = [s["min_ms"] for s in d]
    hi = [s["p95_ms"] for s in d]
    fig, ax = plt.subplots(figsize=(10.6, 5.2), dpi=180)
    bars = ax.bar(range(3), med, color=[GRAY, BLUE, TEAL], width=0.5, alpha=0.92, zorder=3)
    ax.errorbar(range(3), med, yerr=[[m - l for m, l in zip(med, lo)], [h - m for m, h in zip(med, hi)]],
                fmt="none", ecolor=INK, elinewidth=1.4, capsize=6, zorder=4)
    for i, m in enumerate(med):
        ax.text(i, m * 1.35, f"{m:,.1f} ms", ha="center", va="bottom", fontsize=10.5, fontweight="bold", color=INK)
    ax.set_yscale("log")
    ax.set_ylim(10, 5000)
    ax.set_xticks(range(3)); ax.set_xticklabels(labels, fontsize=8.8)
    ax.set_ylabel("Thời gian phản hồi trung vị — GET / qua proxy (ms, log)", fontsize=10)
    ax.set_title("Độ trễ request nhỏ qua proxy: ảnh hưởng của nhịp long-poll (n=20 mỗi cấu hình, min–p95)",
                 fontsize=11.4, fontweight="bold", color=NAVY, pad=12)
    ax.grid(axis="y", ls=":", color="#CBD5E1", zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.text(0.5, 0.01, "Lab 172.28.x: att → proxy :8081 → pivot1 → wiki, RTT ~0,1 ms. Đo ngày 18/12/2026.",
             ha="center", fontsize=8.2, color=GRAY)
    save(fig, "fig4_latency.png")


# ---------------------------------------------------------------- 8. Throughput + độ trễ so sánh
def fig_bench():
    b = load("bench_main.json")
    base_core = load("baseline_core.json")
    base_dmz = load("baseline_dmz.json")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), dpi=180)
    ax = axes[0]
    names = ["Trực tiếp\n(trong DMZ/Core)", "Qua proxy\n1 tunnel", "Qua proxy\n4 tunnel song song"]
    kbps = [base_core["throughput"]["median_kbps"], b["throughput"]["median_kbps"], b["concurrent4"]["aggregate_kbps"]]
    vals = [kbps[0] / 1000, kbps[1] / 1000, kbps[2] / 1000]  # MB/s
    bars = ax.bar(range(3), vals, color=[AMBER, TEAL, BLUE], width=0.55, zorder=3)
    ax.set_yscale("log"); ax.set_ylim(0.1, 5000)
    for i, (bar, v) in enumerate(zip(bars, vals)):
        ax.text(i, v * 1.25, f"{v:.2f} MB/s" if v >= 1 else f"{v * 1000:.0f} KB/s", ha="center", va="bottom",
                fontsize=9.4, fontweight="bold", color=INK)
    ax.set_xticks(range(3)); ax.set_xticklabels(names, fontsize=8.5)
    ax.set_ylabel("Đỉnh thông lượng tải 2 MiB qua HTTPS CONNECT (MB/s, log)", fontsize=8.8)
    ax.set_title("Thông lượng (tệp 2 MiB, 3 lần lấy trung vị)", fontsize=10.8, fontweight="bold", color=NAVY)
    ax.grid(axis="y", ls=":", color="#CBD5E1", zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)

    ax = axes[1]
    vals2 = [b["small_http"]["median_ms"], b["small_http"]["p95_ms"], base_dmz["small_http"]["median_ms"]]
    bars = ax.bar(range(3), [v if v < 5 else 0 for v in [vals2[0], vals2[1], 0]][:0] or [1, 1, 1], color="white")
    # Vẽ thủ công: trực tiếp ~0.29 ms rất nhỏ so với 26 ms -> dùng hai trục? đơn giản: nhãn số, bar log
    configs = ["Qua proxy — trung vị", "Qua proxy — p95", "Trực tiếp DMZ — trung vị"]
    raw = [b["small_http"]["median_ms"], b["small_http"]["p95_ms"], base_dmz["small_http"]["median_ms"]]
    ax.bar(range(3), raw, color=[TEAL, BLUE, AMBER], width=0.55, zorder=3)
    ax.set_yscale("log"); ax.set_ylim(0.05, 500)
    for i, v in enumerate(raw):
        ax.text(i, v * 1.25, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=INK)
    ax.set_xticks(range(3)); ax.set_xticklabels(configs, fontsize=8.5)
    ax.set_ylabel("Thời gian GET / (ms, log)", fontsize=8.8)
    ax.set_title("Độ trễ request nhỏ (n=20, cấu hình ACTIVE_HOLD=0,02)", fontsize=10.8, fontweight="bold", color=NAVY)
    ax.grid(axis="y", ls=":", color="#CBD5E1", zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.suptitle("Kết quả đo lab NetPivot ngày 18/12/2026 (ba phân đoạn Docker nội bộ)", fontsize=11.6,
                 fontweight="bold", color=NAVY, y=1.00)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    save(fig, "fig4_bench.png")


# ---------------------------------------------------------------- 9. RTT netem
def fig_netem():
    d = load("netem.json")["levels"]
    fig, ax = plt.subplots(figsize=(10.8, 5.0), dpi=180)
    rtts = [l["tcp_connect_rtt_ms"] for l in d]
    kbps = [l["kbps"] for l in d]
    totals = [l["median_total_s"] for l in d]
    ax.plot(rtts, kbps, "-o", color=TEAL, lw=2.2, ms=7, zorder=3, label="Thông lượng (KB/s)")
    for x, y, t in zip(rtts, kbps, totals):
        ax.annotate(f"{y:,.0f} KB/s\n({t:.2f} s)", (x, y), textcoords="offset points", xytext=(8, 8),
                    fontsize=8.8, color=INK)
    ax.set_xlabel("RTT của kênh att↔C2 (ms, đo bằng TCP SYN → SYN-ACK)", fontsize=9.6)
    ax.set_ylabel("Thông lượng tải 2 MiB (KB/s)", fontsize=9.6)
    ax.set_title("Ảnh hưởng của RTT tới đường hầm HTTP long-poll (tc netem trên eth0 của att)",
                 fontsize=11.4, fontweight="bold", color=NAVY, pad=12)
    ax.set_xlim(-3, max(rtts) + 32)
    ax.set_ylim(0, max(kbps) * 1.25)
    ax.grid(ls=":", color="#CBD5E1", zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.text(0.5, 0.01, "Lab phụ netpivot-bench: netem đặt trên att (cả request poll lẫn ACK); c2↔agent không bị netem. Mỗi mức 3 lần, lấy trung vị.",
             ha="center", fontsize=8.0, color=GRAY)
    save(fig, "fig4_netem.png")


if __name__ == "__main__":
    print("Vẽ hình vào", OUT)
    fig_nat(); fig_http_proxy(); fig_architecture(); fig_sequence(); fig_frames(); fig_docker()
    fig_latency(); fig_bench(); fig_netem()
    print("Xong.")

#!/usr/bin/env python3
"""Vẽ các hình minh hoạ cho báo cáo Network Pivoting (PNG, hỗ trợ tiếng Việt)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

OUT = Path(__file__).resolve().parent.parent / "report_assets"
OUT.mkdir(exist_ok=True)
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

NAVY = "#123B63"; BLUE = "#2D6CDF"; TEAL = "#0E9F8A"; AMBER = "#D98B1F"
RED = "#C94A4A"; LIGHT = "#F2F6FB"; GRAY = "#5B6573"; INK = "#1F2937"


def canvas(w=12, h=6.2, xlim=(0, 12), ylim=(0, 6.2)):
    fig, ax = plt.subplots(figsize=(w, h), dpi=180)
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, title, body="", fc=LIGHT, ec=NAVY, tc=INK, fs=11, bfs=9):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.14",
                       linewidth=1.6, edgecolor=ec, facecolor=fc, zorder=2)
    ax.add_patch(p)
    if body:
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=tc, zorder=3)
        ax.text(x + w / 2, y + h * 0.30, body, ha="center", va="center",
                fontsize=bfs, color=GRAY, zorder=3, linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=fs, fontweight="bold", color=tc, zorder=3, linespacing=1.3)
    return p


def arrow(ax, p1, p2, text="", color=BLUE, lw=1.8, style="-|>", rad=0.0,
          fs=8.5, label_off=(0, 0.16), ls="-"):
    a = FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=14, linewidth=lw,
                        color=color, connectionstyle=f"arc3,rad={rad}", zorder=4,
                        linestyle=ls, shrinkA=3, shrinkB=3)
    ax.add_patch(a)
    if text:
        mx = (p1[0] + p2[0]) / 2 + label_off[0]
        my = (p1[1] + p2[1]) / 2 + label_off[1]
        ax.text(mx, my, text, ha="center", va="center", fontsize=fs, color=color,
                bbox=dict(boxstyle="round,pad=0.24", fc="white", ec="none", alpha=0.92), zorder=5)


def fig_nat():
    fig, ax = canvas(12, 6.0)
    ax.text(6, 5.62, "NAT/PAT: kết nối đi ra tạo mục ánh xạ, kết nối đi vào không hẹn bị chặn",
            ha="center", fontsize=13, fontweight="bold", color=NAVY)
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
            ha="center", fontsize=9.5, color=INK, style="italic")
    fig.savefig(OUT / "fig1_nat.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_http_proxy():
    fig, ax = canvas(12, 6.6, ylim=(0, 6.6))
    ax.text(6, 6.2, "Hai chế độ của HTTP proxy: absolute-URI (HTTP) và CONNECT (tunnel TCP)",
            ha="center", fontsize=13, fontweight="bold", color=NAVY)
    box(ax, 0.35, 3.9, 2.7, 1.55, "curl / trình duyệt", "client", fc="#EAF2FF", ec=BLUE, fs=10.5, bfs=9)
    box(ax, 4.6, 3.9, 2.8, 1.55, "HTTP proxy", ":18081", fc="#FFF6E6", ec=AMBER, fs=10.5, bfs=9)
    box(ax, 8.9, 3.9, 2.7, 1.55, "Server đích", "example.com:80", fc="#E9F8F4", ec=TEAL, fs=10.5, bfs=9)
    arrow(ax, (3.05, 4.78), (4.6, 4.78), "GET http://example.com/ HTTP/1.1", color=BLUE, label_off=(0, 0.24), fs=8)
    arrow(ax, (7.4, 4.5), (8.9, 4.5), "GET / HTTP/1.1", color=BLUE, label_off=(0, -0.22), fs=8)
    arrow(ax, (8.9, 4.12), (7.4, 4.12), "200 OK + body", color=TEAL, label_off=(0, -0.22), fs=8)
    ax.text(6, 3.48, "Proxy đọc được URL, method, header — HTTP không mã hoá đầu-cuối",
            ha="center", fontsize=9, color=GRAY, style="italic")

    box(ax, 0.35, 0.85, 2.7, 1.7, "curl / trình duyệt", "TLS client", fc="#EAF2FF", ec=BLUE, fs=10.5, bfs=9)
    box(ax, 4.6, 0.85, 2.8, 1.7, "HTTP proxy", "chỉ chuyển byte", fc="#FFF6E6", ec=AMBER, fs=10.5, bfs=9)
    box(ax, 8.9, 0.85, 2.7, 1.7, "Server đích", "TLS server :443", fc="#E9F8F4", ec=TEAL, fs=10.5, bfs=9)
    arrow(ax, (3.05, 2.0), (4.6, 2.0), "CONNECT example.com:443", color=BLUE, label_off=(0, 0.24), fs=8)
    arrow(ax, (4.6, 1.55), (3.05, 1.55), "200 Connection Established", color=TEAL, label_off=(0, -0.24), fs=8)
    arrow(ax, (3.05, 1.2), (8.9, 1.2), "TLS handshake + dữ liệu mã hoá đầu-cuối (proxy chỉ thấy byte)",
          color=NAVY, rad=-0.16, label_off=(0, -0.42), fs=8.2)
    ax.text(6, 0.28, "CONNECT biến HTTP proxy thành ống dẫn TCP trong suốt; TLS vẫn do hai đầu tự xác thực.",
            ha="center", fontsize=9.5, color=INK, style="italic")
    fig.savefig(OUT / "fig1_http_proxy.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_architecture():
    fig, ax = canvas(12, 6.8, ylim=(0, 6.8))
    ax.text(6, 6.42, "Kiến trúc pivot-stealth: điều khiển qua C2 HTTP, dữ liệu qua proxy và tunnel CONNECT",
            ha="center", fontsize=12.3, fontweight="bold", color=NAVY)
    # zones
    ax.add_patch(Rectangle((0.25, 0.55), 4.1, 5.25, fc="#F7FAFD", ec="#B7C7DA", lw=1.2, ls="--", zorder=0))
    ax.text(2.3, 5.53, "Vùng điều khiển / Internet", ha="center", fontsize=9.5, color=NAVY, fontweight="bold")
    ax.add_patch(Rectangle((7.65, 0.55), 4.1, 5.25, fc="#FFFBF3", ec="#E6C893", lw=1.2, ls="--", zorder=0))
    ax.text(9.7, 5.53, "Vùng Pivot Host (sau NAT)", ha="center", fontsize=9.5, color="#8A5A12", fontweight="bold")

    box(ax, 0.55, 4.1, 3.5, 1.1, "Người vận hành / curl", "-x http://C2_HOST:18081", fc="#EAF2FF", ec=BLUE, fs=10, bfs=8.5)
    box(ax, 0.55, 2.25, 1.62, 1.35, "C2 HTTP", ":18443", fc="#E3F1FF", ec=BLUE, fs=9.5, bfs=8.5)
    box(ax, 2.38, 2.25, 1.67, 1.35, "Proxy HTTP", ":18081", fc="#FFF0D9", ec=AMBER, fs=9.5, bfs=8.5)
    box(ax, 0.55, 0.95, 3.5, 0.95, "Bảng phiên (sessions)", "token → sid, task, result, tunnels, buffer", fc=LIGHT, ec=GRAY, fs=9.5, bfs=7.6)

    box(ax, 7.95, 2.05, 1.95, 3.1, "Agent", "vòng lặp 1 s\nPOST JSON\nselect() sockets\nsubprocess", fc="#E9F8F4", ec=TEAL, fs=11, bfs=8.4)
    box(ax, 10.35, 3.55, 1.2, 1.2, "Đích A", "HTTP :80", fc="#FFF0D9", ec=AMBER, fs=9.5, bfs=8)
    box(ax, 10.35, 2.15, 1.2, 1.2, "Đích B", "HTTPS :443", fc="#FFF0D9", ec=AMBER, fs=9.5, bfs=8)

    arrow(ax, (2.3, 4.1), (2.3, 3.6), "HTTP request", color=BLUE, label_off=(0.72, 0), fs=8)
    arrow(ax, (3.0, 4.1), (3.7, 3.6), "proxy", color=AMBER, label_off=(0.5, 0.05), fs=8)
    # agent poll: outbound arrow left from agent to server
    arrow(ax, (8.0, 4.55), (4.1, 4.55), "POST / (agent → server): token, sid, down, result", color=TEAL, label_off=(0, 0.23), fs=8.0)
    arrow(ax, (4.1, 3.95), (8.0, 3.95), "response: task, frames", color=BLUE, label_off=(0, -0.22), fs=8.0)
    arrow(ax, (9.9, 4.25), (10.35, 4.25), "", color=AMBER)
    arrow(ax, (9.9, 2.65), (10.35, 2.65), "", color=AMBER)
    ax.text(10.1, 4.55, "TCP", ha="center", fontsize=7.3, color=AMBER)
    ax.text(10.1, 2.32, "TLS", ha="center", fontsize=7.3, color=AMBER)
    ax.text(6.0, 0.46, "Agent chỉ mở kết nối ra ngoài; không cần port-forward hay IP công khai ở phía Pivot Host.",
            ha="center", fontsize=8.8, color=INK, style="italic")
    ax.text(6.0, 0.18, "Mọi task và frame đều được ghép vào response của lần POST kế tiếp (piggyback).",
            ha="center", fontsize=8.6, color=GRAY)
    fig.savefig(OUT / "fig2_architecture.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_sequence():
    fig, ax = canvas(12, 7.2, ylim=(0, 7.2))
    ax.text(6, 6.85, "Sơ đồ tuần tự: một lần GET http:// và một tunnel CONNECT",
            ha="center", fontsize=13, fontweight="bold", color=NAVY)
    xs = {"curl": 1.1, "proxy": 4.35, "agent": 7.55, "target": 10.65}
    names = [("curl", "curl"), ("proxy", "Proxy :18081"), ("agent", "Agent (sau NAT)"), ("target", "Đích / Internet")]
    for key, label in names:
        x = xs[key]
        box(ax, x - 0.95, 5.95, 1.9, 0.55, label, fc="#EAF2FF" if key in ("curl", "proxy") else "#E9F8F4",
            ec=BLUE if key in ("curl", "proxy") else TEAL, fs=9.3)
        ax.plot([x, x], [0.75, 5.95], color="#9FB3C8", lw=1.0, ls=(0, (3, 3)), zorder=1)

    y = 5.45
    def msg(a, b, label, color=BLUE, dy=0.28, rad=0.0, ls="-"):
        nonlocal y
        arrow(ax, (xs[a], y), (xs[b], y), label, color=color, rad=rad, ls=ls,
              label_off=(0, 0.22 if dy > 0 else -0.22), fs=7.9)
        y -= dy
    msg("curl", "proxy", "GET http://example.com/ (absolute-URI)", AMBER, 0.34)
    msg("proxy", "agent", "task = {url} (chỉ giao ở lần poll kế tiếp)", BLUE, 0.36)
    msg("agent", "target", "GET / HTTP/1.1", TEAL, 0.34)
    msg("target", "agent", "200 OK + body (≤ 2 MB)", TEAL, 0.34)
    msg("agent", "proxy", "result = {status, content_type, body_b64}", BLUE, 0.38)
    msg("proxy", "curl", "200 OK + body", AMBER, 0.45)

    y -= 0.18
    msg("curl", "proxy", "CONNECT example.com:443", AMBER, 0.34)
    msg("proxy", "curl", "200 Connection Established", AMBER, 0.34)
    msg("proxy", "agent", "frames: {cid=1, op=open, host, port}", BLUE, 0.34)
    msg("agent", "target", "TCP connect + TLS bytes (agent chỉ chuyển tiếp)", TEAL, 0.34)
    msg("curl", "agent", "data(cid=1) → proxy → agent (byte thô)", NAVY, 0.34)
    msg("agent", "curl", "data(cid=1) ngược lại → proxy → curl", NAVY, 0.34)
    msg("proxy", "agent", "close(cid=1) khi một phía đóng", GRAY, 0.34)
    ax.text(6, 0.36, "Lưu ý: ở CONNECT, agent không đọc nội dung TLS; nó chỉ mở socket tới đích và chuyển từng khối byte.",
            ha="center", fontsize=8.8, color=GRAY, style="italic")
    fig.savefig(OUT / "fig2_sequence.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_frames():
    fig, ax = canvas(12, 5.8, ylim=(0, 5.8))
    ax.text(6, 5.48, "Đóng khung và multiplexing: nhiều luồng TCP cùng đi trong một kênh C2",
            ha="center", fontsize=12.8, fontweight="bold", color=NAVY)
    # frame boxes
    labels = [
        ("open\ncid=1", "#E9F8F4", TEAL),
        ("data\ncid=1", "#E3F1FF", BLUE),
        ("data\ncid=2", "#FFF0D9", AMBER),
        ("data\ncid=1", "#E3F1FF", BLUE),
        ("data\ncid=2", "#FFF0D9", AMBER),
        ("close\ncid=1", "#EEF1F5", GRAY),
    ]
    x0, w, gap = 0.55, 1.68, 0.14
    for i, (lab, fc, ec) in enumerate(labels):
        x = x0 + i * (w + gap)
        box(ax, x, 3.15, w, 1.05, lab, fc=fc, ec=ec, fs=9.5)
        if i < len(labels) - 1:
            arrow(ax, (x + w + 0.01, 3.68), (x + w + gap - 0.01, 3.68), "", color="#9FB3C8", lw=1.2)
    ax.text(6, 2.75, "Mỗi frame là một đơn vị tự đóng khung: {cid, op, data}; base64 giữ payload nhị phân an toàn trong JSON.",
            ha="center", fontsize=9.0, color=INK)

    box(ax, 0.55, 1.15, 5.4, 1.2, "Luồng 1 (cid=1)", "open → data → data → close\nđược ghép lại đúng thứ tự tại hai đầu", fc="#E9F8F4", ec=TEAL, fs=10, bfs=8.6)
    box(ax, 6.25, 1.15, 5.2, 1.2, "Luồng 2 (cid=2)", "data → data → close\ncó thể xen kẽ với luồng 1 trong cùng chu kỳ poll", fc="#FFF7E8", ec=AMBER, fs=10, bfs=8.6)
    arrow(ax, (3.25, 1.15), (1.45, 0.62), "cid là khoá định tuyến", color=TEAL, label_off=(0.0, -0.1), fs=8.0)
    arrow(ax, (8.75, 1.15), (10.55, 0.62), "không cần mở nhiều kết nối C2", color=AMBER, label_off=(0.0, -0.1), fs=8.0)
    ax.text(6, 0.18, "Đánh đổi: JSON + base64 phình dữ liệu ~33% và tạo ít chi phí CPU; bù lại dễ quan sát, debug bằng mắt thường.",
            ha="center", fontsize=8.6, color=GRAY, style="italic")
    fig.savefig(OUT / "fig2_frames.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_docker():
    fig, ax = canvas(12, 5.8, ylim=(0, 5.8))
    ax.text(6, 5.48, "Mô phỏng hai mạng tách biệt bằng Docker (lab)",
            ha="center", fontsize=12.8, fontweight="bold", color=NAVY)
    ax.add_patch(Rectangle((0.35, 1.1), 3.25, 3.75, fc="#F7FAFD", ec="#B7C7DA", ls="--", lw=1.2))
    ax.text(1.98, 4.55, "srvnet (internal)", ha="center", fontsize=9.5, color=NAVY, fontweight="bold")
    ax.add_patch(Rectangle((8.4, 1.1), 3.25, 3.75, fc="#FFFBF3", ec="#E6C893", ls="--", lw=1.2))
    ax.text(10.02, 4.55, "clientnet", ha="center", fontsize=9.5, color="#8A5A12", fontweight="bold")
    box(ax, 0.85, 1.6, 2.25, 1.25, "relay", "chuyển cổng\n28081/28443", fc="#EAF2FF", ec=BLUE, fs=10, bfs=8.3)
    box(ax, 0.85, 3.15, 2.25, 1.05, "server.py", "C2 + proxy", fc="#E9F8F4", ec=TEAL, fs=10, bfs=8.3)
    box(ax, 4.7, 2.25, 2.6, 1.35, "Máy điều khiển", "curl -x 127.0.0.1:28081\nquan sát traffic", fc="#F4F7FB", ec=GRAY, fs=10, bfs=8.4)
    box(ax, 8.9, 1.6, 2.25, 1.25, "pivot-client", "agent.py + đích\nHTTP/HTTPS giả lập", fc="#FFF0D9", ec=AMBER, fs=10, bfs=8.3)
    box(ax, 8.9, 3.15, 2.25, 1.05, "Internet giả lập", "HTTP/HTTPS server", fc="#E9F8F4", ec=TEAL, fs=10, bfs=8.3)
    arrow(ax, (3.1, 2.25), (4.7, 2.75), "proxy request", color=GREEN if False else TEAL, label_off=(0, 0.22), fs=8)
    arrow(ax, (4.7, 2.45), (3.1, 1.95), "response", color=BLUE, label_off=(0, -0.2), fs=8)
    arrow(ax, (7.3, 3.1), (0.85, 3.65), "agent → C2 (outbound)", color=AMBER, rad=0.18, label_off=(0, 0.25), fs=8)
    arrow(ax, (10.02, 2.85), (10.02, 3.15), "tunnel", color=TEAL, label_off=(0.5, 0), fs=8)
    ax.text(6, 0.55, "Mục tiêu: chứng minh traffic điều khiển đi ra từ clientnet, còn proxy vẫn phục vụ được máy điều khiển qua srvnet.",
            ha="center", fontsize=8.9, color=GRAY, style="italic")
    fig.savefig(OUT / "fig4_docker.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def fig_latency():
    fig, ax = plt.subplots(figsize=(10.5, 5.2), dpi=180)
    items = ["GET http://\n(qua proxy)", "CONNECT https://\n(tunnel TCP)", "/exec\n(lệnh shell)"]
    med = [1.144, 1.463, 0.995]
    lo = [0.891, 0.463, 0.992]
    hi = [1.256, 1.516, 1.006]
    colors = [BLUE, AMBER, TEAL]
    bars = ax.bar(items, med, color=colors, width=0.52, alpha=0.9, zorder=3)
    ax.errorbar(items, med, yerr=[[m - l for m, l in zip(med, lo)], [h - m for m, h in zip(med, hi)]],
                fmt="none", ecolor=INK, elinewidth=1.4, capsize=6, zorder=4)
    ax.axhline(1.0, color=GRAY, ls="--", lw=1.2, zorder=2)
    ax.text(0.02, 0.955, "Đường đứt: IDLE_INTERVAL = 1,0 s", transform=ax.transAxes, color=GRAY, fontsize=8.8, ha="left", va="top")
    for b, m in zip(bars, med):
        ax.text(b.get_x() + b.get_width() / 2, m + 0.08, f"{m:.3f} s", ha="center", va="bottom",
                fontsize=10, fontweight="bold", color=INK)
    ax.set_ylim(0, 1.9)
    ax.set_ylabel("Thời gian phản hồi (giây)", fontsize=10.5)
    ax.set_title("Thời gian phản hồi qua proxy pivot-stealth (loopback, 3 lần đo: min–max)",
                 fontsize=12, fontweight="bold", color=NAVY, pad=12)
    ax.grid(axis="y", ls=":", color="#CBD5E1", zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="x", labelsize=9.2)
    ax.tick_params(axis="y", labelsize=9)
    fig.text(0.5, 0.01, "Nguồn: tự đo ngày 18/12/2026, server + agent cùng máy, đích example.com (577 byte). "
             "Lưu ý: giá trị chịu ảnh hưởng của mạng Internet và nhịp poll 1 s.",
             ha="center", fontsize=8.3, color=GRAY)
    fig.savefig(OUT / "fig4_latency.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    fig_nat(); fig_http_proxy(); fig_architecture(); fig_sequence(); fig_frames(); fig_docker(); fig_latency()
    print("Figures written to", OUT)

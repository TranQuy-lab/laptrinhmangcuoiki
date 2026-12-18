# NetPivot — Network Pivoting qua đường hầm HTTP/HTTPS

Đồ án môn **Lập trình mạng**: nghiên cứu và mô phỏng kỹ thuật network pivoting / lateral movement dựa trên đường hầm HTTP/HTTPS. Nguyên mẫu viết bằng Python thuần (thư viện chuẩn), không cần cài thêm gói mạng nào.

- **Server (`tunnel/server.py`)** — một tiến trình gồm: C2 long-poll HTTP/HTTPS cho nhiều agent, HTTP forward proxy (absolute-URI + `CONNECT`), bảng route CIDR longest-prefix chọn pivot, `GET /status` để chẩn đoán.
- **Agent (`tunnel/agent.py`)** — pivot host, **không mở cổng lắng nghe**, chỉ gọi HTTPS đi ra C2 (token HMAC, TLS verify, certificate pin SHA-256), mở socket đích và chuyển byte thô cho tunnel.
- **Lab (`lab/`)** — Docker Compose 3 mạng nội bộ tách biệt: edge `172.28.10.0/24`, DMZ `172.28.20.0/24`, Core `172.28.40.0/24`; 2 pivot, 3 dịch vụ đích (nginx + TLS), DNS nội bộ; script đo và kịch bản từ chối.
- **Báo cáo** — `BAO_CAO_DO_AN_NETWORK_PIVOTING_LAP_TRINH_MANG.{docx,pdf,md}` sinh từ `scripts/report_content.py` + `scripts/build_report.py`; hình vẽ trong `report_assets/`.

## Cấu trúc

```
tunnel/          server.py (576 dòng), agent.py (391), common.py (21)
lab/             docker-compose.yml, netem-compose.yml, dnsserver.py, certs/, www/, scripts/
report_assets/   JSON kết quả đo, 9 hình PNG, bao_cao.html
scripts/         report_content.py, build_report.py, make_figures.py
```

## Chạy nhanh

```bash
# 1) Dựng lab (Docker + Docker Compose v2)
cd lab
docker compose -p netpivot up -d --build

# 2) Ví dụ: HTTP absolute-URI qua pivot1 (DMZ) và HTTPS CONNECT qua pivot2 (Core) — chạy từ np-att
docker exec -i np-att python3 - <<'PY'
import ssl, socket
s = socket.create_connection(("172.28.10.10", 8081), timeout=10)
s.sendall(b"GET http://172.28.20.30/ HTTP/1.1\r\nHost: 172.28.20.30\r\nConnection: close\r\n\r\n")
print(s.recv(400).decode("utf-8", "replace").split("\r\n")[0])
s.close()

s = socket.create_connection(("172.28.10.10", 8081), timeout=10)
s.sendall(b"CONNECT 172.28.40.60:443 HTTP/1.1\r\nHost: 172.28.40.60:443\r\n\r\n")
print(s.recv(200).split(b"\r\n")[0].decode())
ctx = ssl.create_default_context(cafile="/certs/ca.pem")
t = ctx.wrap_socket(s, server_hostname="portal.internal")
t.sendall(b"GET / HTTP/1.1\r\nHost: portal.internal\r\nConnection: close\r\n\r\n")
print(t.recv(400).decode("utf-8", "replace").split("\r\n")[0])
PY

# 3) Chạy lại toàn bộ thí nghiệm, sinh JSON trong report_assets/
#    (cần build image netem trước: docker build -t netpivot/netem:local -f lab/Dockerfile.netem .)
sh lab/scripts/run_all.sh

# 4) Vẽ lại hình + sinh báo cáo (từ thư mục gốc repo)
python3 scripts/make_figures.py
PYTHONPATH=scripts python3 scripts/build_report.py

# 5) Dừng lab
docker compose -p netpivot down
docker compose -f lab/netem-compose.yml -p netpivot-bench down --remove-orphans
```

Cấu hình tối thiểu khi chạy server/agent ngoài lab:

```bash
PIVOT_TOKEN=<token> PIVOT_AGENTS=pivot1:8080:8443 \
PIVOT_ROUTES=172.28.20.0/24=pivot1,172.28.40.0/24=pivot2,default=pivot1 \
PIVOT_TLS_CERT=certs/server.pem PIVOT_TLS_KEY=certs/server.key \
python3 tunnel/server.py

PIVOT_TOKEN=<token> PIVOT_C2=https://c2.edge.lab:8443 \
PIVOT_CA=certs/ca.pem PIVOT_PIN=<sha256 của server.pem> \
python3 tunnel/agent.py
```

Toàn bộ biến môi trường: Phụ lục B của báo cáo.

## Kết quả đo chính (18/12/2026, lab Docker 3 phân đoạn)

| Phép đo | Kết quả |
|---|---|
| Tải 2 MiB qua CONNECT + TLS (pivot2 → portal) | trung vị **0,138 s — 15,25 MB/s** |
| 4 tunnel song song, mỗi tunnel 2 MiB | **31,19 MB/s** tổng (0,269 s) |
| HTTP nhỏ qua proxy absolute-URI (pivot1 → wiki) | **26,31 ms** (trực tiếp 0,38 ms) |
| Tối ưu nhịp long-poll (`ACTIVE_HOLD=0,02`, `TCP_NODELAY`, trả ngay khi có rx) | 1.129 ms → 57,4 ms → **26,0 ms** |
| `tc netem` 0 / 20 / 80 ms trên att | 15,18 / 9,71 / 3,61 MB/s |
| Token sai | C2 trả 404, agent dừng, 0 poll |
| Certificate pin sai | `certificate pin mismatch`, 0 poll |
| Kết nối trực tiếp từ att tới DMZ/Core | `Network unreachable` (chỉ đi được qua tunnel) |

## Ghi chú

- Mọi token, chứng chỉ, tên miền trong repo chỉ dùng cho lab cô lập; không dùng cho môi trường thật.
- Chứng chỉ tự ký nằm ở `lab/certs/`; nếu sinh lại (Phụ lục D), cập nhật `PIVOT_PIN` trong `lab/docker-compose.yml` theo `openssl x509 -in server.pem -outform DER | sha256sum`.

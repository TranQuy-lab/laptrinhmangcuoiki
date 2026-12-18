# ĐỀ CƯƠNG CHI TIẾT ĐỒ ÁN MÔN HỌC

TRƯỜNG ĐẠI HỌC [TÊN TRƯỜNG]
KHOA [TÊN KHOA] — BỘ MÔN MẠNG MÁY TÍNH
HỌC PHẦN: LẬP TRÌNH MẠNG

## ĐỀ TÀI

**pivot-stealth — Xây dựng hệ thống C2 HTTP và proxy mạng qua máy client (mô phỏng trong phòng thí nghiệm)**

- Sinh viên thực hiện: [Họ tên] — MSSV: [.........] — Lớp: [.........]
- Giảng viên hướng dẫn: [.........]
- Thời gian thực hiện: [tuần .../2026 — tuần .../2026]
- TP. Hồ Chí Minh, tháng 12 năm 2026

## 1. THÔNG TIN CHUNG VỀ ĐỀ TÀI

| Hạng mục | Nội dung |
|---|---|
| Tên đề tài | pivot-stealth — C2 HTTP và proxy mạng qua máy client |
| Học phần | Lập trình mạng |
| Hình thức | Đồ án cá nhân, sản phẩm chạy được + báo cáo |
| Ngôn ngữ / nền tảng | Python 3 (chỉ thư viện chuẩn), Linux và Windows 10/11; Docker cho môi trường demo |
| Mã nguồn | https://github.com/TranQuy-lab/pivot-stealth |
| Thời lượng dự kiến | 5 tuần (khoảng 60 giờ) |

## 2. LÝ DO CHỌN ĐỀ TÀI

- **Nhu cầu thực tế:** máy trong mạng LAN hoặc sau NAT không có IP công khai, không thể bị gọi vào từ ngoài. Muốn dùng mạng của máy đó (hoặc chạy tác vụ trên đó) từ xa thì hai phía phải xuất phát từ một luồng đi ra: máy bên trong tự kết nối tới một server trung gian, server gửi lệnh xuống theo cơ chế hỏi—đáp. Đây chính là bài toán của proxy "ngược" (reverse proxy/pivot) và của mô hình C2 (command and control).
- **Kiến thức của môn học:** đề tài dùng hầu hết nội dung môn Lập trình mạng: socket TCP/UDP, HTTP và HTTP proxy (GET và CONNECT), TLS ở mức truyền byte, lập trình đa luồng, xử lý tiến trình và vòng lặp sự kiện, địa chỉ IP/NAT, mô hình client—server.
- **Góc nhìn phòng thủ:** các thành phần của một con trojan (agent tự gọi về C2, chạy lệnh từ xa, tồn tại qua đăng nhập lại, ẩn khỏi danh sách tiến trình) được dựng trong phòng thí nghiệm để hiểu vì sao chúng hoạt động và để lại dấu vết gì (ps, ss, netstat, Task Scheduler, kết nối ra ngoài). Hiểu cơ chế là cơ sở để nhận diện và viết luật phát hiện.

## 3. MỤC TIÊU

### 3.1. Mục tiêu tổng quát

Xây dựng bộ công cụ gồm server và agent chạy trên Python thuần, cho phép từ server: mượn đường ra Internet của máy client (proxy HTTP/HTTPS), chạy lệnh trên máy client, và duy trì kết nối trong điều kiện mạng thay đổi; kèm bộ tài liệu hướng dẫn, kịch bản demo và báo cáo môn học.

### 3.2. Mục tiêu cụ thể

1. Server C2 bằng HTTP trên cổng 18443: agent gọi vào theo chu kỳ để nhận task và gửi kết quả; quản lý phiên theo token + `sid`.
2. Proxy HTTP trên cổng 18081: phục vụ `GET http://` (trả nguyên response, tối đa 2 MB) và `CONNECT` cho https hoặc bất kỳ TCP nào; dữ liệu đi qua agent nên ra Internet bằng IP và mạng của client.
3. Lệnh `/exec`: server gửi lệnh, agent chạy bằng shell của client, trả `stdout + stderr` và exit code.
4. Agent đáng tin trong lab: tự nối lại khi mất mạng, tự dò server trong LAN (`discover.py`), chạy ngầm, tự chạy khi đăng nhập (Windows Task Scheduler / Linux crontab), đổi được tên tiến trình.
5. Kiểm chứng bằng demo Docker (hai mạng tách nhau) và demo trên máy/máy ảo; đo độ trễ, thông lượng tương đối, các trường hợp lỗi.

### 3.3. Sản phẩm đầu ra

- Mã nguồn: `server.py`, `agent.py`, `discover.py`, `rendezvous.py`, `egress_proxy.py`, script chạy, cấu hình Docker demo.
- Tài liệu: README, `HUONG_DAN.md` (hướng dẫn đầy đủ), `KICH_BAN_DEMO.md` (kịch bản demo 7 bước), `GHICHU.md`, `BAO_CAO.md`, và báo cáo cuối kỳ.
- Repo công khai kèm gói `pivot-stealth-code.zip` để tải nhanh.

## 4. ĐỐI TƯỢNG VÀ PHẠM VI

### 4.1. Đối tượng nghiên cứu

- Cơ chế NAT và mô hình kết nối đi ra; HTTP proxy, `CONNECT`; tunnel TCP.
- Mô hình C2 dạng polling (beacon) trên HTTP; cấu trúc task/result; quản lý session và hàng đợi frame.
- Cơ chế duy trì tiến trình: vòng lặp tự nối lại, đăng nhập tự chạy, chạy ẩn/hidden console.

### 4.2. Phạm vi

- Toàn bộ thực nghiệm trong phòng thí nghiệm: máy chủ Linux của người thực hiện, client là container Docker trong cùng máy mạng LAN, hoặc máy ảo Windows 10 trên cùng máy.
- Giao thức: HTTP không mã hoá giữa agent và server (trong lab); phần TLS chỉ ở đầu-cuối qua tunnel `CONNECT`.
- Mạng: IPv4, mạng LAN/bridge; không xử lý IPv6.
- Chỉ 1 agent / 1 token / 1 phiên được phục vụ proxy mỗi instance server.

### 4.3. Ngoài phạm vi

- Không nhắm tới người dùng hay hệ thống thật ngoài phòng thí nghiệm; không có chống mã độc (AV/EDR bypass), không đóng gói/né tránh phát hiện, không rootkit hay module nhân.
- Không hỗ trợ nhiều agent đồng thời qua một server, không mã hoá kênh C2, không proxy UDP/SOCKS5, không xử lý POST/PUT trên tunnel HTTP.

## 5. PHƯƠNG PHÁP NGHIÊN CỨU

1. **Nghiên cứu tài liệu:** RFC 9110 (HTTP semantics, CONNECT), RFC 9293 (TCP), tài liệu Python `http.server`, `urllib`, `socket`, `subprocess`, tài liệu Docker networking; các ghi chép về MITRE ATT&CK cho nhóm hành vi liên quan (proxy, task gọi ra C2, scheduled task, command shell).
2. **Thiết kế thực nghiệm:** dựng nguyên mẫu nhỏ trước (một GET qua proxy), rồi mở rộng: thêm CONNECT, thêm phiên/token, thêm exec, thêm discover, Docker hai mạng.
3. **Cài đặt và thực nghiệm:** viết mã; dựng kịch bản kiểm thử; đo thời gian phản hồi, đếm byte; thử các tình huống lỗi (token sai, agent chết, agent khởi động lại giữa chừng, mất mạng).
4. **Đánh giá:** so sánh với kỳ vọng, ghi lại giới hạn và hướng cải tiến.

Công cụ dùng: Python 3.12, curl, netcat (`nc`), ssh, Docker, Git/GitHub, trình soạn văn bản.

## 6. KẾT CẤU DỰ KIẾN CỦA BÁO CÁO

| Phần | Nội dung | Số trang dự kiến |
|---|---|---|
| Mở đầu | Lý do, mục tiêu, đối tượng, phương pháp | 2–3 |
| Chương 1 | Cơ sở lý thuyết | 10–12 |
| Chương 2 | Phân tích và thiết kế hệ thống | 12–15 |
| Chương 3 | Cài đặt | 12–15 |
| Chương 4 | Thử nghiệm và đánh giá | 8–10 |
| Kết luận | Tóm tắt, hạn chế, hướng phát triển | 1–2 |
| Tài liệu tham khảo | 10–15 mục | 1 |
| Phụ lục | Hướng dẫn chạy, kịch bản demo, bảng biến môi trường | 3–5 |
| **Tổng** | | **50–60** |

## 7. NỘI DUNG CHI TIẾT DỰ KIẾN

### 7.1. Phần mở đầu

- Bối cảnh: máy sau NAT, nhu cầu dùng mạng của máy đó từ bên ngoài; quan hệ giữa ba khái niệm: proxy, reverse shell/C2, pivot.
- Tuyên bố đề tài, câu hỏi nghiên cứu: *agent nằm sau NAT có thể nhận lệnh và chuyển byte cho server bằng cách nào; độ trễ và giới hạn của cách đó; dấu vết nó để lại trên mạng và máy client là gì?*
- Mục tiêu, phạm vi, phương pháp, tổng quan kết quả đạt được.
- Giải thích ngắn cách đọc repo và cách chạy demo (tham chiếu README).

### 7.2. Chương 1. Cơ sở lý thuyết

**1.1. Mô hình TCP/IP, NAT và bài toán kết nối từ ngoài.**
- Địa chỉ IP, cổng, TCP 3 bước bắt tay, trạng thái kết nối; UDP không trạng thái.
- NAT/PAT: bảng ánh xạ, vì sao một kết nối mới đi vào từ ngoài không có mục trong bảng thì bị bỏ; kết nối đi ra mở ra đường quay về. Hệ quả thiết kế: agent phải là bên khởi tạo kết nối.
- Các cách vượt NAT trong phạm vi bài học: relay/C2 trung gian, UPnP, hole punching, port-forward — so sánh; lý do chọn C2 trung gian.

**1.2. HTTP và HTTP proxy.**
- Request/response, phương thức, mã trạng thái, header `Content-Length`, `Transfer-Encoding`, `Content-Type`.
- Proxy không trong suốt: client gửi request dạng absolute-URI (`GET http://...`) hoặc `CONNECT host:port` cho kết nối TCP đích.
- Ngữ nghĩa `CONNECT`: proxy chỉ chuyển byte hai chiều, TLS thực hiện đầu-cuối giữa client và đích; vì sao proxy không đọc được nội dung https.
- Phân biệt HTTP proxy và SOCKS5 (TCP/UDP, xác thực, không hiểu HTTP).

**1.3. C2 dạng polling và cấu trúc phiên.**
- Vì sao phiên đi ra dùng hỏi—đáp theo nhịp: agent gửi POST chu kỳ ~1 s, server trả task ngay trong response (piggyback), kết quả của task trước được gửi kèm ở lần POST sau.
- Task/result: cấu trúc dữ liệu, mã tương quan; hàng đợi 1 slot và việc chỉ một task "đang treo" cho mỗi phiên.
- Phiên: `token`, `sid` (UUID của agent), `active_sid`, đổi `sid` khi agent khởi động lại; buffer 200 message gần nhất để theo dõi.
- Frame cho tunnel: mô tả `cid`, `op` (`open`, `data`, `close`), `host`, `port`, dữ liệu base64; ghép cặp logic hai chiều.

**1.4. Duy trì kết nối và tồn tại.**
- Vòng lặp bắt lỗi `URLError`/timeout, backoff 1 giây; vì sao agent không thoát.
- Tự chạy khi đăng nhập: Windows Task Scheduler (`onlogon`), Registry `HKCU\...\Run`, Startup folder; Linux `crontab @reboot`; `pythonw` không có console.
- Dấu vết: `ps`, `ss -ltnp`, `netstat -ano`, Task Manager, `Tasks\PivotAgent`; ý nghĩa cho giám sát.
- Đặt tên và ẩn: `prctl(PR_SET_NAME)` và `exec -a` trên Linux; kiến thức về namespace tiến trình; giới hạn (cùng user vẫn thấy); trên Windows tên trong Task Manager vẫn là `pythonw.exe`.

**1.5. Discovery trong LAN.**
- UDP broadcast và giới hạn broadcast domain; gói announce/scan; cách agent tìm cổng C2, cổng proxy khi IP server đổi.
- Giới hạn: khác mạng/cùng VLAN không thấy; phương án rendezvous qua HTTP để tra cứu IP.

**1.6. Lập trình song song.**
- `ThreadingHTTPServer`: mỗi request một luồng; khóa dùng chung (`sessions_lock`, `session["lock"]`), `threading.Event` để chờ kết quả.
- `select.select` trong agent cho nhiều socket tunnel; nguy cơ treo một luồng làm cả hàng đợi dừng (timeout 20 s của exec, 15 s của proxy).

**1.7. Công nghệ sử dụng.**
- Python 3 thư viện chuẩn (`http.server`, `urllib.request`, `socket`, `select`, `threading`, `subprocess`, `base64`, `json`, `os`, `sys`, `ctypes`).
- Docker networking: network `internal`, publish port, `host.docker.internal`; dựng môi trường hai mạng tách nhau.
- Git/GitHub cho quản lý mã và nộp bài.

### 7.3. Chương 2. Phân tích và thiết kế hệ thống

**2.1. Kiến trúc tổng thể.**
- Sơ đồ khối: `[Server: C2Handler :18443 | ProxyHandler :18081 | session store]` ← agent poll → `[Agent : fetch/tunnel/exec]` → "Internet/mạng nội bộ của client".
- Hai chiều dữ liệu: lệnh đi xuống trong response POST; kết quả đi lên trong POST kế tiếp; byte của tunnel đi trong trường `down` (xuống) và `outbox` (lên).
- Danh sách các thành phần và trách nhiệm; sơ đồ tuần tự cho một lần `curl -x ... https://...` (ProxyHandler → session/result → agent GET → POST lấy task → POST gửi result → proxy trả client).

**2.2. Thiết kế giao thức C2.**

| Thực thể | Hướng | Trường chính |
|---|---|---|
| POST `/` (C2) | agent → server | `token`, `sid`, `msg`, `down` (frames), `result` (của task trước) |
| Response POST | server → agent | `status`, `active_sid`, `buffer_size`, `task`, `frames` |
| `task` | server → agent | `id`, `url` (tải hộ) hoặc `id`, `cmd` (chạy lệnh) |
| `result` | agent → server | `status` (HTTP code hoặc exit code), `content_type`, `body_b64` |
| `frame` | hai chiều | `cid`, `op` = open/data/close, `host`, `port`, `data` (base64) |
| GET `/discover?token=` | agent/người → server | trả `{service, c2_port, proxy_port}` cho discovery |
| GET `/exec?token=&cmd=` | người dùng → server | gửi task `cmd` và chờ kết quả giống proxy |

- Bảng mã lỗi: 403 token sai; 404 thiếu token/cmd; 503 chưa có agent; 504 quá `PROXY_TIMEOUT` 15 s.
- Xác thực bằng token tĩnh, truyền trong body/query; phân tích rủi ro (ai có token thì điều khiển được agent).

**2.3. Thiết kế phiên và đồng bộ.**
- `get_session(token, sid, client_ip)`: tạo mới khi token lạ hoặc `sid` đổi; giữ buffer deque 200; trạng thái `task`, `result`, `frames`, `done` Event, `lock`.
- `take_task`: chỉ giao task khi đúng `sid` đang active; task một slot; tránh giao trùng khi agent cũ còn sống.
- `collect_frames`/`apply_frames`: hai chiều của tunnel, gắn `cid` duy nhất mỗi phiên.
- Bảng trạng thái: chưa có agent → có agent → task đang chờ → có kết quả → timeout (504).

**2.4. Thiết kế proxy 18081.**
- `do_GET`: chỉ nhận absolute-URI `http://`; tạo task `url`; chờ `done`; trả body/headers từ agent. HTTP (không TLS) nên proxy đọc được tiêu đề.
- `do_CONNECT`: mở tunnel theo chuẩn: trả `200 Connection established`, cấp `cid`, hai luồng chuyển byte giữa client socket và hàng đợi frame; đóng hai phía khi một phía đóng.
- Giới hạn: GET body ≤ 2 MB (agent cắt `read(2MB)`); không POST/PUT; không cache; không xác thực người dùng proxy.

**2.5. Thiết kế điều khiển `/exec`.**
- Người dùng gọi `GET /exec?token=...&cmd=...`; server dùng chung session của `PROXY_TOKEN`, gửi task `cmd`; agent `subprocess.run(cmd, shell=True, capture_output=True, timeout=20)`; trả về `stdout+stderr`, exit code trong `result.status`.
- Windows: shell là `cmd.exe` (lệnh nhiều vế `&`); Linux: `/bin/sh` (`;`).

**2.6. Thiết kế agent.**
- Một vòng lặp: đọc byte từ các socket tunnel → tải kết quả → POST → xử lý task/frames → ngủ `IDLE_INTERVAL` 1 s (nếu vừa có task thì lặp lại ngay).
- `fetch(url)`: `urllib.request` timeout 8 s; bắt `HTTPError` để trả status; lỗi khác → status 500.
- Tunnel: `socks` dict `cid → socket`; `select` 0 s cho đọc; giới hạn kích thước mỗi frame; đóng socket khi lỗi.
- Chống chết khi mất mạng: bắt `URLError` in thông báo, `time.sleep(1)` rồi thử lại.
- Tự dò server: `SERVER_URL=auto` → `discover.find()` bằng UDP broadcast trước khi vào vòng loop.
- Tương thích Windows: thay `sys.stdout=None` khi chạy bằng `pythonw`; `reconfigure(encoding='utf-8')` để tránh lỗi mã hoá; `HIDE_CONSOLE` bật ẩn cửa sổ.

**2.7. Thiết kế discovery và rendezvous.**
- `discover.py`: `announce` server nghe UDP 18444 và phát quảng bá các IP mạng; `scan(token)` agent phát gói dò; `find()` thử UDP trước, rồi quét TCP các dải subnet của máy với timeout 150 ms mỗi đích.
- `rendezvous.py`: điểm hẹn HTTP cố định cho trường hợp khác LAN: agent đăng ký IP:port hiện tại theo token, server lấy về; nêu hạn chế (cần IP công khai).

**2.8. Thiết kế triển khai và vận hành.**
- Bảng cổng: 18443 TCP C2, 18081 TCP proxy, 18444 UDP discovery.
- Bảng biến môi trường: `TOKENS`/`TOKEN`, `PROXY_TOKEN`, `PROXY_TIMEOUT`, `C2_HOST`, `C2_PORT`, `PROXY_HOST`, `PROXY_PORT`, `DISC_PORT`, `QUIET`, `PROC_NAME`, `HIDE_CONSOLE` (server); `SERVER_URL`, `TOKEN`, `QUIET`, `PROC_NAME`, `HIDE_CONSOLE` (agent).
- Kịch bản chạy: server trên máy LAN, agent trên client, cấu hình mặc định `192.168.1.19:18443` cho mục đích demo; Docker cho môi trường 2 mạng.
- Tự chạy khi đăng nhập, firewall, chạy nền, ghi log.

**2.9. Đánh giá thiết kế.**
- Đơn giản để hiểu và sửa (một file server, một file agent, không thư viện ngoài).
- Trả lời được câu hỏi: vì sao polling chứ không phải kết nối thường trực; vì sao dùng HTTP cho cả ba việc (task, tunnel, exec) thay vì một giao thức riêng; chi phí (1 chu kỳ = 1 RTT + sleep).

### 7.4. Chương 3. Cài đặt

**3.1. Tổ chức mã nguồn.** Bảng file, dòng, trách nhiệm: `server.py` (369 dòng), `agent.py` (201), `discover.py` (176), `rendezvous.py` (172), `egress_proxy.py` (83), `demo/relay.py`, `demo/docker-compose.yml`, `demo/run_demo.sh`, `run.sh`, `run-win.bat`.

**3.2. Server (`server.py`).**
- Hàm: `get_session`, `take_task`, `collect_frames`, `apply_frames`, `C2Handler` (`do_POST`, `do_GET` với `/discover`, `/exec`), `ProxyHandler` (`do_GET`, `do_CONNECT`), `main`.
- Giải thích luồng POST: parse JSON → kiểm token → lấy session → append `msg` + cắt 200 → giao task → nhận `down` frames → nhận `result` → trả frames.
- Giải thích luồng CONNECT: sinh `cid`, chờ response 200, vòng `select` hai chiều.
- Đồng bộ: `sessions_lock` khóa cấp dict, `session["lock"]` khóa từng phiên; tránh deadlock; `done` Event.
- Chuẩn mã hoá/đầu ra: `send_response`, `Content-Length`, kiểm tra UTF-8, tiếng Việt khi `-u`; trên Windows console cp1252 → reconfigure.
- Ẩn tiến trình: `prctl(PR_SET_NAME)` (Linux), `exec -a` hoặc `PROC_NAME`; `QUIET=1` tắt print.

**3.3. Agent (`agent.py`).**
- Khởi tạo: `SID = uuid4().hex`, `pending`, `socks`, `outbox`, `counter`; banner.
- `discover_server`, `fetch`, `close_sock`; vòng while: đọc tunnel → tải ảnh → POST JSON → giao thức với response → ngủ.
- Xử lý task `url` (fetch) và `cmd` (subprocess), dựng `result`.
- Ẩn console / tiến trình, in thân thiện.

**3.4. Các module phụ.**
- `discover.py` (announce, scan, find, local_networks) — giới hạn broadcast domain.
- `rendezvous.py` (đăng ký/lấy địa chỉ agent qua HTTP).
- `egress_proxy.py` — proxy HTTP độc lập không cần agent, dùng để so sánh và làm dự phòng.
- `demo/*`: compose với hai network `srvnet` internal và `clientnet`, relay chuyển cổng 28081/28443 → 18081/18443.

**3.5. Cấu hình và script.**
- Bảng biến môi trường thực tế đã cài (đối chiếu với mục 2.8).
- `run.sh`: start/stop/status, ghi pid `/dev/shm`; `run-win.bat`: `pythonw`.
- Hướng dẫn cài: Python, Docker (nếu demo), firewall Windows/Linux.

**3.6. Bảo mật triển khai (trong phạm vi lab).**
- Token tĩnh, `PROXY_TOKEN`; không xác thực ở proxy 18081; rủi ro ai trong LAN cũng dùng được; cách hạn chế: bind loopback, firewall theo IP nguồn.
- Không dùng HTTPS giữa agent—server vì mục tiêu đơn giản và quan sát bằng pcap; hạn chế nêu rõ.

**3.7. Trích dẫn mã nguồn tiêu biểu.** Chỉ gồm các đoạn ngắn (≤ 30 dòng): `do_POST`, `do_CONNECT`, vòng lặp agent, xử lý `exec`.

### 7.5. Chương 4. Thử nghiệm và đánh giá

**4.1. Môi trường thử nghiệm.**
- Máy chủ: Linux (Ubuntu), Python 3.12, IP LAN `192.168.1.19` (cố định cho demo), IP công cộng `14.165.203.184`.
- Client 1: container `pivot-client` (python:3.12-slim) trên bridge network, IP `172.17.0.2`.
- Client 2 (dự kiến): máy ảo Windows 10 dùng `py agent.py` hoặc `pythonw` + Task Scheduler; nếu không có thì ghi rõ phần này chỉ kiểm tra cú pháp/không chạy được.
- Client 3: Colab (đã thử trước đó — theo `GHICHU.md`).

**4.2. Kịch bản kiểm thử và kết quả mong đợi.**

| Mã | Kịch bản | Thao tác | Kết quả kỳ vọng |
|---|---|---|---|
| T1 | Agent kết nối, tạo phiên | `python3 server.py`; `python3 agent.py` | Server in `[MỚI] Tạo session mới | Token: ... | IP: ...`; agent in `[OK - HTTP] Đã gửi #... | Buffer trên Server: ...` |
| T2 | Proxy HTTP GET | `curl -x http://<IP>:18081 http://example.com/ -o /dev/null -w '%{http_code} %{size_download}'` | `200 577`; server log `[PROXY] ... GET ...`; agent log `[TASK] ...` |
| T3 | Proxy HTTPS CONNECT | `curl -x http://<IP>:18081 https://ifconfig.me` | Ra IP công cộng của client, không phải server; agent log `[TUNNEL] Mở ifconfig.me:443 (cid=…)` |
| T4 | Chạy lệnh `/exec` | `curl -s -G 'http://<IP>:18443/exec' --data-urlencode token=... --data-urlencode 'cmd=id; uname -a'` | Trả uid, kernel của **client**; server log `[EXEC] ... rc=0` |
| T5 | Token sai | `/exec?token=NOPE...`; `POST` token sai | 404 (exec) / 403 (POST); không ảnh hưởng phiên |
| T6 | Chưa có agent | tắt client rồi gọi proxy | 503 "Agent chưa kết nối"; sau restart agent → 200 |
| T7 | Agent không trả lời | giữ proxy khi agent đang chạy nhưng bị treo | 504 sau `PROXY_TIMEOUT` 15 s |
| T8 | Mất mạng rồi có lại | tắt mạng container (`docker network disconnect`) | Agent in `[MẤT MẠNG] ...`, tự nối lại khi có mạng, cùng `sid` hoặc `sid` mới |
| T9 | Agent khởi động lại giữa chừng | kill agent, chạy lại | Server tạo session mới với `sid` mới; task cũ không bị giao cho `sid` cũ |
| T10 | Tự chạy khi login | `schtasks /create ... /sc onlogon /f`; logoff → login | Agent tự chạy, lại hiện `[MỚI]`; Task Manager có `pythonw.exe` |
| T11 | Discovery trong LAN | `SERVER_URL=auto python3 agent.py` | Agent tìm ra server bằng UDP 18444 mà không cần nhập IP |
| T12 | Hai lệnh song song | hai curl cùng lúc | Cả hai 200; quản lý khóa phiên đúng; nêu thứ tự phục vụ |

**4.3. Đo lường.**
- Thời gian phản hồi: GET http ~0,27 s; https ~1,46 s/0,50 s/0,41 s (số đo trước đó, ghi lại trong báo cáo kèm điều kiện đo).
- Hai request song song: ~1,32 s và 1,65 s, đều 200 — chứng minh khoá phiên hoạt động, không mất dữ liệu.
- Kích thước: `example.com` 577 byte; giới hạn GET 2 MB; frame base64 (tăng ~33%).
- Bảng đối chiếu kỳ vọng / thực tế; nêu sai khác (ví dụ: HTTP nhỏ nhanh, HTTPS chịu 2 RTT thêm do CONNECT).

**4.4. Phân tích kết quả và so sánh.**
- So với `egress_proxy.py` (proxy chạy thường) và với ssh `-D` (SOCKS) trên tiêu chí: cần agent không, dùng được sau NAT không, phạm vi giao thức (HTTP/any TCP), độ trễ, bảo mật.
- Nhận xét về tính khả dụng thực tế trong LAN, khi client dùng 4G/hotspot (IP công cộng của họ thay đổi theo mạng).

**4.5. Hạn chế và hướng phát triển.**
- Hạn chế: 1 agent/token, proxy không xác thực, token đi trên HTTP thô, polling gây trễ tới ~1 s, chỉ GET ≤ 2 MB, không UDP, dễ bị phát hiện bởi sinkhole/DNS/HTTP beacon nếu phân tích lưu lượng, timeout của agent bị chặn trong lúc fetch.
- Hướng: nhiều agent (bảng `token → session` riêng), long-poll hoặc WebSocket để giảm trễ, SOCKS5 cho UDP, xác thực proxy, TLS/mTLS cho C2, chunked upload, watchdog/service, ghi log có cấu trúc.

### 7.6. Kết luận

- Tóm tắt lại bài toán, giải pháp, các kết quả đạt được so với mục tiêu (đối chiếu từng mục 3.2).
- Bài học: hiểu sâu hơn về NAT/HTTP proxy/CONNECT/TLS, polling, đồng bộ luồng, cross-platform Python (UTF-8, `pythonw`), đọc log mạng.
- Hạn chế chung và hướng phát triển ngắn gọn.

### 7.7. Tài liệu tham khảo (dự kiến)

1. R. Fielding, M. Nottingham, J. Reschke (eds.), *RFC 9110 — HTTP Semantics*, IETF, 2022. (mục 9.3.6 CONNECT)
2. W. Eddy (ed.), *RFC 9293 — Transmission Control Protocol (TCP)*, IETF, 2022.
3. A. S. Tanenbaum, D. J. Wetherall, *Computer Networks*, 5th ed., Pearson.
4. J. F. Kurose, K. W. Ross, *Computer Networking: A Top-Down Approach*, 8th ed., Pearson.
5. Python Software Foundation, *Python 3.12 Documentation*: `http.server`, `urllib.request`, `socket`, `select`, `subprocess`, `threading`, `ctypes`.
6. Docker Docs, *Networking overview — bridge, internal network, port publishing*.
7. MITRE ATT&CK: T1090 (Proxy), T1105 (Ingress Tool Transfer), T1053.005 (Scheduled Task: Windows), T1059 (Command and Scripting Interpreter).
8. P. Srisuresh, K. Egevang, *RFC 3022 — Traditional IP Network Address Translator (Traditional NAT)*.
9. M. Leech et al., *RFC 1928 — SOCKS Protocol Version 5* (so sánh).
10. Tài liệu repo: `README.md`, `HUONG_DAN.md`, `KICH_BAN_DEMO.md`, `BAO_CAO.md`.

### 7.8. Phụ lục

- A. Hướng dẫn cài đặt và chạy nhanh (sao chép từ README).
- B. Kịch bản demo 7 bước (`KICH_BAN_DEMO.md`).
- C. Bảng biến môi trường và mặc định.
- D. Bảng mã lỗi.
- E. Danh mục hình vẽ và bảng biểu.

## 8. DANH MỤC HÌNH VẼ VÀ BẢNG DỰ KIẾN

| Mã | Tên | Vị trí |
|---|---|---|
| Hình 1.1 | NAT/PAT: kết nối đi ra mở bảng ánh xạ | Chương 1 |
| Hình 1.2 | HTTP proxy: absolute-URI và CONNECT | Chương 1 |
| Hình 2.1 | Kiến trúc tổng thể pivot-stealth | Chương 2 |
| Hình 2.2 | Sơ đồ tuần tự một lần curl qua proxy | Chương 2 |
| Hình 2.3 | Vòng lặp agent và cấu trúc task/result | Chương 2 |
| Hình 2.4 | Tunnel CONNECT: cid, open/data/close | Chương 2 |
| Hình 4.1 | Sơ đồ Docker demo hai mạng | Chương 4 |
| Bảng 2.1 | Thành phần hệ thống | Chương 2 |
| Bảng 2.2 | Giao thức C2 (trường, hướng, ý nghĩa) | Chương 2 |
| Bảng 2.3 | Cổng và biến môi trường | Chương 2 |
| Bảng 3.1 | Tổ chức mã nguồn | Chương 3 |
| Bảng 4.1 | Môi trường thử nghiệm | Chương 4 |
| Bảng 4.2 | Kịch bản kiểm thử và kết quả | Chương 4 |
| Bảng 4.3 | So sánh với proxy thường / SOCKS | Chương 4 |

## 9. KẾ HOẠCH THỰC HIỆN

| Tuần | Nội dung công việc | Sản phẩm / kiểm chứng |
|---|---|---|
| 1 | Tìm hiểu NAT, HTTP proxy, CONNECT, C2 polling; dựng server + agent đơn giản (GET http) | Nguyên mẫu chạy được: `curl -x` trả nội dung trang |
| 2 | Thêm CONNECT/tunnel TCP, phiên token, hàng đợi task; đo độ trễ | `https` và `ssh` qua proxy thành công |
| 3 | Thêm `/exec`, discovery UDP, tự nối lại; xử lý Windows (`pythonw`, UTF-8, console ẩn) | Kịch bản demo T1–T12 chạy được |
| 4 | Docker 2 mạng, kịch bản demo, tài liệu (README, HUONG_DAN, KICH_BAN_DEMO); đưa lên GitHub | Repo + zip; demo trước máy |
| 5 | Viết báo cáo, tổng hợp kết quả đo, hoàn thiện phụ lục, nộp | Báo cáo 50–60 trang + mã nguồn |

## 10. PHÂN CÔNG VÀ XÁC NHẬN

| Vai trò | Họ tên | Nhiệm vụ chính |
|---|---|---|
| Sinh viên thực hiện | [Họ tên] | Toàn bộ: thiết kế, lập trình, thử nghiệm, viết báo cáo |
| Giảng viên hướng dẫn | [Họ tên] | Góp ý phạm vi, kiểm tra tiến độ, duyệt đề cương |

- Đề cương lập ngày: [..../..../2026]
- Chữ ký sinh viên: ............................  Chữ ký GVHD: ............................

## 11. CHECKLIST TRƯỚC KHI NỘP

- [ ] Báo cáo đủ mục: bìa, mục lục, danh mục từ viết tắt, danh mục hình/bảng, 4 chương, kết luận, tài liệu tham khảo, phụ lục.
- [ ] Mục lục cập nhật (Word: Ctrl+A → F9).
- [ ] Mã nguồn kèm theo zip hoặc link GitHub công khai (đã kiểm tra mở được từ trình duyệt ẩn danh).
- [ ] Kết quả đo có điều kiện rõ ràng; không ghi kết quả không chạy thử.
- [ ] Hình vẽ có số và chú thích; bảng có tên.
- [ ] Kiểm tra chính tả tiếng Việt, thống nhất thuật ngữ (dùng "phiên", "task", "proxy", "agent" thống nhất cả báo cáo).
- [ ] Bản mềm trùng với bản in (nếu nộp kèm).

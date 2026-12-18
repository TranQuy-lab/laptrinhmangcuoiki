# Proxy P2P qua iroh — Máy 1 (Client) / Máy 2 (Server)

Kiến trúc: 2 máy chỉ cần chung 1 chuỗi `SECRET`, tự tìm nhau qua mạng P2P của iroh (không cần copy/paste ticket).
Toàn bộ giao diện Local Dashboard nằm ở Máy 1 (Client); Máy 2 chạy ngầm không giao diện, vẫn giữ chặn mạng nội bộ (Anti-LAN/SSRF) và xác thực khóa 2 chiều.

## Cấu trúc thư mục

```
laptrinhmangcuoiki/
├─ server.py                 # Máy 2 — chạy ngầm, SOCKS5 over P2P, chặn LAN
├─ client.py                 # Máy 1 — P2P client + Local Dashboard (http.server nhúng)
├─ requirements.txt          # iroh
├─ build_windows.bat         # Đóng gói .exe cho cả 2 máy (PyInstaller)
├─ README.md
└─ dist/
   ├─ ProxyMay2/             # Bỏ ProxyMay2.exe + .bat sau khi build
   │  ├─ 1-Bat-Va-Tu-Khoi-Dong.bat
   │  └─ 2-Tat-Va-Go-Bo.bat
   └─ ProxyMay1/             # Bỏ ProxyMay1.exe sau khi build
```

## Chạy thử (không cần đóng gói)

Trên cả 2 máy:

```bash
pip install iroh
```

- Máy 2: `python server.py` (đặt `SECRET` trong `server.py` trùng với Máy 1)
- Máy 1: `python client.py` → tự mở Dashboard bằng Edge (`--app=http://127.0.0.1:8787`), bấm **BẬT PROXY NGAY**, cài SOCKS5 `127.0.0.1:1080` vào trình duyệt.

`SECRET` và cổng SOCKS5 chỉnh trong giao diện, lưu tại `client_config.json` cạnh file chạy.

## Đóng gói .exe (Windows)

Chạy `build_windows.bat` (hoặc 2 lệnh PyInstaller bên dưới) từ thư mục gốc:

```bash
pyinstaller --noconsole --onedir --collect-all iroh --name ProxyMay2 server.py
pyinstaller --noconsole --onedir --collect-all iroh --name ProxyMay1 client.py
```

- Gửi Máy 2: nén cả thư mục `dist\ProxyMay2\` (kèm 2 file .bat đã có sẵn).
- Máy 1: chạy `dist\ProxyMay1\ProxyMay1.exe`.

## Ghi chú vận hành

- Máy 2 chỉ chấp nhận đúng public key Ed25519 suy ra từ `SECRET` (kiểm tra `remote_id`).
- Mọi đích là localhost / RFC1918 / CGNAT 100.64.0.0/10 / link-local / IPv6 nội bộ đều bị chặn với mã SOCKS5 `0x02`.
- Log Máy 2 ghi vào `server.log` cạnh file chạy, được làm mới mỗi lần khởi động.

## Báo cáo đồ án Lập trình mạng

- Báo cáo: `BAO_CAO_DO_AN_NETWORK_PIVOTING_LAP_TRINH_MANG.pdf` (31 trang), bản Word cùng tên `.docx`, và bản `.md`.
- Nội dung: nghiên cứu NAT/PAT, HTTP proxy (absolute-URI & CONNECT), C2 polling, đóng khung/multiplexing nhiều luồng TCP; nguyên mẫu `reference-http-tunnel/`; mô phỏng Docker và kết quả đo loopback ngày 18/12/2026.
- Hình vẽ: `report_assets/`; script dựng báo cáo và hình: `scripts/`.
- Dựng lại báo cáo: `python3 scripts/build_report.py`.

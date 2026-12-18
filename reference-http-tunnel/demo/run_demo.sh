#!/usr/bin/env bash
# demo/run_demo.sh — dựng 2 mạng Docker tách nhau rồi kiểm chứng luồng proxy:
#   server (srvnet nội bộ, KHÔNG Internet) <- client (clientnet, CÓ Internet)
#   relay.py đưa cổng server ra "IP công khai" giả lập (host:28081 / host:28443)
# Chạy: bash demo/run_demo.sh
set -u
cd "$(dirname "$0")"
DC="docker compose -f docker-compose.yml"

$DC down -v >/dev/null 2>&1
$DC up -d --force-recreate >/dev/null
sleep 2

SRV_IP=$(docker inspect pivot-server -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' | head -1)
echo "[demo] server container IP = $SRV_IP (mạng srvnet internal)"

# relay: host:28081 -> server:18081 (proxy) ; host:28443 -> server:18443 (C2)
python3 relay.py "$SRV_IP" 28081:18081 28443:18443 >/tmp/pivot_demo_relay.log 2>&1 &
RELAY=$!
trap 'kill $RELAY 2>/dev/null' EXIT
sleep 2

echo
echo "--- 1) server container có Internet không? (phải FAIL)"
docker exec pivot-server python -c "import urllib.request; print('server internet:', urllib.request.urlopen('http://example.com', timeout=4).status)" 2>&1 | tail -1

echo "--- 2) client container có Internet không? (phải 200)"
docker exec pivot-client python -c "import urllib.request; print('client internet:', urllib.request.urlopen('http://example.com', timeout=4).status)" 2>&1 | tail -1

echo "--- 3) client đã nối tới server chưa? (log client)"
docker logs pivot-client 2>&1 | tail -2
echo "    (log server)"
docker logs pivot-server 2>&1 | grep -E 'CONNECT|Agent' | tail -2

echo "--- 4) HTTP qua proxy: curl -> 127.0.0.1:28081 (server) -> client -> example.com"
curl -sS -m 15 -x http://127.0.0.1:28081 http://example.com/ -o /dev/null -w "http=%{http_code} bytes=%{size_download}\n"

echo "--- 5) HTTPS qua proxy (CONNECT tunnel, TLS đầu-cuối)"
curl -sS -m 15 -x http://127.0.0.1:28081 https://example.com/ -o /dev/null -w "https=%{http_code} bytes=%{size_download}\n"

echo "--- 6) IP công cộng khi đi qua proxy (egress = mạng của client)"
curl -sS -m 15 -x http://127.0.0.1:28081 https://ifconfig.me; echo

echo "--- 7) client log: thấy các [TASK] nó tải hộ"
docker logs pivot-client 2>&1 | grep -E '\[TASK\]|\[CONNECT\]' | tail -4

echo
echo "[demo] xong. Dọn: docker compose -f demo/docker-compose.yml down -v"

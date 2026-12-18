#!/bin/sh
# Chạy toàn bộ thí nghiệm trong lab Docker và ghi số đo vào report_assets/.
# Yêu cầu: docker + docker compose, đã build image netpivot/netem:local
#   docker build -t netpivot/netem:local -f lab/Dockerfile.netem .
# Dùng từ thư mục gốc repo:  sh lab/scripts/run_all.sh
set -e
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
cd "$ROOT"
OUT=report_assets
mkdir -p "$OUT"

echo "== 1. Khởi động lab chính"
docker compose -f lab/docker-compose.yml -p netpivot up -d
sleep 5

echo "== 2. Baseline trực tiếp (đứng cạnh target)"
docker cp lab/scripts/exp_baseline.py np-agent2:/tmp/exp_baseline.py
docker cp lab/scripts/exp_baseline.py np-agent1:/tmp/exp_baseline.py
docker exec -i np-agent2 python3 /tmp/exp_baseline.py http://172.28.40.60 2097152 > "$OUT/baseline_core.json"
docker exec -i np-agent1 python3 /tmp/exp_baseline.py http://172.28.20.30 > "$OUT/baseline_dmz.json"

echo "== 3. Throughput / độ trễ / 4 tunnel đồng thời / chặn LAN"
docker exec -i np-att python3 /scripts/bench_main.py > "$OUT/bench_main.json"

echo "== 4. Từ chối token sai & certificate pin sai"
PIN=$(docker exec np-c2 sh -c 'cat /certs/server.pem' | openssl x509 -outform DER | sha256sum | cut -d' ' -f1)
docker exec -i -e PIVOT_PIN="$PIN" -e PIVOT_CA=/certs/ca.pem np-att python3 /scripts/exp_reject.py > "$OUT/reject.json"

echo "== 5. Ảnh hưởng RTT (netem) — lab phụ netpivot-bench"
docker compose -f lab/netem-compose.yml -p netpivot-bench up -d
sleep 5
docker exec -i -e BENCH_HOST=172.29.10.10 -e BENCH_TARGET=172.29.40.60 -e BENCH_TLS_NAME=portal.internal \
  nb-att python3 /scripts/bench_netem.py > "$OUT/netem.json"

echo "Xong. Số đo ở $OUT/*.json"

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID = 0 ]] || { echo "sudo bash lr8.sh"; exit 1; }
path=/opt/auction-monitor
install -d -m 700 "$path" "$path/history"
stamp=$(date +%Y%m%d-%H%M%S)
bash monitoring/status.sh | tee "$path/history/$stamp-before.txt"
bash infra/apply.sh staging "${1:-}"
curl -fsS http://127.0.0.1:8002/metrics | grep '^auction_ready '
cp -R monitoring/. "$path/"
cd "$path"
chmod 755 provisioning provisioning/* dashboards
chmod 644 prometheus.yml rules.yml test.yml dashboards/*.json provisioning/*/*.yml
if [[ ! -s .env ]]; then
 (umask 077; python3 -c 'import secrets;print("GF_PASSWORD="+secrets.token_hex(32))' >.env)
fi
docker compose config -q
docker compose run --rm --no-deps -v "$path/test.yml:/etc/prometheus/test.yml:ro" -w /etc/prometheus --entrypoint /bin/promtool prometheus test rules test.yml
docker compose run --rm --no-deps --entrypoint /bin/promtool prometheus check config /etc/prometheus/prometheus.yml
docker compose up -d --force-recreate
python3 check.py
bash status.sh | tee "$path/history/$stamp-after.txt"
echo "LR8 READY"

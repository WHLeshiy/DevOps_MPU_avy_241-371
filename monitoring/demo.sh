#!/bin/bash
set -euo pipefail
export AUCTION_CHECK_PORT=8002
cd "$(dirname "$0")/.."
api=auctions7-staging-api-1
db=auctions7-staging-db-1
url=http://127.0.0.1:8002
image=$(docker inspect -f '{{.Config.Image}}' "$api")
health() { curl --max-time 4 -sS -w ' HTTP %{http_code}\n' "$url/health"; }
case "${1:-}" in
 traffic)
  python3 - <<'PY'
import runpy
r=runpy.run_path("ci/release.py")
r['smoke'](r['request']('/version')['version'],'normal')
PY
  for i in {1..10}; do curl -fsS "$url/api/lots?max_price=5500" -o /dev/null; sleep 1; done
  curl -fsS "$url/metrics" | grep '^auction_bids_total'
  ;;
 db)
  curl -fsS "$url/health"
  echo
  restore() { docker start "$db"; curl --retry 12 --retry-delay 2 --retry-all-errors -fsS "$url/health"; echo; }
  trap restore EXIT
  docker stop "$db"
  health
  docker logs --tail 8 "$api" 2>&1 | grep database_unavailable
  curl -fsS "$url/metrics" | grep '^auction_ready '
  sleep 35
  curl -fsS http://127.0.0.1:9090/api/v1/alerts | python3 -c '
import sys,json
alerts=json.load(sys.stdin)["data"]["alerts"]
print(alerts)
if not any(a["labels"]["alertname"]=="AuctionDatabaseUnavailable" and a["state"]=="firing" for a in alerts):
    raise SystemExit("Expected database alert missing")'
  echo
  ;;
 config)
  if docker run --rm --network none -e DATABASE_URL=invalid "$image" python -c 'from src.config import settings'; then exit 1; fi
  health ;;
 disk)
  docker run --rm --network none --tmpfs /demo:rw,size=8m,mode=1777 "$image" sh -c 'dd if=/dev/zero of=/demo/x bs=1M count=10; df -h /demo'
  health ;;
 restart)
  docker restart "$api"
  curl -fsS --retry 15 --retry-all-errors --retry-delay 2 "$url/health"; echo ;;
 memory)
  name=lr8-oom-$$
  docker create --name "$name" --network none --memory 48m --memory-swap 48m "$image" python -c 'x=bytearray(96*1024*1024)'
  cid=$(docker inspect -f '{{.Id}}' "$name")
  since=$(date +%s)
  docker start "$name"
  docker wait "$name"
  sleep 2
  docker inspect -f 'OOMKilled={{.State.OOMKilled}} Exit={{.State.ExitCode}}' "$name"
  events=$(docker events --since "$since" --until "$(date +%s)" --filter "container=$cid" --filter event=oom --format '{{.Action}}')
  if [[ "$events" == *oom* ]] || [[ "$(docker inspect -f '{{.State.OOMKilled}}' "$name")" == true ]]; then
    echo "OOM confirmed for $cid"
  else
    echo "OOM not confirmed. Inspect kernel log for ${cid:0:12}"
  fi
  docker rm "$name"
  health ;;
 version)
  if python3 -c 'import runpy;runpy.run_path("ci/release.py")["smoke"]("wrong-revision","normal")'; then exit 1; fi
  curl -fsS "$url/version"; echo ;;
 rights)
  docker run --rm --network none "$image" sh -c 'id; touch /app/no-access || echo "Write refused"'
  health ;;
 port)
  docker run --rm --network none "$image" python -c 'import socket;print("connect_ex:",socket.socket().connect_ex(("127.0.0.1",8000)))'
  health ;;
 probe)
  name=lr8-probe-$$
  docker run --name "$name" --network none -d --health-cmd='exit 1' --health-interval=2s --health-retries=1 "$image" sleep 30
  sleep 6
  docker inspect -f '{{.State.Health.Status}}' "$name"
  docker rm -f "$name"
  health ;;
 secret)
  marker="demo-private-$RANDOM"
  curl -sS -o /dev/null -w 'HTTP %{http_code}\n' -H "Authorization: Bearer $marker" -H "X-Request-ID: $marker" -H 'Content-Type: application/json' -d "{\"password\":\"$marker\"}" "$url/api/auth/login?token=$marker"
  logs=$(docker logs --since 30s "$api" 2>&1)
  grep '/api/auth/login' <<<"$logs" >/dev/null
  if grep -Fq "$marker" <<<"$logs"; then echo LEAK; exit 1; fi
  echo 'Request logged, marker absent' ;;
 *) echo 'traffic db config disk restart memory version rights port probe secret'; exit 2 ;;
esac

#!/bin/bash
set -eu
date -Is
docker ps -a --filter name=auctions7-staging --filter name=auction-monitor --format '{{.Names}} {{.Image}} {{.Status}}'
for path in version health; do
 curl -sS --max-time 5 -w ' HTTP %{http_code}\n' "http://127.0.0.1:8000/$path" || echo 'API unreachable'
done
df -h /

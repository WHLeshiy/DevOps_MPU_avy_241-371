#!/bin/sh
set -eu
test -z "$(git status --porcelain)" || { echo 'Use a clean committed checkout'; exit 1; }
export GITHUB_RUN_ID=local-$$
sh ci/dind.sh start
trap 'sh ci/dind.sh stop' EXIT
for stage in policy style tests migrations backup security container build scan; do
  echo "=== $stage ==="
  sh ci/dind.sh "$stage"
done

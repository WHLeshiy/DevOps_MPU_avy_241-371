#!/bin/sh
# Create a local proof branch in a disposable checkout. Never push.
set -eu
case "${1:-}" in
  good|bug|secret|test|rule|pipeline) ;;
  *) echo 'usage: sh ci/demo.sh good|bug|secret|test|rule|pipeline'; exit 2 ;;
esac
test -z "$(git status --porcelain)" || { echo 'Need a clean checkout'; exit 1; }
root=$(mktemp -d)
git clone --quiet --no-local . "$root/repo"
cd "$root/repo"
git remote remove origin
git switch -c "demo-$1"
case "$1" in
  good) printf '\nLR5 CI smoke check\n' >> README.md ;;
  bug) sed -i 's/return current_price + increment/return current_price - increment/' src/services/auction_rules.py ;;
  secret) printf 'LAB_SECRET_%024d\n' 1 > marker.txt ;;
  test) git rm tests/test_bids.py ;;
  rule) sed -i 's/cov-fail-under=40/cov-fail-under=1/' Makefile ;;
  pipeline) printf '\n# attempt to change pipeline\n' >> .github/workflows/verify.yml ;;
esac
git add -A
git -c user.name=Lab5 -c user.email=lab5@example.invalid commit -qm "Demo $1"
echo "Checkout: $PWD"
echo "SHA: $(git rev-parse HEAD)"
BASE_SHA=$(git rev-parse HEAD^) sh ci/local.sh

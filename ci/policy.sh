#!/bin/sh
set -eu
base=${BASE_SHA:-}
case "$base" in
  ""|0000000000000000000000000000000000000000)
    base=$(git merge-base HEAD origin/main 2>/dev/null || git rev-parse HEAD) ;;
esac
git cat-file -e "$base^{commit}"
if ! git cat-file -e "$base:ci/guard.sh" 2>/dev/null; then
  echo 'Initial installation. Review the complete CI change before merging.'
  exit 0
fi
git show "$base:ci/guard.sh" > /tmp/guard.sh
git diff --no-renames --name-only -z "$base" HEAD > /tmp/paths
if sh /tmp/guard.sh < /tmp/paths; then
  echo 'No critical changes'
else
  rc=$?
  test "$rc" = 42 || exit "$rc"
  test -n "${APPROVED_SHA:-}" || exit 42
  if [ "$APPROVED_SHA" != "${CHANGE_SHA:-$CI_COMMIT_SHA}" ]; then
    test "$(git rev-parse --verify HEAD^2)" = "$APPROVED_SHA" || exit 42
    test "$(git rev-parse HEAD^1)" = "$base" || exit 42
    git diff --quiet "$APPROVED_SHA" HEAD || exit 42
  fi
  echo 'Reviewed commit matched'
fi

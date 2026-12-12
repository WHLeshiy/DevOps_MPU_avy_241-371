#!/bin/sh
set -eu
base=${BASE_SHA:-}
case "$base" in
  ""|0000000000000000000000000000000000000000)
    base=$(git merge-base HEAD origin/main) ;;
esac
git cat-file -e "$base^{commit}"
git merge-base --is-ancestor "$base" HEAD
printf 'Acceptance base: %s\n' "$base"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
# Independent review is enforced by the protected main branch.
git show "$base:ci/guard.sh" > "$work/guard.sh"
git diff --no-renames --name-only -z "$base" HEAD > "$work/paths"
if sh "$work/guard.sh" < "$work/paths"; then
  echo 'No critical files changed'
else
  rc=$?
  test "$rc" = 42 || exit "$rc"
  echo 'Critical changes require independent CODEOWNER review before merging'
fi
# Run the accepted baseline checker, except during its first installation.
if git cat-file -e "$base:ci/acceptance.py" 2>/dev/null; then
  git show "$base:ci/acceptance.py" > "$work/acceptance.py"
else
  echo 'First installation: review the new acceptance checker independently'
  cp ci/acceptance.py "$work/acceptance.py"
fi
python3 "$work/acceptance.py" "$base"

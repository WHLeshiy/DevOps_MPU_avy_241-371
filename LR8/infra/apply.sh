#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
profile=${1:-staging}
case "$profile" in staging|development) ;; *) exit 2;; esac
if [[ $EUID != 0 ]]; then echo "Use sudo bash infra/apply.sh"; exit 1; fi
exec 9>/run/lock/auction-lr7.lock
flock -n 9 || exit 1
if ! command -v ansible-playbook >/dev/null; then
 apt-get update
 apt-get install -y ansible-core
fi
umask 077
dir=/etc/auction-vault
install -d -m 700 "$dir"
if [[ ! -s "$dir/key" ]]; then
 [[ ! -e "$dir/staging.yml" && ! -e "$dir/development.yml" ]] || exit 3
 python3 -c 'import secrets;print(secrets.token_hex(32))' >"$dir/key"
fi
export ANSIBLE_VAULT_PASSWORD_FILE="$dir/key"
if [[ ! -e "$dir/$profile.yml" ]]; then
 [[ ! -e "/opt/auctions/$profile/.env" ]] || exit 4
 python3 -c 'import secrets,json;print(json.dumps({k: secrets.token_hex(32) for k in ("admin_pw","db_pw","jwt_key")}))' |
 ansible-vault encrypt --output "$dir/$profile.tmp" -
 mv "$dir/$profile.tmp" "$dir/$profile.yml"
fi
rev=${2:-}
if [[ -z "$rev" ]]; then
 rev=local-$(cd .. && find src alembic alembic.ini requirements.txt infra/Dockerfile -type f ! -name '*.pyc' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -c1-16)
else
 [[ "$rev" =~ ^[a-f0-9]{40}$ ]] || exit 5
fi
umask 022
ansible-playbook -i hosts.yml site.yml -l "$profile" -e "revision=$rev" -e "@$dir/$profile.yml"

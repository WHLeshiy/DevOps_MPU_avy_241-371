#!/bin/sh
set -eu
stage=${1:?stage}
sha=${CI_COMMIT_SHA:?commit}
image=auctions:$sha
id=lr5-${CI_JOB_ID:-$$}
mkdir -p reports
cleanup() {
  if [ "${builder:-}" = yes ]; then docker buildx rm "$id" >/dev/null 2>&1 || :; fi
  docker rm -fv "$id" "$id-db" "$id-api" >/dev/null 2>&1 || :
  docker network rm "$id" >/dev/null 2>&1 || :
}
trap cleanup EXIT
random() { od -An -N32 -tx1 /dev/urandom | tr -d ' \n'; }
export DB_PASSWORD=$(random) SECRET_KEY=$(random) APP_IMAGE=$image
export POSTGRES_PASSWORD=$DB_PASSWORD
export DATABASE_URL="postgresql+psycopg://postgres:$DB_PASSWORD@db/auctions"
export TEST_DATABASE_URL="postgresql+psycopg://postgres:$DB_PASSWORD@db/auctions_test"
export RESTORE_DATABASE_URL="postgresql+psycopg://postgres:$DB_PASSWORD@db/restore_demo"
db() {
  docker network create "$id" >/dev/null
  docker run -d --name "$id-db" --network "$id" --network-alias db -e POSTGRES_PASSWORD -e POSTGRES_DB=auctions postgres:17-alpine
  for i in $(seq 1 60); do
    if docker exec "$id-db" pg_isready -h 127.0.0.1 -U postgres -d auctions >/dev/null; then
      docker exec "$id-db" createdb -U postgres auctions_test
      docker exec "$id-db" createdb -U postgres restore_demo
      return
    fi
    sleep 1
  done
  exit 1
}
check() {
  task=$1
  set --
  if [ "$stage" = style ]; then
    docker context create inner --docker "host=$DOCKER_HOST,ca=$DOCKER_CERT_PATH/ca.pem,cert=$DOCKER_CERT_PATH/cert.pem,key=$DOCKER_CERT_PATH/key.pem"
    unset DOCKER_HOST DOCKER_TLS_VERIFY DOCKER_CERT_PATH
    docker context use inner
    docker buildx create --driver docker-container --use --name "$id"
    builder=yes
    if [ -f .layers/index.json ]; then
      set -- --cache-from type=local,src=.layers
    fi
    set -- "$@" --cache-to type=local,dest=.layers,mode=max
    docker buildx build --load "$@" --target checks -t lr5-checks .
  fi
  docker create --name "$id" --network "$network" -e DATABASE_URL -e TEST_DATABASE_URL -e SECRET_KEY -e RESTORE_DATABASE_URL -e APP_ENV=testing lr5-checks sh -ec "$task"
  rc=0
  docker start -a "$id" || rc=$?
  docker cp "$id:/app/reports/." reports/
  test "$rc" = 0 && test "$(docker inspect -f '{{.State.ExitCode}}' "$id")" = 0 || exit 1
}
case "$stage" in
  style) network=none; check 'make quality' ;;
  tests) db; network=$id; check 'make test' ;;
  migrations) db; network=$id; check 'make migrate current && alembic downgrade base && make migrate' ;;
  backup)
    db; network=$id
    check 'make migrate backup && BACKUP_FILE=$(echo backups/*.dump) RESTORE_CONFIRM=YES make restore'
    docker exec "$id-db" psql -U postgres -d restore_demo -Atc 'SELECT version_num FROM alembic_version' | grep -Fx 004_category_index ;;
  security)
    network=none; check 'make sast'
    docker rm "$id"
    docker create --name "$id" zricethezav/gitleaks:v8.24.3 dir /tmp --config /tmp/ci/gitleaks.toml --redact --report-format json --report-path /leaks.json
    git archive -o source.tar "$sha"
    docker cp - "$id:/tmp" < source.tar
    rc=0; docker start -a "$id" || rc=$?
    docker cp "$id:/leaks.json" reports/gitleaks.json
    test "$rc" = 0 && test "$(docker inspect -f '{{.State.ExitCode}}' "$id")" = 0 || exit 1
    docker rm "$id"
    docker create --name "$id" aquasec/trivy:0.61.1 fs --scanners vuln --severity HIGH,CRITICAL --exit-code 1 --format json -o /deps.json /tmp
    docker cp requirements.txt "$id:/tmp/requirements.txt"
    rc=0; docker start -a "$id" || rc=$?
    docker cp "$id:/deps.json" reports/dependencies.json
    test "$rc" = 0 && test "$(docker inspect -f '{{.State.ExitCode}}' "$id")" = 0 || exit 1 ;;
  container)
    docker compose config -q
    docker build --check . ;;
  build)
    docker build --build-arg REVISION="$sha" -t "$image" .
    docker save -o release.tar "$image" ;;
  scan)
    docker load -i release.tar
    test "$(docker inspect -f '{{.Config.User}}' "$image")" = 10001:10001
    docker create --name "$id" aquasec/trivy:0.61.1 image --input /tmp/release.tar --scanners vuln --severity HIGH,CRITICAL --exit-code 1 --format json -o /image.json
    docker cp release.tar "$id:/tmp/release.tar"
    rc=0; docker start -a "$id" || rc=$?
    docker cp "$id:/image.json" reports/image.json
    test "$rc" = 0 && test "$(docker inspect -f '{{.State.ExitCode}}' "$id")" = 0 || exit 1
    db
    docker run --rm --network "$id" -e SECRET_KEY -e DATABASE_URL "$image" alembic upgrade head
    docker run -d --name "$id-api" --network "$id" -e SECRET_KEY -e DATABASE_URL "$image"
    for i in $(seq 1 60); do
      if test "$(docker inspect -f '{{.State.Health.Status}}' "$id-api")" = healthy; then exit 0; fi
      sleep 2
    done
    exit 1 ;;
  publish)
    test "$GITHUB_REF" = refs/heads/main
    test "$GITHUB_REF_PROTECTED" = true
    test "$GITHUB_EVENT_NAME" = push
    docker load -i release.tar
    target="ghcr.io/$(printf '%s' "${GITHUB_REPOSITORY:?}" | tr '[:upper:]' '[:lower:]'):$sha"
    printf '%s' "${GH_TOKEN:?}" | docker login ghcr.io -u "${GITHUB_ACTOR:?}" --password-stdin
    docker tag "$image" "$target"
    docker push "$target"
    docker logout ghcr.io ;;
  *) exit 2 ;;
esac

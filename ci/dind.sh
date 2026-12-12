#!/bin/sh
set -eu
id=auction-${GITHUB_RUN_ID:-local}-${GITHUB_RUN_ATTEMPT:-1}
case "$1" in
  start)
    mkdir -p reports .layers
    docker run -d --name "$id" --privileged -v "$id-tls:/certs/client" docker:28-dind
    exit ;;
  stop)
    docker rm -fv "$id" >/dev/null
    docker volume rm "$id-tls" >/dev/null
    exit ;;
esac
export CI_COMMIT_SHA=$(git rev-parse HEAD)
set -- "$1"
if [ "$1" = publish ]; then
  set -- "$1" -e GH_TOKEN -e GITHUB_ACTOR -e GITHUB_REPOSITORY -e GITHUB_REF -e GITHUB_REF_PROTECTED -e GITHUB_EVENT_NAME
fi
stage=$1
shift
docker run --rm --network "container:$id" -v "$id-tls:/certs/client:ro" \
  -v "$PWD:/lab" -w /lab -e CI_COMMIT_SHA -e BASE_SHA \
  -e DOCKER_HOST=tcp://localhost:2376 -e DOCKER_TLS_VERIFY=1 -e DOCKER_CERT_PATH=/certs/client \
  "$@" docker:28-cli sh -ec '
  git config --global --add safe.directory /lab
  for i in $(seq 1 60); do
    if docker info >/dev/null 2>&1; then break; fi
    sleep 1
  done
  docker info >/dev/null
  if [ "$1" = policy ]; then
    apk add --no-cache python3 py3-yaml
    sh ci/policy.sh
  else
    sh ci/stage.sh "$1"
  fi
' sh "$stage"

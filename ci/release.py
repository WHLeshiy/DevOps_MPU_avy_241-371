"""Run from a private staging directory on Linux. Python 3.9+."""

import http.client
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def request(path, data=None, token=None):
    port = int(os.environ.get("AUCTION_CHECK_PORT", "8000"))
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    method = "GET" if data is None else "POST"
    expected = 201 if data is not None and path != "/api/auth/login" else 200
    try:
        conn.request(method, path, None if data is None else json.dumps(data), headers)
        response = conn.getresponse()
        print(method, path, response.status)
        require(response.status == expected, f"Expected HTTP {expected} at {path}")
        return json.load(response)
    finally:
        conn.close()


def login(role):
    credentials = {
        "email": f"lr6-{secrets.token_hex(10)}@example.com",
        "password": secrets.token_hex(16),
    }
    request("/api/auth/register", dict(credentials, full_name="LR6 " + role, role=role))
    return request("/api/auth/login", credentials)["access_token"]


def smoke(tag, drill):
    health = request("/health")
    require(
        health["status"] == "ok"
        and health["database"] == "connected"
        and health["environment"] == "staging",
        "Unhealthy staging service",
    )
    # The published LR5 baseline predates /version. Read its embedded revision.
    if tag == "f2d6a4844b42d26740232c34442f1bd3d1aaa692":
        actual = subprocess.check_output(
            [
                "docker",
                "compose",
                "-p",
                "auctions-staging",
                "--env-file",
                "staging.env",
                "-f",
                "compose.yaml",
                "exec",
                "-T",
                "api",
                "printenv",
                "APP_VERSION",
            ],
            env=dict(os.environ, APP_IMAGE="ghcr.io/whleshiy/devops_mpu_avy_241-371:" + tag),
            text=True,
        ).strip()
    else:
        actual = request("/version")["version"]
    print("Running revision:", actual)
    require(actual == tag, "Revision mismatch")
    seller = login("seller")
    buyer = login("buyer")
    lot = request(
        "/api/lots",
        {
            "title": "LR6 " + tag[:12],
            "starting_price": 5000,
            "min_bid_increment": 500,
            "duration_hours": 1,
        },
        seller,
    )
    path = f"/api/lots/{lot['id']}"
    bid = request(path + "/bids", {"amount": 5499 if drill == "bid" else 5500}, buyer)
    require(bid["lot_id"] == lot["id"] and bid["amount"] == 5500, "Wrong bid")
    require(request(path)["current_price"] == 5500, "Price not persisted")


def deploy(tag, drill):
    history = Path("accepted.log")
    candidate = Path("candidate.sha")
    accepted = history.read_text().splitlines() if history.exists() else []
    if accepted:
        print("Last accepted:", accepted[-1])
    if drill == "rollback":
        require(accepted, "No accepted release yet")
        current = candidate.read_text().strip() if candidate.exists() else accepted[-1]
        tag = next((sha for sha in reversed(accepted) if sha != current), "")
        require(tag, "No different accepted release. Use normal with an explicit SHA.")
        print("Rollback to:", tag)
        drill = "normal"
    require(re.fullmatch("[0-9a-f]{40}", tag), "Expected full SHA")
    require(drill in {"normal", "health", "bid", "missing", "registry"}, "Unknown drill")
    image = "ghcr.io/whleshiy/devops_mpu_avy_241-371:" + tag
    if drill == "registry":
        image = "registry.invalid/auctions:" + tag
    print("Candidate:", image, "mode:", drill)
    env = dict(os.environ, APP_IMAGE=image, API_PORT="8000")
    if drill == "missing":
        env["SECRET_KEY"] = ""
    compose = [
        "docker",
        "compose",
        "-p",
        "auctions-staging",
        "--env-file",
        "staging.env",
        "-f",
        "compose.yaml",
    ]
    if drill == "health":
        check = {"test": ["CMD", "python", "-c", "exit(1)"], "interval": "2s", "retries": 2}
        Path("exercise.json").write_text(json.dumps({"services": {"api": {"healthcheck": check}}}))
        compose.extend(["-f", "exercise.json"])

    def run(*args):
        subprocess.run([*compose, *args], env=env, check=True)

    run("config", "--quiet")
    subprocess.run(["docker", "pull", image], check=True)
    run("up", "-d", "--wait", "--wait-timeout", "100", "db")
    run("run", "--rm", "--no-deps", "-T", "migrate")
    candidate.write_text(tag)
    run(
        "up",
        "-d",
        "--no-deps",
        "--force-recreate",
        "--pull",
        "never",
        "--wait",
        "--wait-timeout",
        "100",
        "api",
    )
    run("ps")
    smoke(tag, drill)
    require(drill == "normal", "Exercise cannot be accepted")
    with history.open("a") as stream:
        print(tag, file=stream)
    print("ACCEPTED", tag)


if __name__ == "__main__":
    import fcntl

    os.umask(0o077)
    with Path(".deploy.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if sys.argv[1:] == ["init"]:
            with Path("staging.env").open("x") as config:
                print("DB_PASSWORD=" + secrets.token_hex(24), file=config)
                print("SECRET_KEY=" + secrets.token_hex(32), file=config)
        elif sys.argv[1:] == ["rollback"]:
            deploy("", "rollback")
        else:
            deploy(*sys.argv[1:])

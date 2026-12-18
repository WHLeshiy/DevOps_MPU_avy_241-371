"""Check selected mandatory acceptance invariants against the base commit."""
import ast
import re
import subprocess
import sys
from pathlib import Path

import yaml


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def names(source):
    return {
        node.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name.startswith("test_")
    }


base = sys.argv[1]
errors = []
for filename in git("ls-tree", "-r", "--name-only", base, "tests").splitlines():
    if not filename.endswith(".py"):
        continue
    old = names(git("show", f"{base}:{filename}"))
    path = Path(filename)
    new = names(path.read_text()) if path.is_file() else set()
    if old - new:
        errors.append(f"Removed tests in {filename}: {sorted(old - new)}")

makefile = Path("Makefile").read_text()
recipe = re.search(r"(?m)^test:\n((?:\t[^\n]*\n)+)", makefile)
expected = [
    "@mkdir -p reports",
    "$(PYTHON) -m pytest tests/ -v --strict-markers "
    "--junitxml=reports/junit.xml --cov=src --cov-report=term-missing "
    "--cov-report=xml:reports/coverage.xml --cov-fail-under=40",
]
if not recipe or [x.strip() for x in recipe[1].splitlines()] != expected:
    errors.append("Mandatory test recipe or coverage gate changed")
verify = re.search(r"(?m)^verify:[ \t]*([^\n]*)", makefile)
if not verify or not {"quality", "sast", "test"}.issubset(verify[1].split()):
    errors.append("Make verify is missing mandatory checks")

workflow = yaml.safe_load(Path(".github/workflows/verify.yml").read_text())
triggers = workflow.get("on", workflow.get(True, {}))
if not isinstance(triggers, dict) or not {"push", "pull_request"}.issubset(triggers):
    errors.append("CI must run on push and pull_request")
else:
    if triggers["push"] is not None or triggers["pull_request"] is not None:
        errors.append("Mandatory push and pull_request triggers must remain unfiltered")
jobs = workflow["jobs"]
verification = jobs["verify"]
publication = jobs["publish"]
if verification.get("name") != "DinD verification":
    errors.append("Required job name changed")
if "if" in verification or "continue-on-error" in verification:
    errors.append("Verification must be mandatory")
steps = verification["steps"]
positions = []
for stage in ("policy", "style", "tests", "migrations", "backup", "security",
              "container", "build", "scan"):
    matches = [(i, s) for i, s in enumerate(steps) if s.get("name") == stage]
    if len(matches) != 1:
        errors.append(f"Missing or duplicate stage: {stage}")
        continue
    index, step = matches[0]
    positions.append(index)
    if step.get("run") != f"sh ci/dind.sh {stage}":
        errors.append(f"Mandatory command changed: {stage}")
    if "if" in step or "continue-on-error" in step:
        errors.append(f"Stage must not be optional: {stage}")
if positions != sorted(positions):
    errors.append("Mandatory stage order changed")
condition = ("github.event_name == 'push' && github.ref == 'refs/heads/main' && "
             "github.ref_protected && vars.ENABLE_GHCR == 'true'")
if publication.get("needs") != "verify" or publication.get("if") != condition:
    errors.append("Publication must depend on verification and protected main")
if "continue-on-error" in publication:
    errors.append("Publication must not ignore errors")
if errors:
    for error in errors:
        print(f"POLICY_ERROR: {error}")
    sys.exit(1)
print("Acceptance policy passed")

#!/usr/bin/env sh
set -eu

repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

python3 - "$repo_root" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

repo_root = Path(sys.argv[1])
workflow_fixtures = (
    (
        "Difyflow/minimal-chapter-fetch.workflow.yml",
        "backend/tests/fixtures/dify/chapter_fetch_success.json",
    ),
    (
        "Difyflow/l1-route-index.workflow.yml",
        "backend/tests/fixtures/dify/l1_route_success.json",
    ),
    (
        "Difyflow/l2-fact-index.workflow.yml",
        "backend/tests/fixtures/dify/l2_fact_success.json",
    ),
)

for workflow_path, fixture_path in workflow_fixtures:
    workflow_digest = hashlib.sha256(
        (repo_root / workflow_path).read_bytes()
    ).hexdigest()
    fixture = json.loads((repo_root / fixture_path).read_text(encoding="utf-8"))

    if fixture["source_workflow"] != workflow_path:
        raise SystemExit(
            f"Fixture source mismatch: {fixture_path} does not reference {workflow_path}"
        )
    if fixture["source_workflow_sha256"] != workflow_digest:
        raise SystemExit(
            f"Fixture digest mismatch: {fixture_path} does not match {workflow_path}"
        )

print("Verified 3 Dify workflow fixture digests")
PY

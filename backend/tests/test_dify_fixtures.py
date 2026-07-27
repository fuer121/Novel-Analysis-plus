import json
import re
from pathlib import Path

import pytest

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "dify"
FIXTURE_FILES = (
    "chapter_fetch_success.json",
    "l1_route_success.json",
    "l2_fact_success.json",
    "invalid_result_text.json",
)
ALLOWED_WORKFLOWS = {
    "Difyflow/minimal-chapter-fetch.workflow.yml": (
        "chapter_fetch",
        "68bcb0ac2f2e469a25caa385c0c83bcba50a7c9c18f80554ee8070c24c76fb8d",
    ),
    "Difyflow/l1-route-index.workflow.yml": (
        "l1_route",
        "ebd3d3b403e9dd10bc6f5f0a2a16e94c7cfe94dc5c83ed766b34ba9f00190bf9",
    ),
    "Difyflow/l2-fact-index.workflow.yml": (
        "core_fact_extract",
        "b8003c60302c80d017eb00eac16ed18b0d4dba6df6073c6eb1735a2139ae4894",
    ),
}
INPUT_TYPES = {
    "chapter_fetch": {
        "book_id": int,
        "start_chapter": int,
        "end_chapter": int,
    },
    "l1_route": {
        "book_id": str,
        "chapter_index": int,
        "chapter_title": str,
        "chapter_content": str,
        "index_prompt": str,
    },
    "core_fact_extract": {
        "book_id": str,
        "index_group_key": str,
        "chapter_index": int,
        "chapter_title": str,
        "chapter_content": str,
        "l1_route_json": str,
        "index_prompt": str,
        "known_subjects_json": str,
    },
}


def load_fixture(filename: str) -> dict:
    return json.loads((FIXTURE_DIR / filename).read_text())


@pytest.mark.parametrize("filename", FIXTURE_FILES)
def test_fixture_has_versioned_top_level_contract(filename: str) -> None:
    fixture = load_fixture(filename)

    assert set(fixture) == {
        "fixture_schema_version",
        "workflow_role",
        "source_workflow",
        "source_workflow_sha256",
        "inputs",
        "outputs",
        "expected",
    }
    assert fixture["fixture_schema_version"] == "dify-workflow-output-fixture-v1"
    assert set(fixture["outputs"]) == {"result"}
    assert isinstance(fixture["outputs"]["result"], str)
    assert fixture["expected"]["result_parse_status"] in {"parsed", "invalid_json"}


@pytest.mark.parametrize("filename", FIXTURE_FILES)
def test_fixture_source_and_input_types_match_allowed_workflow(filename: str) -> None:
    fixture = load_fixture(filename)
    workflow = fixture["source_workflow"]

    assert workflow in ALLOWED_WORKFLOWS
    expected_role, expected_digest = ALLOWED_WORKFLOWS[workflow]
    assert fixture["workflow_role"] == expected_role
    assert fixture["source_workflow_sha256"] == expected_digest
    assert re.fullmatch(r"[0-9a-f]{64}", fixture["source_workflow_sha256"])
    assert fixture["inputs"].keys() == INPUT_TYPES[expected_role].keys()
    assert all(
        type(fixture["inputs"][name]) is expected_type
        for name, expected_type in INPUT_TYPES[expected_role].items()
    )


@pytest.mark.parametrize(
    "filename",
    (
        "chapter_fetch_success.json",
        "l1_route_success.json",
        "l2_fact_success.json",
    ),
)
def test_success_fixture_result_is_json(filename: str) -> None:
    fixture = load_fixture(filename)

    assert fixture["expected"]["result_parse_status"] == "parsed"
    assert json.loads(fixture["outputs"]["result"]) is not None


def test_invalid_fixture_preserves_unparseable_result_text() -> None:
    fixture = load_fixture("invalid_result_text.json")

    assert fixture["expected"]["result_parse_status"] == "invalid_json"
    with pytest.raises(json.JSONDecodeError):
        json.loads(fixture["outputs"]["result"])


def test_l2_evidence_is_verbatim_chapter_content() -> None:
    fixture = load_fixture("l2_fact_success.json")
    result = json.loads(fixture["outputs"]["result"])
    chapter_content = fixture["inputs"]["chapter_content"]

    assert result["facts"]
    assert all(
        evidence in chapter_content
        for fact in result["facts"]
        for evidence in fact["evidence"]
    )

import inspect
import json
import re
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_SPECS = {
    "l1_route": {
        "path": REPO_ROOT / "Difyflow" / "novel-kb-l1-route-v1.workflow.yml",
        "online_export_path": (
            REPO_ROOT / "Difyflow" / "工作流" / "小说知识库 L1 章节路由 v1.yml"
        ),
        "inputs": {
            "book_id": True,
            "chapter_index": True,
            "chapter_title": False,
            "chapter_content": True,
            "index_prompt": True,
        },
        "empty_result_fields": (
            "mentions",
            "base_subjects",
            "specialized_route_signals",
        ),
    },
    "core_fact_extract": {
        "path": REPO_ROOT / "Difyflow" / "novel-kb-l2-core-fact-v1.workflow.yml",
        "online_export_path": (
            REPO_ROOT / "Difyflow" / "工作流" / "小说知识库 L2 核心事实 v1.yml"
        ),
        "inputs": {
            "book_id": True,
            "index_group_key": True,
            "chapter_index": True,
            "chapter_title": False,
            "chapter_content": True,
            "l1_route_json": False,
            "index_prompt": True,
            "known_subjects_json": False,
        },
        "empty_result_fields": ("facts",),
    },
}


def load_workflow(role: str) -> tuple[dict, str]:
    raw = WORKFLOW_SPECS[role]["path"].read_text()
    parsed = yaml.safe_load(raw)
    assert isinstance(parsed, dict)
    return parsed, raw


def load_online_export(role: str) -> tuple[dict, str]:
    raw = WORKFLOW_SPECS[role]["online_export_path"].read_text()
    parsed = yaml.safe_load(raw)
    assert isinstance(parsed, dict)
    return parsed, raw


def normalize_online_export(workflow: dict) -> dict:
    normalized = deepcopy(workflow)
    normalized["app"].pop("icon", None)
    for node in normalized["workflow"]["graph"]["nodes"]:
        node.pop("height", None)
        node.pop("width", None)
    return normalized


def nodes_by_type(workflow: dict) -> dict[str, dict]:
    nodes = workflow["workflow"]["graph"]["nodes"]
    return {node["data"]["type"]: node for node in nodes}


def prompt_text(workflow: dict) -> str:
    llm = nodes_by_type(workflow)["llm"]
    return "\n".join(item["text"] for item in llm["data"]["prompt_template"])


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_workflow_exists_and_uses_safe_yaml(role: str) -> None:
    workflow, _ = load_workflow(role)

    assert workflow["kind"] == "app"
    assert workflow["version"] == "0.5.0"


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_workflow_metadata_and_deepseek_dependency_are_explicit(role: str) -> None:
    workflow, _ = load_workflow(role)

    assert workflow["app"]["mode"] == "workflow"
    assert workflow["app"]["name"].strip()
    assert workflow["app"]["description"].strip()
    assert role in workflow["app"]["description"]
    assert "v1" in workflow["app"]["description"]
    assert workflow["workflow"]["environment_variables"] == []

    dependencies = workflow["dependencies"]
    assert len(dependencies) == 1
    assert dependencies[0]["type"] == "marketplace"
    identifier = dependencies[0]["value"]["marketplace_plugin_unique_identifier"]
    assert identifier.startswith("langgenius/deepseek:")


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_start_inputs_match_role_contract_and_required_semantics(role: str) -> None:
    workflow, _ = load_workflow(role)
    start = nodes_by_type(workflow)["start"]
    variables = start["data"]["variables"]

    assert [variable["variable"] for variable in variables] == list(
        WORKFLOW_SPECS[role]["inputs"]
    )
    assert {
        variable["variable"]: variable["required"] for variable in variables
    } == WORKFLOW_SPECS[role]["inputs"]


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_workflow_has_single_string_result_output(role: str) -> None:
    workflow, _ = load_workflow(role)
    nodes = nodes_by_type(workflow)
    code = nodes["code"]
    end = nodes["end"]

    assert code["data"]["outputs"] == {"result": {"children": None, "type": "string"}}
    assert end["data"]["outputs"] == [
        {
            "value_selector": [code["id"], "result"],
            "value_type": "string",
            "variable": "result",
        }
    ]


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_code_node_receives_chapter_content_for_evidence_validation(role: str) -> None:
    workflow, _ = load_workflow(role)
    code = nodes_by_type(workflow)["code"]
    variables = {
        variable["variable"]: variable["value_selector"]
        for variable in code["data"]["variables"]
    }
    start = nodes_by_type(workflow)["start"]

    assert variables["chapter_content"] == [start["id"], "chapter_content"]


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_edges_reference_existing_nodes_and_start_reaches_end(role: str) -> None:
    workflow, _ = load_workflow(role)
    graph = workflow["workflow"]["graph"]
    node_ids = {node["id"] for node in graph["nodes"]}
    nodes = nodes_by_type(workflow)
    adjacency = {node_id: set() for node_id in node_ids}

    assert set(nodes) == {"start", "llm", "code", "end"}
    for edge in graph["edges"]:
        assert edge["source"] in node_ids
        assert edge["target"] in node_ids
        adjacency[edge["source"]].add(edge["target"])

    visited = {nodes["start"]["id"]}
    pending = [nodes["start"]["id"]]
    while pending:
        source = pending.pop()
        for target in adjacency[source] - visited:
            visited.add(target)
            pending.append(target)

    assert nodes["end"]["id"] in visited


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_prompt_enforces_common_evidence_and_identity_boundaries(role: str) -> None:
    workflow, _ = load_workflow(role)
    prompt = prompt_text(workflow)

    assert "只基于当前章节原文" in prompt
    assert "不得凭空补全" in prompt
    assert "逐字证据" in prompt
    assert "不得永久绑定" in prompt
    assert "自动归并规范主体" in prompt
    assert "应用层" in prompt
    assert "保持独立" in prompt
    assert "歧义" in prompt


def test_l1_prompt_keeps_base_extraction_independent_from_routing() -> None:
    workflow, _ = load_workflow("l1_route")
    prompt = prompt_text(workflow)

    for subject_type in ("人物", "物品", "势力", "地点", "事件"):
        assert subject_type in prompt
    assert "专项路由信号" in prompt
    assert "只决定专项索引是否运行" in prompt
    assert "不得阻断基础事实抽取" in prompt
    assert "章节称谓" in prompt


def test_l2_prompt_defines_evidenced_model_claims_not_formal_facts() -> None:
    workflow, _ = load_workflow("core_fact_extract")
    prompt = prompt_text(workflow)

    for field in (
        "章节称谓",
        "主体类型",
        "事实类型",
        "结构化内容",
        "关联称谓",
        "置信状态",
    ):
        assert field in prompt
    assert "每条事实" in prompt
    assert "至少一个章节原文逐字证据" in prompt
    assert "known_subjects_json" in prompt
    assert "有界候选" in prompt
    assert "不得强制主体归并" in prompt
    assert "模型声明" in prompt
    assert "不是正式事实" in prompt


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_code_node_returns_legal_empty_json_for_invalid_model_output(role: str) -> None:
    workflow, _ = load_workflow(role)
    code = nodes_by_type(workflow)["code"]["data"]["code"]
    namespace: dict = {}
    exec(code, namespace)
    main = namespace["main"]
    values = {
        "text": "not valid json",
        "book_id": "book-fixture",
        "chapter_index": 7,
        "chapter_title": "fixture chapter",
        "chapter_content": "原文逐字证据",
    }
    kwargs = {
        name: values[name]
        for name in inspect.signature(main).parameters
        if name in values
    }

    result = main(**kwargs)
    parsed = json.loads(result["result"])

    assert parsed["status"] == "invalid_model_output"
    assert parsed["workflow_role"] == role
    assert parsed["chapter"] == {
        "book_id": "book-fixture",
        "chapter_index": 7,
        "chapter_title": "fixture chapter",
    }
    for field in WORKFLOW_SPECS[role]["empty_result_fields"]:
        assert parsed[field] == []
    assert "not valid json" not in result["result"]


INVALID_STRUCTURED_OUTPUTS = {
    "l1_route": (
        {
            "mentions": [{}],
            "base_subjects": [],
            "specialized_route_signals": [],
        },
        {
            "mentions": [
                {
                    "mention": "白衣男子",
                    "subject_type": "人物",
                    "confidence_status": "supported",
                    "evidence": [],
                }
            ],
            "base_subjects": [],
            "specialized_route_signals": [],
        },
        {
            "mentions": [],
            "base_subjects": [],
            "specialized_route_signals": [
                {
                    "index_group_key": "battle",
                    "should_run": "yes",
                    "reason": "发生战斗",
                    "evidence": ["发生战斗"],
                }
            ],
        },
        {
            "mentions": [],
            "base_subjects": [
                {
                    "mention": "绿色剑芒",
                    "subject_type": "物品",
                    "evidence": [""],
                }
            ],
            "specialized_route_signals": [],
        },
    ),
    "core_fact_extract": (
        {"facts": [{}]},
        {
            "facts": [
                {
                    "mention": "白衣男子",
                    "subject_type": "人物",
                    "fact_type": "action",
                    "structured_content": {"summary": "出剑", "attributes": {}},
                    "related_mentions": [],
                    "confidence_status": "supported",
                    "evidence": [],
                }
            ]
        },
        {
            "facts": [
                {
                    "mention": "白衣男子",
                    "subject_type": "人物",
                    "fact_type": "action",
                    "structured_content": "出剑",
                    "related_mentions": [],
                    "confidence_status": "supported",
                    "evidence": [{"quote": "白衣男子出剑"}],
                }
            ]
        },
        {
            "facts": [
                {
                    "mention": "白衣男子",
                    "subject_type": "人物",
                    "fact_type": "action",
                    "structured_content": {"summary": "出剑", "attributes": {}},
                    "related_mentions": [],
                    "confidence_status": "supported",
                    "evidence": [{"quote": ""}],
                }
            ]
        },
    ),
}


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_code_node_rejects_structurally_invalid_model_output(role: str) -> None:
    workflow, _ = load_workflow(role)
    code = nodes_by_type(workflow)["code"]["data"]["code"]
    namespace: dict = {}
    exec(code, namespace)
    main = namespace["main"]

    for payload in INVALID_STRUCTURED_OUTPUTS[role]:
        values = {
            "text": json.dumps(payload, ensure_ascii=False),
            "book_id": "book-fixture",
            "chapter_index": 7,
            "chapter_title": "fixture chapter",
            "chapter_content": "白衣男子出剑，绿色剑芒划过，发生战斗",
        }
        kwargs = {
            name: values[name]
            for name in inspect.signature(main).parameters
            if name in values
        }

        parsed = json.loads(main(**kwargs)["result"])

        assert parsed["status"] == "invalid_model_output"
        for field in WORKFLOW_SPECS[role]["empty_result_fields"]:
            assert parsed[field] == []


UNLOCATED_EVIDENCE_OUTPUTS = {
    "l1_route": {
        "mentions": [
            {
                "mention": "白衣男子",
                "subject_type": "人物",
                "confidence_status": "supported",
                "evidence": ["白衣男子挥剑"],
            }
        ],
        "base_subjects": [],
        "specialized_route_signals": [],
    },
    "core_fact_extract": {
        "facts": [
            {
                "mention": "白衣男子",
                "subject_type": "人物",
                "fact_type": "action",
                "structured_content": {"summary": "出剑", "attributes": {}},
                "related_mentions": [],
                "confidence_status": "supported",
                "evidence": [{"quote": "白衣男子挥剑"}],
            }
        ]
    },
}


MIXED_EVIDENCE_OUTPUTS = {
    "l1_route": {
        "mentions": [
            {
                "mention": "白衣男子",
                "subject_type": "人物",
                "confidence_status": "supported",
                "evidence": ["白衣男子出剑"],
            }
        ],
        "base_subjects": [
            {
                "mention": "绿色剑芒",
                "subject_type": "物品",
                "evidence": ["绿色剑芒"],
            }
        ],
        "specialized_route_signals": [
            {
                "index_group_key": "battle",
                "should_run": True,
                "reason": "发生战斗",
                "evidence": ["白衣男子挥剑"],
            }
        ],
    },
    "core_fact_extract": {
        "facts": [
            {
                "mention": "白衣男子",
                "subject_type": "人物",
                "fact_type": "action",
                "structured_content": {"summary": "出剑", "attributes": {}},
                "related_mentions": [],
                "confidence_status": "supported",
                "evidence": [
                    {"quote": "白衣男子出剑"},
                    {"quote": "白衣男子挥剑"},
                ],
            }
        ]
    },
}


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_code_node_rejects_evidence_not_in_chapter_content(role: str) -> None:
    workflow, _ = load_workflow(role)
    code = nodes_by_type(workflow)["code"]["data"]["code"]
    namespace: dict = {}
    exec(code, namespace)
    main = namespace["main"]
    values = {
        "text": json.dumps(UNLOCATED_EVIDENCE_OUTPUTS[role], ensure_ascii=False),
        "book_id": "book-fixture",
        "chapter_index": 7,
        "chapter_title": "fixture chapter",
        "chapter_content": "白衣男子出剑",
    }
    kwargs = {
        name: values[name]
        for name in inspect.signature(main).parameters
        if name in values
    }

    parsed = json.loads(main(**kwargs)["result"])

    assert parsed["status"] == "invalid_model_output"
    for field in WORKFLOW_SPECS[role]["empty_result_fields"]:
        assert parsed[field] == []


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_code_node_rejects_entire_result_when_any_evidence_is_unlocated(
    role: str,
) -> None:
    workflow, _ = load_workflow(role)
    code = nodes_by_type(workflow)["code"]["data"]["code"]
    namespace: dict = {}
    exec(code, namespace)
    main = namespace["main"]
    values = {
        "text": json.dumps(MIXED_EVIDENCE_OUTPUTS[role], ensure_ascii=False),
        "book_id": "book-fixture",
        "chapter_index": 7,
        "chapter_title": "fixture chapter",
        "chapter_content": "白衣男子出剑，绿色剑芒划过",
    }
    kwargs = {
        name: values[name]
        for name in inspect.signature(main).parameters
        if name in values
    }

    parsed = json.loads(main(**kwargs)["result"])

    assert parsed["status"] == "invalid_model_output"
    for field in WORKFLOW_SPECS[role]["empty_result_fields"]:
        assert parsed[field] == []


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_code_node_accepts_evidence_in_chapter_content(role: str) -> None:
    workflow, _ = load_workflow(role)
    code = nodes_by_type(workflow)["code"]["data"]["code"]
    namespace: dict = {}
    exec(code, namespace)
    main = namespace["main"]
    payload = deepcopy(UNLOCATED_EVIDENCE_OUTPUTS[role])
    if role == "l1_route":
        payload["mentions"][0]["evidence"] = ["白衣男子出剑"]
    else:
        payload["facts"][0]["evidence"] = [{"quote": "白衣男子出剑"}]
    values = {
        "text": json.dumps(payload, ensure_ascii=False),
        "book_id": "book-fixture",
        "chapter_index": 7,
        "chapter_title": "fixture chapter",
        "chapter_content": "白衣男子出剑",
    }
    kwargs = {
        name: values[name]
        for name in inspect.signature(main).parameters
        if name in values
    }

    parsed = json.loads(main(**kwargs)["result"])

    assert parsed["status"] == "ok"


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_workflow_contains_no_credentials_urls_or_local_paths(role: str) -> None:
    _, raw = load_workflow(role)

    forbidden_literals = (
        "http://",
        "https://",
        "api_key",
        "authorization",
        "bearer",
        "dify-key.md",
        "/users/",
    )
    lowered = raw.lower()
    assert all(literal not in lowered for literal in forbidden_literals)
    assert re.search(r"\bapp-[a-z0-9_-]{8,}", lowered) is None


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_online_export_matches_local_workflow_semantics(role: str) -> None:
    local, _ = load_workflow(role)
    online, _ = load_online_export(role)

    assert normalize_online_export(online) == normalize_online_export(local)


@pytest.mark.parametrize("role", WORKFLOW_SPECS)
def test_online_export_contains_no_credentials_urls_or_local_paths(role: str) -> None:
    _, raw = load_online_export(role)

    forbidden_literals = (
        "http://",
        "https://",
        "api_key",
        "authorization",
        "bearer",
        "dify-key.md",
        "/users/",
    )
    lowered = raw.lower()
    assert all(literal not in lowered for literal in forbidden_literals)
    assert re.search(r"\bapp-[a-z0-9_-]{8,}", lowered) is None

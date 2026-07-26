import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.diagnostics import ProbeResult
from app.main import create_app


def test_live_endpoint_reports_api_is_alive() -> None:
    client = TestClient(
        create_app(
            settings=Settings(database_url="postgresql://example"),
            database_probe=lambda _: ProbeResult.healthy(),
        )
    )

    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"service": "api", "status": "healthy"}


def test_ready_endpoint_exposes_distinct_component_statuses_without_dify_config() -> (
    None
):
    client = TestClient(
        create_app(
            settings=Settings(database_url="postgresql://example"),
            database_probe=lambda _: ProbeResult.healthy(),
        )
    )

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "api": {"status": "healthy"},
        "database": {"status": "healthy"},
        "worker": {"status": "healthy"},
        "dify": {
            "status": "waiting_configuration",
            "task_status": "waiting_network",
        },
    }


@pytest.mark.parametrize(
    ("dify_base_url", "dify_api_key"),
    [
        ("https://dify.internal.example", ""),
        ("", "secret-value"),
    ],
)
def test_partial_dify_configuration_still_waits_for_configuration(
    dify_base_url: str,
    dify_api_key: str,
) -> None:
    settings = Settings(
        database_url="postgresql://example",
        dify_base_url=dify_base_url,
        dify_api_key=dify_api_key,
    )
    client = TestClient(
        create_app(
            settings=settings,
            database_probe=lambda _: ProbeResult.healthy(),
        )
    )

    response = client.get("/health/ready")

    assert response.json()["dify"] == {
        "status": "waiting_configuration",
        "task_status": "waiting_network",
    }


def test_ready_endpoint_returns_503_when_database_is_unavailable() -> None:
    client = TestClient(
        create_app(
            settings=Settings(database_url="postgresql://example"),
            database_probe=lambda _: ProbeResult.unavailable(),
        )
    )

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["database"] == {"status": "unavailable"}
    assert response.json()["worker"] == {"status": "healthy"}


def test_dify_network_failure_maps_to_waiting_network() -> None:
    settings = Settings(
        database_url="postgresql://example",
        dify_base_url="https://dify.internal.example",
        dify_api_key="secret-value",
    )
    client = TestClient(
        create_app(
            settings=settings,
            database_probe=lambda _: ProbeResult.healthy(),
            dify_probe=lambda _: ProbeResult.waiting_network(),
        )
    )

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["dify"] == {
        "status": "waiting_network",
        "task_status": "waiting_network",
    }


def test_diagnostic_response_never_contains_dify_secret() -> None:
    secret = "do-not-leak-this-dify-key"
    settings = Settings(
        database_url="postgresql://example",
        dify_base_url="https://dify.internal.example",
        dify_api_key=secret,
    )
    client = TestClient(
        create_app(
            settings=settings,
            database_probe=lambda _: ProbeResult.healthy(),
            dify_probe=lambda _: ProbeResult.waiting_network(),
        )
    )

    response = client.get("/health/ready")

    assert secret not in response.text
    assert "dify.internal.example" not in response.text

from app.config import Settings
from app.worker import run_preflight


def test_worker_preflight_is_safe_without_dify_configuration() -> None:
    result = run_preflight(Settings(database_url="postgresql://example"))

    assert result.exit_code == 0
    assert result.status == "waiting_configuration"
    assert result.task_status == "waiting_network"

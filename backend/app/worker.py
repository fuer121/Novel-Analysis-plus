import argparse
import json
import time
from dataclasses import asdict, dataclass
from typing import Literal

from app.config import Settings, get_settings
from app.diagnostics import DifyProbe, probe_dify_network


@dataclass(frozen=True)
class PreflightResult:
    exit_code: int
    status: Literal[
        "healthy",
        "unavailable",
        "waiting_configuration",
        "waiting_network",
    ]
    task_status: Literal["waiting_network"] | None


def run_preflight(
    settings: Settings,
    dify_probe: DifyProbe = probe_dify_network,
) -> PreflightResult:
    if not settings.database_url:
        return PreflightResult(
            exit_code=1,
            status="unavailable",
            task_status=None,
        )
    if not settings.dify_is_configured:
        return PreflightResult(
            exit_code=0,
            status="waiting_configuration",
            task_status="waiting_network",
        )

    probe = dify_probe(settings)
    task_status = "waiting_network" if probe.status == "waiting_network" else None
    return PreflightResult(
        exit_code=0 if probe.status != "unavailable" else 1,
        status=probe.status,
        task_status=task_status,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Worker 环境预检")
    parser.add_argument(
        "--check",
        action="store_true",
        help="执行一次预检后退出",
    )
    args = parser.parse_args()
    settings = get_settings()
    result = run_preflight(settings)
    print(json.dumps(asdict(result), ensure_ascii=False), flush=True)

    if args.check or result.exit_code != 0:
        return result.exit_code

    while True:
        time.sleep(settings.worker_poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import httpx
import psycopg

from app.config import Settings

ComponentState = Literal[
    "healthy",
    "unavailable",
    "waiting_configuration",
    "waiting_network",
]


@dataclass(frozen=True)
class ProbeResult:
    status: ComponentState

    @classmethod
    def healthy(cls) -> "ProbeResult":
        return cls(status="healthy")

    @classmethod
    def unavailable(cls) -> "ProbeResult":
        return cls(status="unavailable")

    @classmethod
    def waiting_network(cls) -> "ProbeResult":
        return cls(status="waiting_network")


DatabaseProbe = Callable[[Settings], ProbeResult]
DifyProbe = Callable[[Settings], ProbeResult]


def probe_database(settings: Settings) -> ProbeResult:
    if not settings.database_url:
        return ProbeResult.unavailable()

    try:
        with psycopg.connect(
            settings.database_url,
            connect_timeout=max(1, int(settings.diagnostic_timeout_seconds)),
        ) as connection:
            connection.execute("SELECT 1")
    except psycopg.Error:
        return ProbeResult.unavailable()

    return ProbeResult.healthy()


def probe_dify_network(settings: Settings) -> ProbeResult:
    if not settings.dify_is_configured:
        return ProbeResult(status="waiting_configuration")

    try:
        response = httpx.get(
            settings.dify_base_url,
            headers={
                "Authorization": (f"Bearer {settings.dify_api_key.get_secret_value()}")
            },
            timeout=settings.diagnostic_timeout_seconds,
            follow_redirects=True,
        )
    except httpx.RequestError:
        return ProbeResult.waiting_network()

    if response.status_code >= 500:
        return ProbeResult.unavailable()
    return ProbeResult.healthy()


def worker_environment_status(settings: Settings) -> ProbeResult:
    if not settings.database_url:
        return ProbeResult(status="waiting_configuration")
    return ProbeResult.healthy()

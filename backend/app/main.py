from typing import Literal

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.config import Settings, get_settings
from app.diagnostics import (
    ComponentState,
    DatabaseProbe,
    DifyProbe,
    probe_database,
    probe_dify_network,
    worker_environment_status,
)


class LiveResponse(BaseModel):
    service: Literal["api"] = "api"
    status: Literal["healthy"] = "healthy"


class ComponentResponse(BaseModel):
    status: ComponentState


class DifyResponse(ComponentResponse):
    task_status: Literal["waiting_network"] | None = None


class ReadyResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    api: ComponentResponse
    database: ComponentResponse
    worker: ComponentResponse
    dify: DifyResponse


def create_app(
    settings: Settings | None = None,
    database_probe: DatabaseProbe = probe_database,
    dify_probe: DifyProbe = probe_dify_network,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    application = FastAPI(title="小说知识库 Plus API", version="0.1.0")

    @application.get("/health/live", response_model=LiveResponse)
    def live() -> LiveResponse:
        return LiveResponse()

    @application.get("/health/ready", response_model=ReadyResponse)
    def ready() -> ReadyResponse | JSONResponse:
        database = database_probe(resolved_settings)
        worker = worker_environment_status(resolved_settings)
        if resolved_settings.dify_is_configured:
            dify = dify_probe(resolved_settings)
        else:
            dify = ComponentResponse(status="waiting_configuration")

        ready_status = (
            "ready"
            if database.status == "healthy" and worker.status == "healthy"
            else "not_ready"
        )
        task_status = (
            "waiting_network"
            if dify.status in {"waiting_configuration", "waiting_network"}
            else None
        )

        result = ReadyResponse(
            status=ready_status,
            api=ComponentResponse(status="healthy"),
            database=ComponentResponse(status=database.status),
            worker=ComponentResponse(status=worker.status),
            dify=DifyResponse(
                status=dify.status,
                task_status=task_status,
            ),
        )
        if ready_status == "not_ready":
            return JSONResponse(status_code=503, content=result.model_dump())
        return result

    return application


app = create_app()

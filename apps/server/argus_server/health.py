"""Liveness and readiness checks for the local server."""

from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from argus_server.problems import (
    PROBLEM_MEDIA_TYPE,
    ProblemDetails,
    ProblemResponse,
    problem_response,
)
from argus_server.queues import WORKER_HEARTBEAT_KEY

DISABLED_COMPONENTS = (
    "runner",
    "scanners",
    "dast",
    "smtp",
    "greenbone",
    "kev",
    "epss",
    "nvd",
    "cve",
    "osv",
    "cwe",
)
ComponentStatus = Literal["ok", "down", "disabled"]
router = APIRouter(prefix="/health", tags=["health"])


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(Liveness):
    components: dict[str, ComponentStatus]


class ReadinessProblem(ProblemDetails):
    components: dict[str, ComponentStatus]


@router.get("/live")
def live() -> Liveness:
    return Liveness()


@router.get(
    "/ready",
    response_model=Readiness,
    responses={
        503: {
            "description": "An essential component is down",
            "content": {
                PROBLEM_MEDIA_TYPE: {"schema": ReadinessProblem.model_json_schema()}
            },
        }
    },
)
def ready(request: Request) -> Readiness | ProblemResponse:
    engine: Engine = request.app.state.database
    redis: Redis = request.app.state.redis
    components: dict[str, ComponentStatus] = {"api": "ok"}

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        components["postgres"] = "ok"
    except SQLAlchemyError:
        components["postgres"] = "down"

    try:
        components["worker"] = "ok" if redis.exists(WORKER_HEARTBEAT_KEY) else "down"
        components["redis"] = "ok"
    except RedisError:
        components.update(redis="down", worker="down")

    components.update(dict.fromkeys(DISABLED_COMPONENTS, "disabled"))
    if "down" in components.values():
        return problem_response(request, 503, extensions={"components": components})
    return Readiness(components=components)

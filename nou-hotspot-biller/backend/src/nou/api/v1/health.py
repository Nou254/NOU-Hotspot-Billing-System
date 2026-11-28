"""Liveness and readiness probes.

Liveness says the process is up; readiness says it can serve traffic. Neither
leaks versions of dependencies, connection strings, or tenant data.
"""

from __future__ import annotations

from fastapi import APIRouter, Response, status
from pydantic import BaseModel

from nou.config import get_settings
from nou.core.database import check_database_health
from nou.core.redis import check_redis_health

router = APIRouter(prefix="/health", tags=["health"])


class HealthStatus(BaseModel):
    status: str
    service: str
    environment: str


class ReadinessStatus(BaseModel):
    status: str
    checks: dict[str, str]


@router.get("/live", response_model=HealthStatus)
async def liveness() -> HealthStatus:
    settings = get_settings()
    return HealthStatus(
        status="ok", service=settings.service_name, environment=settings.environment.value
    )


@router.get("/ready", response_model=ReadinessStatus)
async def readiness(response: Response) -> ReadinessStatus:
    checks = {
        "database": "ok" if await check_database_health() else "unavailable",
    }
    if get_settings().rate_limit_enabled:
        checks["redis"] = "ok" if await check_redis_health() else "unavailable"

    ready = all(value == "ok" for value in checks.values())
    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessStatus(status="ready" if ready else "not_ready", checks=checks)

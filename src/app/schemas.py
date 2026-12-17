from typing import Literal

from pydantic import BaseModel, Field


class LivenessResponse(BaseModel):
    status: Literal["ok"] = "ok"


class VersionResponse(BaseModel):
    name: str
    version: str


class ComponentHealth(BaseModel):
    status: Literal["up", "down"]
    version: str | None = None
    response_time_ms: float = Field(..., description="Latency in milliseconds")
    error: str | None = None


class HealthCheckResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    components: dict[str, ComponentHealth]

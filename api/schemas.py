"""Pydantic request and response schemas for the Disaster Recovery API."""

from typing import Any
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)


class ChatResponse(BaseModel):
    route: str
    reason: str
    reply: str
    area: str | None = None
    incidents: list[dict[str, Any]] = Field(default_factory=list)
    relief_points: list[dict[str, Any]] = Field(default_factory=list)
    safety_guidance: list[dict[str, Any]] = Field(default_factory=list)
    emergency_contacts: list[dict[str, Any]] = Field(default_factory=list)
    provenance: list[str] = Field(default_factory=list)

from typing import Any

from pydantic import BaseModel, Field


class TraccarDeviceIn(BaseModel):
    uniqueId: str
    name: str | None = None


class TraccarPositionIn(BaseModel):
    id: int | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed: float | None = 0.0
    course: float | None = 0.0
    attributes: dict[str, Any] = Field(default_factory=dict)
    fixTime: str | None = None
    deviceTime: str | None = None
    serverTime: str | None = None


class TraccarWebhookIn(BaseModel):
    """Payload de Position Forwarding de Traccar: {"position": {...}, "device": {...}}."""

    device: TraccarDeviceIn
    position: TraccarPositionIn

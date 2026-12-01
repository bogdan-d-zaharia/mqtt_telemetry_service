from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TrackCreate(BaseModel):
    """Payload for registering a new MQTT topic filter to track."""

    topic_filter: str = Field(..., min_length=1, max_length=255)


class TrackRead(BaseModel):
    """Serialized representation of a tracked topic filter."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    topic_filter: str
    created_at: datetime


class ReadingCreate(BaseModel):
    """Payload for recording a new telemetry reading."""

    topic: str = Field(..., min_length=1, max_length=255)
    value: float
    recorded_at: datetime | None = None


class ReadingRead(BaseModel):
    """Serialized representation of a stored telemetry reading."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    track_id: int
    topic: str
    value: float
    recorded_at: datetime

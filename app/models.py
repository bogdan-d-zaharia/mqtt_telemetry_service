from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Track(Base):
    """A subscribed MQTT topic filter whose matching signals are recorded."""

    __tablename__ = "tracks"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic_filter: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    readings: Mapped[list["Reading"]] = relationship(
        back_populates="track", cascade="all, delete-orphan"
    )


class Reading(Base):
    """A single time-series telemetry measurement belonging to a track."""

    __tablename__ = "readings"
    __table_args__ = (
        Index("ix_readings_topic_recorded_at", "topic", "recorded_at"),
        Index("ix_readings_track_recorded_at", "track_id", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    track_id: Mapped[int] = mapped_column(
        ForeignKey("tracks.id", ondelete="CASCADE"), nullable=False
    )
    topic: Mapped[str] = mapped_column(String(255), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    track: Mapped["Track"] = relationship(back_populates="readings")


class DeviceConfig(Base):
    """Singleton device configuration for connecting to the target MQTT broker."""

    __tablename__ = "device_config"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    broker_host: Mapped[str] = mapped_column(String(255), nullable=False)
    broker_port: Mapped[int] = mapped_column(Integer, nullable=False, default=1883)
    broker_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    broker_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

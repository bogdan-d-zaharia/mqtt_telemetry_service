from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Reading, Track
from app.mqtt_match import topic_matches_filter


def find_matching_track(db: Session, topic: str) -> Track | None:
    """Return the first registered track whose topic_filter matches the topic."""
    tracks = db.scalars(select(Track).order_by(Track.id.asc())).all()
    for track in tracks:
        if topic_matches_filter(topic, track.topic_filter):
            return track
    return None


def record_reading(
    db: Session,
    topic: str,
    value: float,
    recorded_at: datetime | None = None,
) -> Reading | None:
    """Persist a reading if its topic matches an active track; return None otherwise."""
    clean_topic = topic.strip()
    track = find_matching_track(db, clean_topic)
    if track is None:
        return None

    reading_kwargs: dict = {
        "track_id": track.id,
        "topic": clean_topic,
        "value": value,
    }
    if recorded_at is not None:
        reading_kwargs["recorded_at"] = recorded_at

    reading = Reading(**reading_kwargs)
    db.add(reading)		# Stage object in session (no SQL sent yet)
    db.commit()			# Save the object (INSERT INTO readings) in PostgreSQL
    db.refresh(reading)	# Reload DB-generated fields (id, recorded_at)
    return reading

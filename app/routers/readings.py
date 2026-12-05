from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Reading
from app.schemas import ReadingCreate, ReadingRead
from app.telemetry import record_reading

router = APIRouter(prefix="/readings", tags=["readings"])


@router.post("", response_model=ReadingRead, status_code=status.HTTP_201_CREATED)
def create_reading(payload: ReadingCreate, db: Session = Depends(get_db)) -> Reading:
    """Store a telemetry reading if its topic matches an active track."""
    reading = record_reading(db, payload.topic, payload.value, payload.recorded_at)
    if reading is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active track matches this topic",
        )
    return reading


@router.get("", response_model=list[ReadingRead])
def list_readings(
    topic: str | None = None,
    track_id: int | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[Reading]:
    """Query historical readings, optionally filtered by topic or track_id."""
    stmt = select(Reading)
    if topic is not None:
        stmt = stmt.where(Reading.topic == topic)
    if track_id is not None:
        stmt = stmt.where(Reading.track_id == track_id)

    stmt = stmt.order_by(Reading.recorded_at.desc(), Reading.id.desc())
    stmt = stmt.limit(limit).offset(offset)
    return list(db.scalars(stmt).all())

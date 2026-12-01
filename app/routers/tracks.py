from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Track
from app.schemas import TrackCreate, TrackRead

router = APIRouter(prefix="/tracks", tags=["tracks"])


@router.post("", response_model=TrackRead, status_code=status.HTTP_201_CREATED)
def create_track(payload: TrackCreate, db: Session = Depends(get_db)) -> Track:
    """Register a new topic filter to track."""
    track = Track(topic_filter=payload.topic_filter.strip())
    db.add(track)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Track already exists for this topic_filter",
        ) from exc
    db.refresh(track)
    return track


@router.get("", response_model=list[TrackRead])
def list_tracks(db: Session = Depends(get_db)) -> list[Track]:
    """List all registered topic filters."""
    stmt = select(Track).order_by(Track.id.asc())
    return list(db.scalars(stmt).all())

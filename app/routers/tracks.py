from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db, notify_change
from app.models import Track
from app.schemas import TrackCreate, TrackRead

router = APIRouter(prefix="/tracks", tags=["tracks"])


@router.post("", response_model=TrackRead, status_code=status.HTTP_201_CREATED)
def create_track(payload: TrackCreate, db: Session = Depends(get_db)) -> Track:
    """Register a new topic filter to track."""
    track = Track(topic_filter=payload.topic_filter.strip())
    db.add(track)
    try:
        notify_change(db)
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


@router.delete("/{track_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_track(track_id: int, db: Session = Depends(get_db)) -> Response:
    """Delete a track and its associated readings."""
    track = db.get(Track, track_id)
    if track is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Track not found",
        )
    db.delete(track)
    notify_change(db)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

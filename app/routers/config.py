from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db, notify_change
from app.models import DeviceConfig
from app.schemas import DeviceConfigRead, DeviceConfigUpdate

router = APIRouter(prefix="/config", tags=["config"])


@router.get("", response_model=DeviceConfigRead)
def get_config(db: Session = Depends(get_db)) -> DeviceConfig:
    """Return the current device configuration, or 404 if not yet configured."""
    config = db.scalars(select(DeviceConfig)).first()
    if config is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not configured yet",
        )
    return config


@router.put("", response_model=DeviceConfigRead)
def update_config(
    payload: DeviceConfigUpdate, db: Session = Depends(get_db)
) -> DeviceConfig:
    """Create or replace the device configuration, keeping the stored password if omitted."""
    config = db.scalars(select(DeviceConfig)).first()
    if config is None:
        config = DeviceConfig()
        db.add(config)

    config.broker_host = payload.broker_host.strip()
    config.broker_port = payload.broker_port
    config.broker_username = payload.broker_username
    if payload.broker_password is not None:
        config.broker_password = payload.broker_password

    notify_change(db)
    db.commit()
    db.refresh(config)
    return config

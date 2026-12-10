from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import SessionLocal
from app.main import app


@pytest.fixture(autouse=True)
def clean_database() -> Generator[None, None, None]:
    """Reset tables before each test so integration tests stay isolated."""
    with SessionLocal() as db:
        db.execute(
            text("TRUNCATE TABLE readings, tracks, device_config RESTART IDENTITY CASCADE")
        )
        db.commit()
    yield


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient backed by the real PostgreSQL database."""
    with TestClient(app) as test_client:
        yield test_client

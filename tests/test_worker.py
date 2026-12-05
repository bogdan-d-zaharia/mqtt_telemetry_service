from sqlalchemy import select

from app.db import SessionLocal
from app.models import Reading, Track
from app.worker import process_mqtt_message, sync_subscriptions


class _FakeMqttClient:
    def __init__(self) -> None:
        self.subscribed: list[str] = []
        self.unsubscribed: list[str] = []

    def subscribe(self, topic: str) -> None:
        self.subscribed.append(topic)

    def unsubscribe(self, topic: str) -> None:
        self.unsubscribed.append(topic)


def test_worker_stores_matching_mqtt_message() -> None:
    with SessionLocal() as db:
        db.add(Track(topic_filter="home/kitchen/fridge/temp"))
        db.commit()

    stored = process_mqtt_message("home/kitchen/fridge/temp", b'{"value": 4.5}')
    assert stored is True

    with SessionLocal() as db:
        readings = db.scalars(select(Reading)).all()
        assert len(readings) == 1
        assert readings[0].topic == "home/kitchen/fridge/temp"
        assert readings[0].value == 4.5


def test_worker_ignores_untracked_or_invalid_messages() -> None:
    assert process_mqtt_message("home/unknown/sensor", b'{"value": 10}') is False
    assert process_mqtt_message("home/kitchen/fridge/temp", b"not-json") is False
    assert process_mqtt_message("home/kitchen/fridge/temp", b'{"value": true}') is False


def test_sync_subscriptions_subscribes_and_unsubscribes() -> None:
    with SessionLocal() as db:
        db.add(Track(topic_filter="home/kitchen/fridge/temp"))
        db.commit()

    fake = _FakeMqttClient()
    with SessionLocal() as db:
        active = sync_subscriptions(fake, db, set())
        assert active == {"home/kitchen/fridge/temp"}
        assert fake.subscribed == ["home/kitchen/fridge/temp"]

        db.query(Track).delete()
        db.commit()
        active = sync_subscriptions(fake, db, active)
        assert active == set()
        assert fake.unsubscribed == ["home/kitchen/fridge/temp"]

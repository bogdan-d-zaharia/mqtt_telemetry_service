from sqlalchemy import select

from app.db import SessionLocal
from app.models import DeviceConfig, Reading, Track
from app.worker import (
    BrokerTarget,
    apply_broker_config,
    load_broker_target,
    process_mqtt_message,
    sync_subscriptions,
)


class _FakeMqttClient:
    def __init__(self) -> None:
        self.subscribed: list[str] = []
        self.unsubscribed: list[str] = []
        self.connected = False
        self.connect_calls: list[tuple[str, int, str | None, str | None]] = []
        self.disconnect_calls = 0
        self._auth: tuple[str | None, str | None] = (None, None)

    def username_pw_set(self, username: str | None, password: str | None = None) -> None:
        self._auth = (username, password)

    def connect(self, host: str, port: int, keepalive: int = 60) -> None:
        self.connect_calls.append((host, port, self._auth[0], self._auth[1]))
        self.connected = True

    def disconnect(self) -> None:
        self.disconnect_calls += 1
        self.connected = False

    def loop_start(self) -> None:
        pass

    def loop_stop(self) -> None:
        pass

    def is_connected(self) -> bool:
        return self.connected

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


def test_load_and_apply_broker_config() -> None:
    with SessionLocal() as db:
        assert load_broker_target(db) is None
        db.add(
            DeviceConfig(
                broker_host="mosquitto",
                broker_port=1883,
                broker_username="user1",
                broker_password="pw1",
            )
        )
        db.commit()
        target1 = load_broker_target(db)

    assert target1 == BrokerTarget("mosquitto", 1883, "user1", "pw1")

    fake = _FakeMqttClient()
    state: dict[str, set[str]] = {"subscribed": set()}
    active = apply_broker_config(fake, None, target1, state)
    assert active == target1
    assert fake.connect_calls == [("mosquitto", 1883, "user1", "pw1")]

    target2 = BrokerTarget("192.168.1.50", 1884, None, None)
    active = apply_broker_config(fake, active, target2, state)
    assert active == target2
    assert fake.disconnect_calls == 1
    assert fake.connect_calls[-1] == ("192.168.1.50", 1884, None, None)

from dataclasses import dataclass
import json
import logging
import time

import paho.mqtt.client as mqtt
import psycopg
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import DeviceConfig, Track
from app.settings import settings
from app.telemetry import record_reading

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class BrokerTarget:
    """Connection parameters for the configured MQTT broker."""

    host: str
    port: int
    username: str | None
    password: str | None


def _parse_value(payload: bytes) -> float | None:
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("value")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def process_mqtt_message(topic: str, payload: bytes) -> bool:
    """Parse an incoming MQTT payload and store it if a track matches the topic."""
    value = _parse_value(payload)
    if value is None:
        logger.warning("Ignoring invalid payload on topic %s", topic)
        return False

    with SessionLocal() as db:
        reading = record_reading(db, topic, value)
    if reading is None:
        return False
    logger.info("Stored reading topic=%s value=%s", reading.topic, reading.value)
    return True


def load_broker_target(db: Session) -> BrokerTarget | None:
    """Load the active broker target from device_config, or None if unconfigured."""
    config = db.scalars(select(DeviceConfig)).first()
    if config is None:
        return None
    return BrokerTarget(
        host=config.broker_host,
        port=config.broker_port,
        username=config.broker_username,
        password=config.broker_password,
    )


def sync_subscriptions(client: mqtt.Client, db: Session, subscribed: set[str]) -> set[str]:
    """Subscribe to new tracks and unsubscribe from removed tracks."""
    desired = set(db.scalars(select(Track.topic_filter)).all())
    for topic_filter in sorted(desired - subscribed):
        client.subscribe(topic_filter)
        logger.info("Subscribed to '%s'", topic_filter)
    for topic_filter in sorted(subscribed - desired):
        client.unsubscribe(topic_filter)
        logger.info("Unsubscribed from '%s'", topic_filter)
    return desired


def _disconnect_client(client: mqtt.Client, state: dict[str, set[str]]) -> None:
    client.loop_stop()
    client.disconnect()
    state["subscribed"] = set()


def apply_broker_config(
    client: mqtt.Client,
    current: BrokerTarget | None,
    desired: BrokerTarget | None,
    state: dict[str, set[str]],
) -> BrokerTarget | None:
    """Connect or reconnect the MQTT client when device_config changes."""
    if desired is None:
        if current is not None:
            _disconnect_client(client, state)
            logger.info("Device unconfigured; disconnected from broker")
        return None

    if desired == current and client.is_connected():
        return current

    if current is not None:
        _disconnect_client(client, state)

    client.username_pw_set(desired.username, desired.password)
    try:
        client.connect(desired.host, desired.port, keepalive=60)
    except OSError as exc:
        logger.warning("Broker %s:%s unreachable (%s)", desired.host, desired.port, exc)
        return None

    client.loop_start()
    return desired


def _on_connect(client: mqtt.Client, userdata: dict, _flags, reason_code, _properties=None) -> None:
    if reason_code != 0:
        logger.error("MQTT connection rejected with code %s", reason_code)
        return
    with SessionLocal() as db:
        userdata["subscribed"] = sync_subscriptions(client, db, set())
    logger.info("MQTT connected and tracks synced")


def _on_message(_client: mqtt.Client, _userdata, msg: mqtt.MQTTMessage) -> None:
    process_mqtt_message(msg.topic, msg.payload)


def _sync_once(
    client: mqtt.Client,
    current: BrokerTarget | None,
    state: dict[str, set[str]]
) -> BrokerTarget | None:
    with SessionLocal() as db:
        desired = load_broker_target(db)
        active = apply_broker_config(client, current, desired, state)
        if active is not None and client.is_connected():
            state["subscribed"] = sync_subscriptions(client, db, state["subscribed"])
        return active


def run_worker() -> None:
    """Listen for PostgreSQL NOTIFY events and keep MQTT synced with device_config."""
    state: dict[str, set[str]] = {"subscribed": set()}
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=state)
    client.on_connect = _on_connect
    client.on_message = _on_message

    pg_dsn = settings.database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    current: BrokerTarget | None = None

    while True:
        try:
            with psycopg.connect(pg_dsn, autocommit=True) as conn:
                conn.execute("LISTEN on_change")
                while True:
                    current = _sync_once(client, current, state)
                    timeout = (
                        None
                        if (current is not None and client.is_connected())
                        else settings.mqtt_retry_interval_seconds
                    )
                    for _ in conn.notifies(timeout=timeout):
                        break
        except psycopg.OperationalError as exc:
            logger.warning("PostgreSQL listener error (%s), retrying in 3s...", exc)
            time.sleep(3)


if __name__ == "__main__":
    run_worker()

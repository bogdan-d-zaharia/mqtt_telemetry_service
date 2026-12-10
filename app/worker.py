import json
import logging
import time

import paho.mqtt.client as mqtt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.settings import settings
from app.db import SessionLocal
from app.models import Track
from app.telemetry import record_reading

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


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


def _on_connect(client: mqtt.Client, userdata: dict, _flags, reason_code, _properties=None) -> None:
    if reason_code != 0:
        logger.error("MQTT connection failed with code %s", reason_code)
        return
    with SessionLocal() as db:
        userdata["subscribed"] = sync_subscriptions(client, db, set())
    logger.info("Connected to %s:%s", settings.mqtt_broker_host, settings.mqtt_broker_port)


def _on_message(_client: mqtt.Client, _userdata, msg: mqtt.MQTTMessage) -> None:
    process_mqtt_message(msg.topic, msg.payload)


def run_worker() -> None:
    """Connect to the MQTT broker, sync track subscriptions, and process messages."""
    state: dict[str, set[str]] = {"subscribed": set()}
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, userdata=state)
    client.on_connect = _on_connect
    client.on_message = _on_message

    while True:
        try:
            client.connect(settings.mqtt_broker_host, settings.mqtt_broker_port, keepalive=60)
            break
        except OSError as exc:
            logger.warning("Broker unavailable (%s), retrying in 3s...", exc)
            time.sleep(3)

    client.loop_start()
    try:
        while True:
            time.sleep(settings.mqtt_sync_interval_seconds)
            if not client.is_connected():
                continue
            with SessionLocal() as db:
                state["subscribed"] = sync_subscriptions(client, db, state["subscribed"])
    finally:
        client.loop_stop()


if __name__ == "__main__":
    run_worker()

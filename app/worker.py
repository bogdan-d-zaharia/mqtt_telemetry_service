import json
import logging
import time

import paho.mqtt.client as mqtt

from app.config import settings
from app.db import SessionLocal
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


def _on_connect(client: mqtt.Client, _userdata, _flags, reason_code, _properties=None) -> None:
    if reason_code != 0:
        logger.error("MQTT connection failed with code %s", reason_code)
        return
    client.subscribe("#")
    logger.info("Subscribed to '#' on %s:%s", settings.mqtt_broker_host, settings.mqtt_broker_port)


def _on_message(_client: mqtt.Client, _userdata, msg: mqtt.MQTTMessage) -> None:
    process_mqtt_message(msg.topic, msg.payload)


def run_worker() -> None:
    """Connect to the configured MQTT broker and process messages forever."""
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = _on_connect
    client.on_message = _on_message

    while True:
        try:
            client.connect(settings.mqtt_broker_host, settings.mqtt_broker_port, keepalive=60)
            client.loop_forever()
        except OSError as exc:
            logger.warning("Broker unavailable (%s), retrying in 3s...", exc)
            time.sleep(3)


if __name__ == "__main__":
    run_worker()

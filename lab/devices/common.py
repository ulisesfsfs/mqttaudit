"""Shared helpers for the simulated smart-home devices in the mqttaudit lab."""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import paho.mqtt.client as mqtt

DEFAULT_KEEPALIVE_SECONDS = 30


def setup_logging(name: str) -> logging.Logger:
    """Configure container-friendly logging and return a named logger."""
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)-7s %(name)-18s %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger(name)


def env_float(name: str, default: float) -> float:
    """Read a positive float from the environment, falling back to ``default``."""
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    value = float(raw)
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {raw!r}")
    return value


def parse_broker() -> tuple[str, int]:
    """Return the broker host and port from the environment."""
    host = os.getenv("MQTT_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = int(os.getenv("MQTT_PORT", "1883"))
    return host, port


def utc_timestamp() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def make_client(client_id: str) -> mqtt.Client:
    """Create a paho client, authenticating when MQTT_USERNAME is set."""
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=client_id,
        protocol=mqtt.MQTTv311,
        clean_session=True,
    )
    username = os.getenv("MQTT_USERNAME")
    if username:
        client.username_pw_set(username, os.getenv("MQTT_PASSWORD"))
    return client


def make_connect_handler(
    logger: logging.Logger,
    on_ready: Callable[[mqtt.Client], None],
) -> Callable[..., None]:
    """Build an on_connect handler that logs and runs ``on_ready`` on success."""

    def on_connect(
        client: mqtt.Client,
        userdata: Any,
        flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: Any,
    ) -> None:
        if reason_code.is_failure:
            logger.error("broker refused the connection: %s", reason_code)
            return
        logger.info("connected to broker")
        on_ready(client)

    return on_connect


def make_disconnect_handler(logger: logging.Logger) -> Callable[..., None]:
    """Build an on_disconnect handler that logs unexpected disconnections."""

    def on_disconnect(
        client: mqtt.Client,
        userdata: Any,
        disconnect_flags: mqtt.DisconnectFlags,
        reason_code: mqtt.ReasonCode,
        properties: Any,
    ) -> None:
        if reason_code.value != 0:
            logger.warning("disconnected from broker: %s", reason_code)

    return on_disconnect


def connect_with_retry(
    client: mqtt.Client,
    host: str,
    port: int,
    logger: logging.Logger,
    retry_interval: float = 2.0,
) -> None:
    """Connect to the broker, retrying until it is ready."""
    while True:
        try:
            client.connect(host, port, keepalive=DEFAULT_KEEPALIVE_SECONDS)
            return
        except OSError as exc:
            logger.warning(
                "broker %s:%s not reachable (%s); retrying in %.0fs",
                host,
                port,
                exc,
                retry_interval,
            )
            time.sleep(retry_interval)


def publish_json(
    client: mqtt.Client,
    topic: str,
    payload: dict[str, Any],
    logger: logging.Logger,
    *,
    retain: bool = True,
) -> None:
    """Publish ``payload`` as compact JSON and log publish failures."""
    encoded = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    info = client.publish(topic, encoded, qos=1, retain=retain)
    if info.rc != mqtt.MQTT_ERR_SUCCESS:
        logger.warning("publish to %s failed: %s", topic, mqtt.error_string(info.rc))

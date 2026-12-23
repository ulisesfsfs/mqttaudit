#!/usr/bin/env python3
"""Simulated hall door sensor: publishes open/closed transitions, retained."""

from __future__ import annotations

import time

import paho.mqtt.client as mqtt

from common import (
    connect_with_retry,
    env_float,
    make_client,
    make_connect_handler,
    make_disconnect_handler,
    parse_broker,
    publish_json,
    setup_logging,
    utc_timestamp,
)

TOPIC = "home/hall/door"

logger = setup_logging("sensor-door")


def publish_state(client: mqtt.Client, state: str) -> None:
    payload = {
        "state": state,
        "battery_pct": 86,
        "timestamp": utc_timestamp(),
    }
    publish_json(client, TOPIC, payload, logger)
    logger.info("%s -> %s", TOPIC, state)


def main() -> None:
    host, port = parse_broker()
    interval = env_float("DOOR_INTERVAL", 20.0)
    state = "closed"

    client = make_client("sensor-door")
    client.on_connect = make_connect_handler(logger, lambda c: publish_state(c, state))
    client.on_disconnect = make_disconnect_handler(logger)

    connect_with_retry(client, host, port, logger)
    client.loop_start()
    try:
        while True:
            time.sleep(interval)
            state = "open" if state == "closed" else "closed"
            publish_state(client, state)
    except KeyboardInterrupt:
        logger.info("stopping")
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()

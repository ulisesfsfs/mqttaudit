#!/usr/bin/env python3
"""Simulated living-room temperature and humidity sensor."""

from __future__ import annotations

import itertools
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

TOPIC = "home/living/temperature"
READINGS = (
    (21.0, 49),
    (21.4, 48),
    (21.8, 47),
    (22.0, 46),
    (21.6, 48),
)

logger = setup_logging("sensor-temp")


def publish_reading(client: mqtt.Client, temperature_c: float, humidity_pct: int) -> None:
    payload = {
        "temperature_c": temperature_c,
        "humidity_pct": humidity_pct,
        "battery_pct": 94,
        "timestamp": utc_timestamp(),
    }
    publish_json(client, TOPIC, payload, logger)
    logger.info("%s -> %.1f C, %d%% RH", TOPIC, temperature_c, humidity_pct)


def main() -> None:
    host, port = parse_broker()
    interval = env_float("PUBLISH_INTERVAL", 5.0)
    readings = itertools.cycle(READINGS)
    current = next(readings)

    client = make_client("sensor-temp")
    client.on_connect = make_connect_handler(logger, lambda c: publish_reading(c, *current))
    client.on_disconnect = make_disconnect_handler(logger)

    connect_with_retry(client, host, port, logger)
    client.loop_start()
    try:
        while True:
            time.sleep(interval)
            current = next(readings)
            publish_reading(client, *current)
    except KeyboardInterrupt:
        logger.info("stopping")
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()

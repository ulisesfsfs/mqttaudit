#!/usr/bin/env python3
"""Simulated whole-home energy meter."""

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

TOPIC = "home/energy/meter"
POWER_PROFILE_W = (412, 520, 388, 645, 470)

logger = setup_logging("meter-energy")


class EnergyMeter:
    """Tracks a small deterministic load profile and running total."""

    def __init__(self, interval_seconds: float) -> None:
        self._interval = interval_seconds
        self._power = itertools.cycle(POWER_PROFILE_W)
        self._total_kwh = 1234.5

    def publish(self, client: mqtt.Client) -> None:
        power_w = next(self._power)
        self._total_kwh += power_w * self._interval / 3_600_000
        payload = {
            "power_w": power_w,
            "total_kwh": round(self._total_kwh, 4),
            "voltage_v": 230,
            "timestamp": utc_timestamp(),
        }
        publish_json(client, TOPIC, payload, logger)
        logger.info("%s -> %d W, %.4f kWh", TOPIC, power_w, self._total_kwh)


def main() -> None:
    host, port = parse_broker()
    interval = env_float("PUBLISH_INTERVAL", 5.0)
    meter = EnergyMeter(interval)

    client = make_client("meter-energy")
    client.on_connect = make_connect_handler(logger, meter.publish)
    client.on_disconnect = make_disconnect_handler(logger)

    connect_with_retry(client, host, port, logger)
    client.loop_start()
    try:
        while True:
            time.sleep(interval)
            meter.publish(client)
    except KeyboardInterrupt:
        logger.info("stopping")
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()

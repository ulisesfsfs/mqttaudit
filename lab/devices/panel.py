#!/usr/bin/env python3
"""Simulated wall dashboard: subscribes to home/# and prints every message."""

from __future__ import annotations

import paho.mqtt.client as mqtt

from common import (
    connect_with_retry,
    make_client,
    make_connect_handler,
    make_disconnect_handler,
    parse_broker,
    setup_logging,
)

SUBSCRIPTION = "home/#"
MAX_PAYLOAD_CHARS = 200

logger = setup_logging("panel")


def on_ready(client: mqtt.Client) -> None:
    client.subscribe(SUBSCRIPTION, qos=1)
    logger.info("subscribed to %s", SUBSCRIPTION)


def on_message(
    client: mqtt.Client,
    userdata: object,
    message: mqtt.MQTTMessage,
) -> None:
    payload = message.payload.decode("utf-8", errors="replace")
    if len(payload) > MAX_PAYLOAD_CHARS:
        payload = payload[:MAX_PAYLOAD_CHARS] + "..."
    origin = "RETAIN" if message.retain else "LIVE  "
    logger.info("%s %-30s %s", origin, message.topic, payload)


def main() -> None:
    host, port = parse_broker()

    client = make_client("panel-dashboard")
    client.on_connect = make_connect_handler(logger, on_ready)
    client.on_disconnect = make_disconnect_handler(logger)
    client.on_message = on_message

    connect_with_retry(client, host, port, logger)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("stopping")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()

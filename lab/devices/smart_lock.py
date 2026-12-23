#!/usr/bin/env python3
"""Simulated smart lock: subscribes to home/lock/set and reports home/lock/state."""

from __future__ import annotations

import paho.mqtt.client as mqtt

from common import (
    connect_with_retry,
    make_client,
    make_connect_handler,
    make_disconnect_handler,
    parse_broker,
    publish_json,
    setup_logging,
    utc_timestamp,
)

SET_TOPIC = "home/lock/set"
STATE_TOPIC = "home/lock/state"
VALID_COMMANDS = {"lock": "locked", "unlock": "unlocked"}

logger = setup_logging("smart-lock")


class SmartLock:
    """Keeps the current lock state and reacts to lock/unlock commands."""

    def __init__(self) -> None:
        self.state = "locked"

    def publish_state(self, client: mqtt.Client) -> None:
        payload = {"state": self.state, "timestamp": utc_timestamp()}
        publish_json(client, STATE_TOPIC, payload, logger)
        logger.info("%s -> %s", STATE_TOPIC, self.state)

    def on_ready(self, client: mqtt.Client) -> None:
        client.subscribe(SET_TOPIC, qos=1)
        logger.info("subscribed to %s", SET_TOPIC)
        self.publish_state(client)

    def on_message(
        self,
        client: mqtt.Client,
        userdata: object,
        message: mqtt.MQTTMessage,
    ) -> None:
        command = message.payload.decode("utf-8", errors="replace").strip().lower()
        new_state = VALID_COMMANDS.get(command)
        if new_state is None:
            logger.warning("ignoring unknown command on %s: %r", message.topic, command)
            return
        logger.info("command %r received on %s", command, message.topic)
        self.state = new_state
        self.publish_state(client)


def main() -> None:
    host, port = parse_broker()
    lock = SmartLock()

    client = make_client("actuator-lock")
    client.on_connect = make_connect_handler(logger, lock.on_ready)
    client.on_disconnect = make_disconnect_handler(logger)
    client.on_message = lock.on_message

    connect_with_retry(client, host, port, logger)
    try:
        client.loop_forever()
    except KeyboardInterrupt:
        logger.info("stopping")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()

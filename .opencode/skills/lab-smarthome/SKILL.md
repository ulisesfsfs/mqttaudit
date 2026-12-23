---
name: Smart-home lab
description: Operate, reset, inspect and extend the simulated smart-home lab under lab/ (Mosquitto insecure/hardened profiles and paho-mqtt devices)
---

# Smart-home lab

Use this skill for demos, manual testing and changes to `lab/`.

## Safety

- The insecure profile is an **anonymous, unencrypted broker**. Keep the
  default `MQTT_BIND_ADDR=127.0.0.1`; never expose it to a LAN or the internet.
- Only act on the two Compose projects in `lab/` (`docker compose -f ...`).
  Do not touch unrelated containers: other Docker projects may be running.
- Hardened credentials are demo-only (`lab-demo`); never reuse them.
- Stop profiles you started when done, unless the user wants them left running.

## Profiles and ports

| Profile | Compose file | Default host port | Behaviour |
|---|---|---|---|
| insecure | `lab/insecure/docker-compose.yml` | `127.0.0.1:1883` | anonymous, no ACL, no TLS, `$SYS` readable |
| hardened | `lab/hardened/docker-compose.yml` | `127.0.0.1:1884` | password file + least-privilege ACL |

Both can run at once. Override host ports with `MQTT_INSECURE_PORT` and
`MQTT_HARDENED_PORT`; change `MQTT_BIND_ADDR` only deliberately.

## Commands

Run Compose from the repo root, always selecting the profile file with `-f`.

```bash
# Start (builds the shared device image; cached after the first run)
docker compose -f lab/insecure/docker-compose.yml up -d --build
docker compose -f lab/hardened/docker-compose.yml up -d --build

# Status and logs
docker compose -f lab/insecure/docker-compose.yml ps
docker compose -f lab/insecure/docker-compose.yml logs -f panel
docker compose -f lab/hardened/docker-compose.yml logs --no-color smart-lock | tail

# Stop (retained state is in-memory only; a fresh `up` starts clean)
docker compose -f lab/insecure/docker-compose.yml down
docker compose -f lab/hardened/docker-compose.yml down
```

## Client checks

`mosquitto_sub -W N` exits 27 on timeout; that is expected.

```bash
# Insecure: anonymous read of everything, and $SYS separately
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1883 -t '#' -v -W 5
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1883 -t '$SYS/#' -v -C 3 -W 12

# Insecure: anonymous actuator command
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_pub -h 127.0.0.1 -p 1883 -t home/lock/set -m unlock

# Hardened: anonymous is rejected (connection refused)
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1884 -t '#' -W 2

# Hardened: auditor can read home/# but not $SYS/#
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1884 -u auditor -P lab-demo -t 'home/#' -v -W 3

# Hardened: only panel can send commands; auditor/sensor publishes are dropped
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_pub -h 127.0.0.1 -p 1884 -u panel -P lab-demo -t home/lock/set -m unlock

# Read one retained state value
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1884 -u auditor -P lab-demo -t home/lock/state -C 1 -W 3 -v
```

MQTT 3.1.1 drops denied QoS 0 publishes silently, so verify ACL denials via
the `smart-lock` logs or the retained state, not the publisher exit code. Use
`-V mqttv5 -q 1` when an explicit authorization error is needed.

## Changing or adding devices

- Files: `lab/devices/<name>.py` using `common.py`. State topics follow
  `home/<room>/<measurement>`; commands follow `home/<device>/set`.
- Publish state retained (`retain=True`, QoS 1) and log every observed change.
- Add the service to **both** Compose files and use the same client ID in both.
- Hardened profile: add the ACL entries to `lab/hardened/acl`, a hashed user to
  `lab/hardened/passwd.demo` (via `mosquitto_passwd -b ...` with demo password
  `lab-demo`) and `MQTT_USERNAME` to the Compose service.
- Update the topic and credential tables in `lab/README.md`.
- Before finishing: `.venv/bin/ruff check .`,
  `.venv/bin/ruff format --check .`,
  `docker compose -f <file> config --quiet`, and bring the profile up to check
  the logs.

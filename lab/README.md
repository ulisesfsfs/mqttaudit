# Simulated smart-home lab

A reproducible, hardware-free MQTT environment for demos, manual testing and
integration tests.

Two profiles share the same simulated devices:

| Profile | Compose file | Default host address | Broker behaviour |
|---|---|---|---|
| **Insecure** | `insecure/docker-compose.yml` | `127.0.0.1:1883` | anonymous access, no ACL, no TLS, `$SYS` readable |
| **Hardened** | `hardened/docker-compose.yml` | `127.0.0.1:1884` | `allow_anonymous false`, password file, least-privilege ACL |

> **Warning:** the insecure profile is deliberately vulnerable, and the
> hardened profile uses well-known demo credentials (`lab-demo`). Both bind to
> `127.0.0.1` by default. Do not expose them to an untrusted network and do
> not reuse these settings on a real broker.

## Devices

All devices live in [`devices/`](devices/) and use Python 3.12 with
`paho-mqtt` 2.x:

| Service | Hardened identity | Behaviour |
|---|---|---|
| `sensor-temperature` | `sensor-temp` | publishes retained JSON every 5 s to `home/living/temperature` |
| `sensor-door` | `sensor-door` | toggles `closed`/`open` every 20 s, retained, on `home/hall/door` |
| `energy-meter` | `meter-energy` | publishes retained JSON every 5 s to `home/energy/meter` |
| `smart-lock` | `actuator-lock` | subscribes to `home/lock/set` (`lock`/`unlock`) and publishes retained `home/lock/state` |
| `panel` | `panel` | subscribes to `home/#` and prints retained (`RETAIN`) and live (`LIVE`) messages |

### Topics

| Topic | Retained | Published by | Content |
|---|---|---|---|
| `home/living/temperature` | yes | `sensor-temp` | `{"temperature_c", "humidity_pct", "battery_pct", "timestamp"}` |
| `home/hall/door` | yes | `sensor-door` | `{"state": "open"\|"closed", "battery_pct", "timestamp"}` |
| `home/energy/meter` | yes | `meter-energy` | `{"power_w", "total_kwh", "voltage_v", "timestamp"}` |
| `home/lock/state` | yes | `actuator-lock` | `{"state": "locked"\|"unlocked", "timestamp"}` |
| `home/lock/set` | no | controller (`panel` in hardened) | plain text `lock` or `unlock` |

### Hardened credentials (demo only)

All users use the password `lab-demo`. The hashes live in
[`hardened/passwd.demo`](hardened/passwd.demo) and were generated with
`mosquitto_passwd -b`.

| User | Allowed by `hardened/acl` |
|---|---|
| `sensor-temp` | write `home/living/temperature` |
| `sensor-door` | write `home/hall/door` |
| `meter-energy` | write `home/energy/meter` |
| `actuator-lock` | readwrite `home/lock/state`, read `home/lock/set` |
| `panel` | read `home/#`, write `home/lock/set` |
| `auditor` | read `home/#` only (intended for future scans) |

## Quick start: insecure profile

```bash
# Build the shared device image and start Mosquitto + devices
docker compose -f lab/insecure/docker-compose.yml up -d --build

# Watch the dashboard: retained state on connect, then live updates
docker compose -f lab/insecure/docker-compose.yml logs -f panel
```

From another terminal, read what an anonymous client sees, including retained
values and broker metrics:

```bash
# Every topic (mosquitto_sub -W exits with code 27 on timeout; expected)
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1883 -t '#' -v -W 5

# Broker internals, exposed without credentials
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1883 -t '$SYS/#' -v -C 3 -W 12
```

Unlock the simulated front door as any anonymous client can:

```bash
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_pub -h 127.0.0.1 -p 1883 -t home/lock/set -m unlock
```

Check `smart-lock` logs (or the panel) to see the state change, then stop:

```bash
docker compose -f lab/insecure/docker-compose.yml down
```

## Quick start: hardened profile

```bash
docker compose -f lab/hardened/docker-compose.yml up -d --build
docker compose -f lab/hardened/docker-compose.yml logs -f panel
```

Verify the difference from the host:

```bash
# 1. Anonymous clients are rejected (exit code 5: not authorised)
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1884 -t '#' -W 2

# 2. The read-only auditor identity can read home/#
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1884 -u auditor -P lab-demo -t 'home/#' -v -W 3

# 3. The auditor cannot read broker internals ($SYS is not allowed in the ACL)
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_sub -h 127.0.0.1 -p 1884 -u auditor -P lab-demo -t '$SYS/#' -v -W 12

# 4. The auditor cannot send lock commands; panel can
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_pub -h 127.0.0.1 -p 1884 -u auditor -P lab-demo -t home/lock/set -m unlock
docker run --rm --network host eclipse-mosquitto:2 \
  mosquitto_pub -h 127.0.0.1 -p 1884 -u panel -P lab-demo -t home/lock/set -m unlock
```

MQTT 3.1.1 drops denied QoS 0 publishes silently, so do not judge ACL denials
by the publisher's exit code: check the `smart-lock` logs or the retained
`home/lock/state`. To see an explicit authorization failure, use MQTT 5 and
QoS 1 (`-V mqttv5 -q 1`).

Both profiles can run at the same time (ports 1883 and 1884). Stop the
hardened one with:

```bash
docker compose -f lab/hardened/docker-compose.yml down
```

## Configuration

| Variable | Default | Used by |
|---|---|---|
| `MQTT_BIND_ADDR` | `127.0.0.1` | host interface for the published broker port |
| `MQTT_INSECURE_PORT` | `1883` | host port of the insecure broker |
| `MQTT_HARDENED_PORT` | `1884` | host port of the hardened broker |
| `PUBLISH_INTERVAL` | `5` | seconds between temperature/energy readings |
| `DOOR_INTERVAL` | `20` | seconds between door open/closed transitions |
| `LOG_LEVEL` | `INFO` | device log verbosity |
| `MQTT_HOST`, `MQTT_PORT` | broker / `1883` | broker address inside the Compose network |
| `MQTT_USERNAME`, `MQTT_PASSWORD` | unset (`lab-demo` in hardened) | device authentication |

`MQTT_BIND_ADDR=0.0.0.0` is only for an isolated lab network and only with
explicit intent: the insecure profile is anonymous and unencrypted.

Example with non-default ports:

```bash
MQTT_INSECURE_PORT=18830 docker compose -f lab/insecure/docker-compose.yml up -d
```

Retained state lives in broker memory (no persistent volumes). `down` followed
by `up` starts from a clean slate; devices republish retained state on connect.

## Not covered yet

- TLS listener and certificate fixtures — added with the TLS checks
  (`MQTT-003`, `MQTT-008`).
- An optional Home Assistant container for visual demos.
- Real hardware or Zigbee/Thread radios: this lab is MQTT-level only.

## Layout

```text
lab/
├── devices/                  # paho-mqtt simulated devices + Dockerfile
│   ├── common.py
│   ├── temp_sensor.py
│   ├── door_sensor.py
│   ├── energy_meter.py
│   ├── smart_lock.py
│   └── panel.py
├── insecure/
│   ├── docker-compose.yml
│   └── mosquitto.conf
└── hardened/
    ├── docker-compose.yml
    ├── mosquitto.conf
    ├── acl
    └── passwd.demo
```

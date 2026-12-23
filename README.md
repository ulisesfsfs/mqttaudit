# mqttaudit

**Security audit and hardening for Mosquitto and MQTT brokers.**

Find anonymous access, wildcard ACLs, missing TLS and retained-data leaks — with ready-to-apply fixes.

[![Status](https://img.shields.io/badge/status-early%20development-orange)](#status)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

> Think [`lynis`](https://cisofy.com/lynis/) or [`testssl.sh`](https://testssl.sh/), but for MQTT.

---

## Why mqttaudit

A smart home with Home Assistant, Mosquitto and a handful of sensors, plugs and
locks is a small production network. The MQTT broker is the single front door to
all of it: sensors, actuators, presence data and control topics.

When that broker is misconfigured — anonymous access enabled, no ACLs, a
wildcard subscription allowed, no TLS, retained messages exposing device state —
**everything keeps working**. Nothing breaks, so nobody notices. Any device on
the same network (or anyone on the internet, if port 1883 was forwarded) may be
able to:

- subscribe to `#` and read every sensor, including presence and door state;
- discover actuator topics such as `home/lock/set` or `home/relay/#`;
- capture credentials and telemetry in clear text when TLS is missing.

Existing tools are mostly pentest frameworks aimed at security professionals.
There is little for the homeowner, the IoT developer or the small integrator who
just wants to know **“is my broker open, and how do I close it?”**

`mqttaudit` answers that question in one command and turns the result into a
concrete fix.

## What it does

- **Audits a broker from the outside** with read-only checks by default, plus
  an optional static audit of the Mosquitto configuration file.
- **Reports findings with severity, evidence and plain-language impact** — not
  just a list of scary words.
- **Generates ready-to-apply remediation**: `mosquitto.conf` snippets, ACL
  examples and TLS/password commands.
- **Produces human and machine outputs**: a polished terminal report, a
  self-contained HTML report, JSON and SARIF, and CI-friendly exit codes.
- **Is safe by design**: passive by default, never publishes to device topics,
  does not collect payloads by default, and never modifies the broker.

## Example report (illustrative — planned v0.1 output)

```text
$ mqttaudit scan --host 192.168.1.10 --wizard

  mqttaudit 0.1.0 — 192.168.1.10:1883 (Mosquitto 2.x)
  ───────────────────────────────────────────────────────
  Overall risk: CRITICAL (score 72/100)

  CRITICAL  MQTT-001  Anonymous access allowed
            Anyone who can reach the broker can connect without credentials.
            Fix: set `allow_anonymous false` and configure `password_file`.

  HIGH      MQTT-002  Wildcard subscription allowed
            An anonymous client could subscribe to `#` and read 14 sensor
            topics (payloads were not collected).
            Fix: restrict topics per user with `acl_file` (example included).

  HIGH      MQTT-006  Actuator topics exposed
            Control topics such as `home/lock/set` and `home/relay/#` were
            visible to the auditing client.
            Fix: limit publish/subscribe permissions to the owning device.

  MEDIUM    MQTT-003  Unencrypted listener
            Telemetry and credentials travel in clear text on this listener.
            Fix: add a TLS listener on 8883 (commands included).

  MEDIUM    MQTT-004  Retained sensor data
            3 retained topics contain device state and are delivered to every
            new subscriber.
            Fix: review `retain=true` topics and restrict subscriptions.

  Report written to: mqttaudit-report.html
```

## Planned checks

| ID | Severity | What it checks | Mode |
|---|---|---|---|
| `MQTT-001` | Critical | Broker accepts anonymous connections | Passive |
| `MQTT-002` | High | Auditing client can subscribe to wildcard filters (`#`, `+/#`) and read topics it should not | Passive |
| `MQTT-003` | Medium | Reachable MQTT listener without TLS | Passive |
| `MQTT-004` | Medium | Retained messages expose sensor or device state to new subscribers | Passive |
| `MQTT-005` | Low | `$SYS` broker metrics exposed to unauthenticated clients | Passive |
| `MQTT-006` | High | Actuator/control topics are visible to the auditing identity; write access is probed only in active mode | Passive / Active (opt-in) |
| `MQTT-007` | High | Mosquitto config allows anonymous access, lacks password/ACL settings, or defines overly broad ACL patterns | Config audit |
| `MQTT-008` | Medium | TLS certificate expired, untrusted/self-signed, or weak protocol/cipher | Passive (TLS listener) |

Checks are deterministic and language-aware: every finding has an ID, a
severity and a remediation. When something cannot be determined safely, the
tool says so explicitly instead of guessing.

## Planned usage (v0.1)

> The commands below describe the intended v0.1 interface. They will work once
> the first release is published.

```bash
# Interactive first run — asks for host, credentials and config path
mqttaudit scan --wizard

# Scan from the command line, including the Mosquitto config file
mqttaudit scan --host 127.0.0.1 --config /etc/mosquitto/mosquitto.conf

# Full HTML report for a homeowner or a client
mqttaudit scan --host 192.168.1.10 \
  --config /etc/mosquitto/mosquitto.conf \
  --report report.html

# CI gate: fail on High or Critical findings, emit SARIF
mqttaudit scan --host broker.internal \
  --username audit --password-env MQTT_AUDIT_PASSWORD \
  --config ./mosquitto.conf \
  --format sarif --fail-on high

# Docker
docker run --rm --network host \
  ghcr.io/ulisesfsfs/mqttaudit scan --host 127.0.0.1
```

Docker tip: `--network host` works on Linux. On Docker Desktop, connect the
container to the broker's network instead.

### Exit codes (planned)

| Code | Meaning |
|---|---|
| `0` | Scan completed and no finding at or above `--fail-on` |
| `1` | At least one finding at or above `--fail-on` |
| `2` | Scan error, invalid arguments or unreadable configuration |

## Example remediation

A hardened Mosquitto configuration usually starts like this:

```conf
# /etc/mosquitto/mosquitto.conf

persistence true
persistence_location /var/lib/mosquitto/

# No anonymous clients
allow_anonymous false
password_file /etc/mosquitto/passwd
acl_file /etc/mosquitto/acl

# Plain MQTT bound to localhost only; TLS listener for the network
listener 1883 127.0.0.1
listener 8883
cafile   /etc/mosquitto/certs/ca.crt
certfile /etc/mosquitto/certs/server.crt
keyfile  /etc/mosquitto/certs/server.key
```

```conf
# /etc/mosquitto/acl

user sensor-temp
topic read home/living/temperature

user sensor-door
topic read home/hall/door

user panel
topic read home/#

user smart-lock
topic readwrite home/lock/#
```

`mqttaudit` adapts these snippets to the findings and topics it actually saw.
The examples above are illustrative; always review before applying them to a
production broker.

## Safety and authorized use

- **Only scan brokers you own or have explicit permission to test.**
- **Passive by default.** The tool connects and subscribes; it does not publish
  to device topics, change messages, or modify broker configuration.
- **Active mode is opt-in** (`--active`) and is restricted to dedicated,
  non-operational audit topics. It never writes to actuator topics.
- **Payloads are not collected by default.** Reports contain hostnames, topic
  names and finding evidence. Review reports before sharing them publicly.
- **Credentials are taken from environment variables, prompts or an env file**
  and are never written to reports or logs.

## Scope

`mqttaudit` is an audit and hardening assistant, not a penetration-testing
framework. It does not exploit vulnerabilities, brute-force credentials, or
fuzz brokers.

It also does **not** audit device firmware, Wi-Fi security, vendor clouds or
Zigbee/Thread radios. It focuses on the layer that connects them all: the MQTT
broker and its access configuration.

Initial targets:

- **Broker:** Eclipse Mosquitto 2.x (full protocol + config audit)
- **Other brokers:** protocol-level checks only, best effort (e.g. EMQX,
  HiveMQ CE, NanoMQ) — expanded based on real-world demand
- **Transports:** MQTT over TCP; TLS listeners supported
- **MQTT versions:** 3.1.1 and 5.0

## Status

`mqttaudit` is in **early development**. The repository currently contains the
project definition, the CLI scaffold, domain models and the planned check
catalogue; the scan engine is being built.

- [x] Problem definition, scope and v0.1 interface
- [x] Project scaffold: packaging, CLI skeleton (`scan`, `checks`), domain models, tests and CI
- [ ] Core scan engine (passive checks `MQTT-001`–`005`, `008`)
- [ ] Mosquitto configuration audit (`MQTT-007`)
- [ ] Opt-in active checks (`MQTT-006`)
- [ ] Terminal report + self-contained HTML report
- [ ] JSON and SARIF output, CI exit codes
- [ ] Docker image and PyPI release
- [x] Simulated smart-home lab (Docker Compose) for demos and tests
- [ ] CI test matrix with intentionally misconfigured brokers
- [ ] Home Assistant add-on with Ingress UI (v0.2)

### Roadmap

| Version | Scope |
|---|---|
| **v0.1** | CLI + HTML report, Mosquitto config audit, passive checks, active mode (opt-in), JSON/SARIF, Docker |
| **v0.2** | Home Assistant add-on with Ingress UI, richer remediation and topic inventory |
| **v0.3** | More brokers and config formats, additional checks driven by community feedback |

## How it will be tested

No physical IoT hardware is required: the MQTT broker is the object under audit,
and devices are just MQTT clients.

The simulated smart home lives in [`lab/`](lab/README.md). It provides:

- Mosquitto as the broker, with intentionally insecure and hardened profiles;
- simulated devices using `paho-mqtt` (temperature sensor, door sensor, smart
  lock actuator, energy meter) and a dashboard subscriber.

An optional Home Assistant container for visual demos and the full broker
configuration matrix are added as the checks land.

Unit and integration tests run against a matrix of broker configurations:

- anonymous access;
- authentication without ACLs;
- partial/overly broad ACLs;
- hardened configuration;
- TLS with self-signed and expired certificates.

Golden reports assert that every check detects what it should — and that
nothing is reported when the broker is properly configured.

## Contributing

The project is at an early stage and feedback is welcome:

- Open an issue with a broker scenario, a redacted `mosquitto.conf` or a check
  you would like to see.
- Home Assistant and smart-home users: testing against real-world setups (with
  permission) will shape the checks and remediation texts.
- Contributions will follow once the v0.1 codebase is published.

Please do not paste real credentials, private keys or unredacted topic data in
issues.

## License

[MIT](LICENSE) © Ulises Rabasa

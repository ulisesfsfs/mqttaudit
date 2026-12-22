---
name: New MQTT check
description: Add or modify a security check (MQTT-NNN) in mqttaudit following the catalogue, CheckResult/Finding contract, remediation, tests and docs conventions
---

# Adding or changing a check

Use this skill whenever you implement, change or review a security check
(`MQTT-NNN`) in mqttaudit.

## Before writing code

1. Read `src/mqttaudit/models.py` and `src/mqttaudit/checks/registry.py`. They
   are the source of truth for `CheckMeta`, `CheckResult`, `Finding`,
   `CheckMode`, `Severity` and the existing IDs.
2. Pick the check ID from the registry. Do not invent a new ID without adding
   its `CheckMeta` entry to the registry.
3. One check = one module under
   `src/mqttaudit/checks/<passive|active|config>/<slug>.py`. The module returns
   a `CheckResult`; it never prints, never writes reports and never talks to
   the terminal.

## Rules

- **Never turn "cannot determine" into `FAILED`.** A `FAILED` check requires at
  least one `Finding`. If there is nothing to evaluate (for example a config
  check without `--config`), return `CheckStatus.SKIPPED` with a clear
  `skip_reason`. Unexpected failures are `CheckStatus.ERROR` with an `error`
  message — and never include secrets in that message.
- **Every `Finding`** needs:
  - `check_id` and `severity` matching the registry entry;
  - a short, concrete `title`;
  - plain-language `impact` for the target audience (Home Assistant users,
    small integrators), not only for security specialists;
  - concrete `evidence` references: topic names, return codes, config file and
    line numbers, counts. No vague claims;
  - ready-to-apply `remediation` (a `mosquitto.conf` snippet, ACL example or
    command), consistent with what was actually observed.
- **No payloads and no secrets** in evidence, logs, exceptions or reports.
  Topic names and metadata only, unless the user explicitly opts in.
- **Passive by default.** Only `CheckMode.ACTIVE` checks may write to the
  broker, and the engine runs them only with `--active`. Active checks must
  never publish to operational or actuator topics; use only dedicated audit
  topics.
- **Say what was observed.** Write "3 retained topics visible", not
  speculation. When something is unknown, state the limitation.
- Keep remediation and shared helpers close to the check unless they are reused
  by more than one check.

## Tests

1. Unit tests for the check logic using fakes/fixtures (no network).
2. For checks that need a real broker or a real config file, add a fixture under
   `tests/fixtures/mosquitto/` (or the lab profile) and cover both the failing
   and the passing case.
3. Add a regression test for every bug fixed.
4. Run before finishing (ROS workaround on this machine):

   ```bash
   env -u PYTHONPATH .venv/bin/pytest -q
   env -u PYTHONPATH .venv/bin/ruff check .
   env -u PYTHONPATH .venv/bin/ruff format --check .
   ```

## Documentation

- If user-visible behaviour changes, update the check table in `README.md` and
  add an entry under `CHANGELOG.md` → `Unreleased`.
- When `docs/checks.md` exists, keep the check page in sync (what is detected,
  why it matters, how to fix it).
- Keep the README honest: do not document commands or checks that are not
  implemented yet.

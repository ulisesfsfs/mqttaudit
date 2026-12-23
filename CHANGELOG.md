# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial project scaffold: packaging, CLI skeleton (`scan`, `checks`), domain
  models, planned check catalogue, tests and CI workflow.
- Simulated smart-home lab in `lab/`: insecure and hardened Mosquitto profiles
  with simulated paho-mqtt devices (temperature sensor, door sensor, energy
  meter, smart lock and dashboard panel).
- Agent skills: `nuevo-check` (check conventions) and `lab-smarthome` (lab
  operation and extension).

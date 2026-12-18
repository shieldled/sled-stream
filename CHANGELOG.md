# Changelog

All notable changes to sled-stream are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `sled-stream run`: streams a video file, URL, camera (`cam:`), screen capture
  (`screen`) or test pattern (`test:`) to a ShieldLED device over ShieldNet.
  ffmpeg decodes and scales the source to a canvas; each frame, the colour
  under each LED is sent. Only the newest frame is sent, a lost session is
  reconnected for up to 30 seconds, and Ctrl+C blanks the LEDs and restores the
  device's mode.
- Layout files in TOML: the canvas, the device, colour (gamma, brightness,
  white extraction for RGBW) and segments of type `matrix`, `line` and
  `points` (inline or from a CSV), on any output and LED offset.
- `sled-stream discover`, `check` and `preview` (an SVG drawing of the
  mapping, with the data path, LED numbers and outputs).
- `--emulate`: streams to an emulated device on this machine, with no hardware.
- Documentation in `docs/`: a six-step tutorial and references for the
  mapping, the configuration and the command line.
- Examples in `examples/`, including a 241-LED ring disc.
- Tests, built on pyshieldnet 1.0 or newer.

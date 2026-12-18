# sled-stream

Stream video to a ShieldLED device, such as the ESP32-S3 reference board, over
ShieldNet. ffmpeg decodes the video and scales it to a small *canvas*; a mapping places
every LED on that canvas; each frame, the colour under each LED is sent to the device
with [pyshieldnet](https://pypi.org/project/pyshieldnet/).

- **Sources:** video files, URLs (HTTP, RTSP, …), V4L2 cameras, X11 screen capture and
  built-in test patterns. Anything ffmpeg opens.
- **LED mapping:** matrices (serpentine or not, any corner, rows or columns), lines and
  arbitrary point lists, on any output and LED offset, checked against the device.
- **Colour:** gamma, brightness, and white extraction for RGBW strips.
- **Low latency:** only the newest decoded frame is sent; a slow network never queues
  frames up.

![Four 16 x 16 panels on two outputs, as sled-stream preview draws them](docs/img/wall.svg)

## Install

You need Linux, Python 3.10 or newer and ffmpeg:

```sh
sudo apt install ffmpeg
git clone https://github.com/shieldled/sled-stream.git && cd sled-stream
python3 -m venv .venv && . .venv/bin/activate
pip install .                    # pulls pyshieldnet and numpy from PyPI
```

## Quick start

1. **Find the device.**

   ```sh
   sled-stream discover
   ```

   ```
   <label>              <address>:<port>   <mDNS instance (UUID)>                 <service> caps=<caps>
   ```

   mDNS does not cross routers. If the device is on another subnet, put its address and
   instance in the configuration instead (see [Setting up](docs/tutorial/1-setup.md#tell-sled-stream-which-device)).

2. **Save the installation's ShieldNet PSK** (the 64 hex digits given to the device at
   provisioning) in a file only you can read:

   ```sh
   install -m 600 /dev/null psk.hex && $EDITOR psk.hex
   ```

3. **Write a configuration.** Start from one in [`examples/`](examples/), for instance
   [`wall.toml`](examples/wall.toml): four 16 × 16 panels in a 32 × 32 wall, chained in
   pairs on outputs 0 and 1.

4. **Check it, and look at it.**

   ```sh
   sled-stream check examples/wall.toml --leds 512
   sled-stream preview examples/wall.toml -o mapping.svg --leds 512
   ```

   `--leds` is the LEDs per output configured on the device (default 1024).

5. **Stream.**

   ```sh
   sled-stream run examples/wall.toml video.mp4 --loop
   sled-stream run examples/wall.toml cam:0
   sled-stream run examples/wall.toml screen
   sled-stream run examples/wall.toml test:bars
   ```

   Ctrl+C stops, blanks the LEDs and puts the device back in the mode it was in.

No hardware yet? Add `--emulate` (with `--strips`, `--leds` and `--rgbw`) to stream to
an emulated device on this machine.

## Sources

| Source | Example | Notes |
|---|---|---|
| File or URL | `clip.mp4`, `rtsp://cam/stream` | Played at its own pace (`--no-realtime` to decode flat out); `--loop` repeats a file |
| Camera | `cam:0`, `cam:/dev/video2` | V4L2 |
| Screen | `screen`, `screen::0.0+1920,0` | X11 (`x11grab`); under Wayland only XWayland windows are captured |
| Test pattern | `test:bars`, `test:testsrc`, `test:mandelbrot`, `test:life`, `test:rgb`, `test:color=orange` | Built into ffmpeg |

## Documentation

New to sled-stream? Follow the **[tutorial](docs/README.md#tutorial)**, from installing
to mapping a whole installation:

1. [Setting up](docs/tutorial/1-setup.md)
2. [Your first mapping: a strip](docs/tutorial/2-first-mapping.md)
3. [Mapping a panel](docs/tutorial/3-panels.md)
4. [Bigger layouts](docs/tutorial/4-bigger-layouts.md)
5. [Video and colour](docs/tutorial/5-video-and-colour.md)
6. [Running a show](docs/tutorial/6-running.md)

Reference: [mapping](docs/reference/mapping.md) (every mapping option, with diagrams),
[configuration](docs/reference/configuration.md), [command line](docs/reference/cli.md).

## Development

```sh
pip install -e '.[test]'
pytest
```

The tests include an end-to-end run against pyshieldnet's emulated device; they need
ffmpeg and a non-loopback IPv4 interface.

## License

Apache License 2.0, see [LICENSE](LICENSE). Copyright (c) 2025-2026 BlackShield LDA.

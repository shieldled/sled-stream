# 241-LED ring disc

Video on a WS2812B 5050 ring disc: nine concentric rings of 1, 8, 12, 16, 24, 32, 40,
48 and 60 LEDs (241 in all, 172 mm across), chained into one strip on one device output.

| File | |
|---|---|
| `ring241.toml` | sled-stream configuration: canvas, device, colour and the ring segment |
| `ring241.csv` | The mapping: one `x,y` per LED, in data order |
| `ring241.py` | Streams video with the mapping; its flags describe how the disc is wired |
| `make_demo.py` | Renders `demo.mp4`, an animation made for the disc |
| `media/` | The photos and clip below |

<p>
  <img src="media/disc-rings.jpg" width="49%" alt="The ring disc on its stand showing concentric coloured rings, wired to the ShieldLED ESP32-S3 reference board on a cutting mat">
  <img src="media/disc-colour.jpg" width="49%" alt="The ring disc showing large blocks of orange, cyan, magenta and white, driven by the reference board in front of it">
</p>

<a href="media/disc-clip.mp4"><img src="media/disc-clip.jpg" width="240" alt="Close-up of the ring disc showing a spinning colour spiral; links to a 30-second clip"></a>

The disc on its stand, driven by the [ShieldLED ESP32-S3 reference board](https://github.com/shieldled/reference-board)
over Wi-Fi. Select the close-up for a 30-second clip.

## Running it

From the sled-stream checkout, with ffmpeg installed:

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install .                                   # sled-stream, pyshieldnet, numpy
cd examples/ring241
```

Then, in this folder:

1. **Key.** Put the device's ShieldNet PSK (64 hex digits) in `psk.hex`, readable only
   by you. It is git-ignored.

   ```sh
   install -m 600 /dev/null psk.hex && $EDITOR psk.hex
   ```

2. **Device.** Uncomment `address` in `[device]` of `ring241.toml` and set it to the device's IPv4
   address. The device is then found by mDNS on that address, so this machine must be
   on the same LAN; across routers, add `instance` too (`sled-stream discover` on the
   device's LAN prints it).

3. **Wiring check.** A test pattern must show its top at 12 o'clock and its left on the
   left; if not, see [Checking the wiring](#checking-the-wiring).

   ```sh
   python ring241.py ring241.toml test:testsrc
   ```

4. **Demo.** Render the animation once, then play it on a loop:

   ```sh
   python make_demo.py
   python ring241.py ring241.toml demo.mp4 --loop
   ```

Ctrl+C stops, blanks the disc and puts the device back in the mode it was in.

## The mapping

The rings are 10 mm apart. Ring *k* (0 = the centre LED) sits at radius 2*k* around
(16, 16) on a 33 × 33 canvas, so the 60-LED ring touches the canvas edges and LEDs on
every ring are about 1.6 canvas pixels apart.

The CSV assumes this wiring:

- data enters at the 60-LED ring and works inward, ending at the centre LED;
- every ring runs clockwise, seen from the LED side;
- every ring's first LED is at 12 o'clock.

The product listing does not document the wiring, so check it before a show (below).

## Hardware

Connect the disc's DIN to output 0, or pass `--output N`. The output must have at least
241 LEDs configured on the device. `psk_file` and the `[device]` keys are in the
[configuration reference](../../docs/reference/configuration.md).

Power the disc from its own 5 V supply. At full white it draws about 14 A, so
`ring241.toml` sets `brightness = 0.5`.

## Streaming

```sh
python ring241.py ring241.toml clip.mp4 --loop
python ring241.py ring241.toml cam:0
python ring241.py ring241.toml test:testsrc --emulate     # no hardware
```

The source is anything sled-stream takes: files, URLs, cameras, `screen`, `test:<name>`.
`--fps`, `--loop`, `--duration`, `--no-realtime`, `--keep-last` and `--same-host` work
as in `sled-stream run`. Ctrl+C blanks the LEDs and restores the device's mode.

With the default wiring, `sled-stream run ring241.toml clip.mp4` does the same.

## Demo animation

`make_demo.py` renders a 64-second, 30 fps animation for the disc (needs ffmpeg and
numpy, both already there for sled-stream):

```sh
python make_demo.py                       # demo.mp4, 264 x 264, about a minute to render
python ring241.py ring241.toml demo.mp4 --loop
```

Eight scenes crossfade into each other, each showing something a ring disc does well:

| Time | Scene | |
|---|---|---|
| 0:00 | Rainbow spiral | Three hue arms turning, with pulses running outward |
| 0:08 | Ripples | Rings of colour born at the centre and spreading to the edge |
| 0:16 | Plasma | Smooth, full-colour motion over the whole disc |
| 0:24 | Pinwheel | Six solid blades that twist and untwist: hard edges and saturated colour |
| 0:32 | Orbiting blobs | Five coloured blobs that orbit and merge |
| 0:40 | Kaleidoscope | Eight-fold symmetry, rotating |
| 0:48 | Hyperspace | Streaks flying out from the centre |
| 0:56 | Finale | Rainbow vortex with white shockwaves on a 75 bpm beat, fading to black |

The picture is square and centred on the disc, and black outside it. `--size` sets the
frame size, `-o` the file.

## Checking the wiring

Stream a picture with an obvious top and left, such as `test:testsrc`:

```sh
python ring241.py ring241.toml test:testsrc
```

| What you see | Flag |
|---|---|
| The rings are scrambled: the centre shows what belongs on the edge | `--inner-first` |
| The picture is mirrored left to right | `--ccw` |
| The picture is rotated | `--start-angle DEG`, where the first LED of each ring sits, clockwise from 12 o'clock |

Once it looks right, write the CSV for that wiring so plain `sled-stream` uses it too:

```sh
python ring241.py --inner-first --write-csv ring241.csv
```

`sled-stream preview ring241.toml test:testsrc -o ring241.svg --strips 1 --leds 256`
draws the mapping with LED numbers and the data path.

## Other options

| Flag | Default | |
|---|---|---|
| `--output N` | `0` | Device output the disc is on |
| `--start N` | `0` | First LED of the disc on that output |
| `--emulate` | | Stream to an emulated device on this machine (`--strips`, `--leds`, `--rgbw`) |

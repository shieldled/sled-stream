# 2. Your first mapping: a strip

A mapping tells sled-stream where each LED is, so it can light each one with the colour
of the video at that spot. This step maps the simplest layout there is, one strip, and
introduces the ideas every mapping uses.

## The canvas

sled-stream does not work on the full-size video. ffmpeg first scales every frame down
to a small picture, the **canvas**, whose size you choose. Then each LED is given a
position on the canvas, and takes the colour of the canvas at that position.

```
 video, 1920 x 1080          canvas, 60 x 1                 60 LEDs
 ┌──────────────────┐        ┌────────────────────┐         ● ● ● ● ● … ●
 │                  │  ───►  │■■■■■■■■■■■■■■■■■■■■│  ───►   one LED per canvas pixel
 │                  │ ffmpeg └────────────────────┘
 └──────────────────┘ scales
```

Scaling down averages the video: each canvas pixel is the mean colour of its share of
the picture. A good canvas has about one pixel per LED.

## Coordinates

Positions on the canvas are `[x, y]`: x counts pixels to the right, y counts pixels
down, both from 0. `[0, 0]` is the centre of the top-left pixel; on a 60 × 1 canvas,
`[59, 0]` is the centre of the right-most one.

## The configuration

[`examples/strip.toml`](../../examples/strip.toml) maps a 60-LED strip on the device's
first output:

```toml
[canvas]
width = 60
height = 1
fit = "stretch"        # squash the whole picture into 60 x 1

[device]
psk_file = "psk.hex"   # plus label, or address and instance, as in step 1

[[segment]]
name = "strip"
type = "line"
output = 0
count = 60
from = [0, 0]
to = [59, 0]
```

- `[canvas]` sets the canvas size. `fit = "stretch"` scales the video to it, ignoring
  its shape; the other fits are covered in [step 5](5-video-and-colour.md).
- Each `[[segment]]` describes a run of LEDs. This one is a `line`: `count` LEDs evenly
  spaced from `from` to `to`, starting with the first LED of output 0.

The double brackets matter: `[[segment]]` can appear many times, once per run of LEDs.

## Check it

Before anything reaches the LEDs, have sled-stream check the configuration:

```sh
sled-stream check examples/strip.toml --leds 60
```

```
canvas 60 x 1 (stretch), device 4 x 60, 60 LEDs mapped
  strip            line    output 0 LEDs 0..59 (60), x 0..59 y 0..0
```

`--strips` and `--leds` (4 and 1024 by default) stand for the device's outputs and LEDs
per output, as set on its control page. `check` catches the usual mistakes: a segment on
an output the device does not have, more LEDs than an output has, an LED used twice, or
an LED placed off the canvas. When streaming, the same checks run against the real
device.

## Look at it

`preview` draws the mapping as an SVG diagram, which any web browser opens:

```sh
sled-stream preview examples/strip.toml -o strip.svg --leds 60
```

![a 60-LED strip](../img/strip.svg)

How to read it:

- The grey area is the canvas, with its pixel coordinates along the top and left.
- Each circle is an LED. The line joins them in the order the data reaches them, and
  the arrows show that direction.
- Filled circles carry the LED's number on its output (0 is the first LED after the
  board). Not every LED is numbered, only enough to follow the path.
- The **out 0** tag points at the LED where the cable from the board's output 0
  enters.
- Each output has its own colour, and the legend below lists every segment.

Add a source to see the video's first frame under the LEDs:
`sled-stream preview examples/strip.toml test:testsrc -o strip.svg --leds 60`.

## Stream it

```sh
sled-stream run examples/strip.toml test:testsrc
```

The strip should show the test picture's colour bars, moving. If they run the wrong
way, the strip's first LED is at the other end: swap `from` and `to`.

## When the strip is not straight

A `line` does not have to follow a row of the canvas. On a 16 × 16 canvas, a strip
along the diagonal is:

```toml
[canvas]
width = 16
height = 16

[[segment]]
type = "line"
output = 0
count = 30
from = [0, 0]
to = [15, 15]
```

Here 30 LEDs share 16 pixels of diagonal, so most LEDs fall between pixel centres.
sled-stream then blends the four nearest pixels (bilinear interpolation), and the
colour moves smoothly from LED to LED.

**Next:** [Mapping a panel](3-panels.md)

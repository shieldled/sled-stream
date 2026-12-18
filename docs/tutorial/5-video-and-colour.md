# 5. Video and colour

With the mapping right, this step is about the picture itself: where it comes from,
how it is fitted to your layout, how fast it plays, and how it looks on LEDs.

## Sources

The source comes after the configuration on the command line, or as `source` in a
`[stream]` table:

```sh
sled-stream run my-layout.toml clip.mp4
```

| Source | Written as | Notes |
|---|---|---|
| A video file | `clip.mp4`, `/media/show.mkv` | Any format ffmpeg reads. Plays at its own speed; `--loop` repeats it |
| A stream | `http://…/live.m3u8`, `rtsp://camera/stream` | Anything ffmpeg opens |
| A camera | `cam:0`, `cam:/dev/video2` | Video4Linux cameras and capture cards |
| The screen | `screen`, `screen::0.0+1920,0` | X11 screen capture. `:0.0+1920,0` captures display `:0.0` from x = 1920, for a second monitor. Under Wayland only X11 windows are captured |
| A test pattern | `test:bars`, `test:testsrc`, `test:rgb`, `test:mandelbrot`, `test:life`, `test:color=orange` | Built into ffmpeg; `color=` takes a colour name or a hex value such as `0x20a0ff` |

```toml
[stream]
source = "/media/show.mp4"
loop = true
```

## Fitting the picture to the canvas

Your canvas rarely has the shape of the video. `fit` in `[canvas]` decides what
happens:

```
 video 16:9                cover (default)          contain                 stretch
 ┌────────────────┐        ┌────────┐               ┌────────┐              ┌────────┐
 │                │        │ centre │               │▒▒▒▒▒▒▒▒│              │squashed│
 │      ☺         │  ───►  │  crop  │               │ whole  │              │  ☺     │
 │                │        │   ☺    │               │  ☺     │              │ whole  │
 └────────────────┘        └────────┘               │▒▒▒▒▒▒▒▒│              └────────┘
                                                    └────────┘
```

- `cover` fills the canvas and crops what overflows, keeping proportions. Best for
  most layouts.
- `contain` shows the whole picture, with black bars where it does not fill.
- `stretch` fills the canvas by distorting the picture. Right for strips and other
  layouts that are nothing like the video's shape, such as one row of LEDs.

## Choosing the canvas size

Use about one canvas pixel per LED in each direction: a 32 × 32 panel wants a 32 × 32
canvas. Scaling down averages the video over each pixel, which is what you want an LED
to show: the colour of its area, not a single sharp dot.

A canvas much finer than the LEDs makes each LED pick one small spot of the picture,
which flickers on detailed video. A much coarser one blurs the picture across LEDs.

## Frame rate

```toml
[stream]
fps = 30
```

ffmpeg converts the video to this rate, by repeating or dropping frames. Higher is
smoother, up to what the strips can show: on the reference board, outputs of 1024
LEDs refresh about 32 times a second, shorter ones faster. See
[Running a show](6-running.md#the-devices-limits) for the numbers. `--fps` on the
command line overrides it.

## Colour

```toml
[color]
gamma = 2.2
brightness = 0.6
white = "off"
```

### `gamma`

Video is encoded for screens, which do not respond to brightness the way LEDs do. Sent
as is, dark and middle tones look washed out on LEDs. A gamma of 2.2 corrects that: dim
colours get dimmer, and the picture regains its contrast. Use 1.0 to send the video's
values unchanged; try 2.5–2.8 if dark scenes still look too bright.

### `brightness`

Scales everything, from 0 (off) to 1 (full). It is applied after gamma, so halving it
halves the light. The device has its own brightness setting (on its control page), and
both apply; lowering either also lowers the current the LEDs draw.

### `white`, for RGBW strips

RGBW LEDs have a separate white LED, cleaner and more efficient than mixing red, green
and blue. With `white = "min"`, sled-stream takes the grey part of each colour, the
smallest of its red, green and blue, and sends it to the white LED instead:

```
 colour (200, 150, 100)  →  R 100, G 50, B 0, W 100
```

On an RGB device the setting has no effect.

**Next:** [Running a show](6-running.md)

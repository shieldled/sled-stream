# Mapping reference

A mapping is the list of `[[segment]]` tables in a configuration. Each segment places a
run of consecutive LEDs, on one output of the device, on the canvas. This page
describes every option and the rules sled-stream applies. For a gentler introduction,
follow the [tutorial](../tutorial/2-first-mapping.md).

## The canvas and its coordinates

Every frame of the video is scaled by ffmpeg to the canvas (`[canvas] width` ×
`height`, see [fit](configuration.md#canvas)). LED positions are canvas coordinates:

```
          x →
        0     1     2     3
      ┌─────┬─────┬─────┬─────┐
 y  0 │  •  │  •  │  •  │  •  │      • = pixel centre, e.g. (2, 1)
 ↓    ├─────┼─────┼─────┼─────┤
    1 │  •  │  •  │  ◉  │  •  │      ◉ = (2, 1)
      ├─────┼─────┼─────┼─────┤
    2 │  •  │  •  │  •  │  •  │      ○ = (0.5, 2.5): between four pixels
      └─────┴──○──┴─────┴─────┘
```

- x grows to the right and y downwards, from 0.
- Whole numbers are pixel centres. `(0, 0)` is the centre of the top-left pixel and
  `(width − 1, height − 1)` the centre of the bottom-right one.
- Positions may be fractional. Every LED must satisfy `0 ≤ x ≤ width − 1` and
  `0 ≤ y ≤ height − 1`; a position outside is an error.

### Sampling

- An LED exactly on a pixel centre takes that pixel's colour.
- An LED between centres takes a blend of the four surrounding pixels, weighted by
  distance (bilinear interpolation). An LED at `(0.5, 2.5)` above gets a quarter of
  each of pixels (0, 2), (1, 2), (0, 3) and (1, 3), where they exist; at the canvas
  edge the nearest pixels are used.
- Before that, ffmpeg's area scaling has already averaged the video into canvas
  pixels, so each pixel is the mean colour of its part of the picture.

## How a segment addresses LEDs

| Key | Default | |
|---|---|---|
| `type` | required | `"matrix"`, `"line"` or `"points"` |
| `output` | required | The device output, from 0 |
| `start` | `0` | The segment's first LED on that output |
| `reverse` | `false` | Reverse the segment's LED order |
| `name` | `"segment N"` | Used in messages, `check` and errors |

A segment with `n` LEDs covers LEDs `start` to `start + n − 1` of its output. The type
decides `n` and the position of each of those LEDs, in order: the first position goes
to LED `start`, the second to `start + 1`, and so on.

### The device's frame

The device takes one frame for all outputs, output after output. With `N` LEDs per
output (the length set on the device), LED `i` of output `s` is pixel `s × N + i` of
the frame:

```
 frame:  [ output 0: 0 … N−1 ][ output 1: N … 2N−1 ][ output 2 … ][ output 3 … ]
```

sled-stream reads the number of outputs and `N` from the device when it connects, so
one configuration works for any length the device is set to, as long as every segment
fits. Pixels that no segment covers are sent black.

### `reverse`

`reverse = true` reverses the order of the segment's positions: LED `start` takes the
last position and LED `start + n − 1` the first. On a matrix, this is the same as
starting the strip at the opposite end of its path:

```
 rows, top-left, serpentine          the same, reverse = true
  0  1  2  3                          11 10  9  8
  7  6  5  4                           4  5  6  7
  8  9 10 11                           3  2  1  0
```

## `matrix`

A grid of `width × height` LEDs, as on LED panels.

| Key | Default | |
|---|---|---|
| `width` | required | LEDs across, ≥ 1 |
| `height` | required | LEDs down, ≥ 1 |
| `x`, `y` | `0` | Canvas position of the grid's top-left corner |
| `scale` | `1` | Canvas pixels per LED, > 0 |
| `origin` | `"top-left"` | The corner holding LED 0: `top-left`, `top-right`, `bottom-left`, `bottom-right` |
| `order` | `"rows"` | `rows`: the strip runs along a row, then the next row. `columns`: down (or up) a column, then the next column |
| `serpentine` | `false` | `true`: every other row (or column) runs in the opposite direction, as when a strip zig-zags. `false`: every row starts at the same side |

The matrix has `width × height` LEDs.

### Position of each LED

The LED in grid column `c` and row `r` (both from 0, counted from the grid's top-left,
whatever the origin) is placed at the centre of its cell:

```
 x = x₀ + (c + 0.5) × scale − 0.5
 y = y₀ + (r + 0.5) × scale − 0.5
```

With `scale = 1` this is simply `(x₀ + c, y₀ + r)`: one LED per canvas pixel. With
`scale = 2`, the cell for column 0 covers canvas pixels 0 and 1 and its LED sits
between them, at 0.5, taking their average. With `scale = 4`, LED 0 sits at 1.5, in
the middle of pixels 0 to 3, and blends pixels 1 and 2.

`x` and `y` may be fractional, to place a grid between pixels.

### LED order: all combinations

The LED numbers of a 4 × 3 matrix (`width = 4`, `height = 3`) for each `origin`,
`order` and `serpentine`. The number is the LED's position along the strip, from
`start`:

Four of them drawn by `sled-stream preview` (the dashed lines are the runs back to the
start of the next row):

![four ways to wire a 4 x 4 panel](../img/wiring.svg)

**`serpentine = false`**

`order = "rows"`

```
top-left      top-right     bottom-left   bottom-right
 0  1  2  3    3  2  1  0    8  9 10 11   11 10  9  8
 4  5  6  7    7  6  5  4    4  5  6  7    7  6  5  4
 8  9 10 11   11 10  9  8    0  1  2  3    3  2  1  0
```

`order = "columns"`

```
top-left      top-right     bottom-left   bottom-right
 0  3  6  9    9  6  3  0    2  5  8 11   11  8  5  2
 1  4  7 10   10  7  4  1    1  4  7 10   10  7  4  1
 2  5  8 11   11  8  5  2    0  3  6  9    9  6  3  0
```

**`serpentine = true`**

`order = "rows"`

```
top-left      top-right     bottom-left   bottom-right
 0  1  2  3    3  2  1  0    8  9 10 11   11 10  9  8
 7  6  5  4    4  5  6  7    7  6  5  4    4  5  6  7
 8  9 10 11   11 10  9  8    0  1  2  3    3  2  1  0
```

`order = "columns"`

```
top-left      top-right     bottom-left   bottom-right
 0  5  6 11   11  6  5  0    2  3  8  9    9  8  3  2
 1  4  7 10   10  7  4  1    1  4  7 10   10  7  4  1
 2  3  8  9    9  8  3  2    0  5  6 11   11  6  5  0
```

How to read a combination: start at `origin`; run along the first row (`rows`) or
column (`columns`) away from that corner; then move to the next row or column, away
from the origin's side. With `serpentine`, each run starts where the previous one
ended; without it, each run starts at the same side as the first.

### Rotated and mirrored panels

Describe a panel as it is mounted, not as it was made:

| Mounting | Effect on the description |
|---|---|
| Rotated 90° clockwise | `rows` ↔ `columns`; the origin moves one corner clockwise (`top-left` → `top-right` → `bottom-right` → `bottom-left`); `width` and `height` swap |
| Rotated 180° | The origin moves to the opposite corner |
| Mounted face down (seen mirrored) | The origin moves to the corner across the vertical axis (`top-left` ↔ `top-right`) |

## `line`

`count` LEDs evenly spaced along a straight line.

| Key | |
|---|---|
| `count` | Number of LEDs, ≥ 1 |
| `from` | `[x, y]`: position of the first LED |
| `to` | `[x, y]`: position of the last LED |

LED `k` (from 0) is at `from + (to − from) × k / (count − 1)`: both ends are included,
and the spacing is `length / (count − 1)`. With `count = 1`, the only LED is at
`from`.

The line may go in any direction, including diagonals and right to left. LEDs closer
together than one canvas pixel blend neighbouring pixels; LEDs further apart skip
pixels (the area scaling has averaged them in already, so no detail is lost below the
canvas's own resolution).

## `points`

One position per LED, in LED order: for rings, letters, irregular or measured layouts.

| Key | |
|---|---|
| `points` | `[[x, y], [x, y], …]` in the configuration |
| `file` | Instead of `points`: a CSV file, relative to the configuration file |

Give exactly one of the two. The segment has as many LEDs as positions.

The CSV file holds one `x,y` per line (a `;` also separates). Everything after a `#`
is a comment, blank lines are skipped, and so is one header line before the first
position. Anything else that is not two numbers is an error, reported with its line
number:

```
# installation front, measured in cm and divided by 5
x,y
0,12.4
1.8,12.1
3.6,11.7
```

Two LEDs may share a position (they show the same colour); only the same LED appearing
in two segments is an error.

## Validation

When a configuration is loaded, every key is checked for type and range, and unknown
keys are refused. When the mapping is compiled against a geometry, the device's when
streaming or `--strips`/`--leds` with `check` and `preview`, sled-stream also checks
that:

| Rule | Error |
|---|---|
| The output exists | `output 4 does not exist (the device has outputs 0..3)` |
| The segment fits on the output | `LEDs 1000..1063 on output 0, but outputs have 1024 LEDs` |
| Every LED is on the canvas | `LED 7 at (32, 4) is off the 32 x 32 canvas` |
| No LED is mapped twice | `LED 64 of output 0 is also mapped by left panel` |
| A full frame fits the device's largest message | `a frame of … needs … bytes; the device takes at most …` |

## Worked example

A shop window: a 32 × 16 panel built from two 32 × 8 panels chained on output 0 (the
lower one mounted upside down), a 120-LED strip along the bottom on output 1 running
right to left, and a 24-LED ring in the top-right corner on output 2.

```toml
[canvas]
width = 48
height = 18

[[segment]]
name = "upper panel"
type = "matrix"
output = 0
width = 32
height = 8
serpentine = true

[[segment]]
name = "lower panel"            # mounted upside down: its first LED is bottom-right
type = "matrix"
output = 0
start = 256                     # after the upper panel's 32 x 8 LEDs
y = 8
width = 32
height = 8
origin = "bottom-right"
serpentine = true

[[segment]]
name = "floor strip"
type = "line"
output = 1
count = 120
from = [47, 17]                 # starts at the right
to = [0, 17]

[[segment]]
name = "ring"
type = "points"
output = 2
file = "ring24.csv"             # positions around (40, 6)
```

```sh
sled-stream check window.toml --leds 512
sled-stream preview window.toml -o window.svg --leds 512
```

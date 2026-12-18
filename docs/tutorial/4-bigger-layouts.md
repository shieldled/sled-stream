# 4. Bigger layouts

Real installations combine several panels and strips, on several outputs. This step
covers putting segments side by side, sharing an output between several pieces,
scaling, and layouts that are not grids at all.

## How LEDs are addressed

The device has several outputs (four on the reference board), each driving a chain of
LEDs. A segment's `output` picks the chain, and `start` the first LED of the segment on
it:

```
 output 0:  [ LED 0 … LED 63 ][ LED 64 … LED 127 ][ … unused … ]
              segment A          segment B
              start = 0          start = 64
```

LEDs that no segment covers stay dark. Every LED can belong to only one segment; if two
segments claim the same LED, `check` says which.

## Panels chained on one output

Panels are usually chained: the data leaves one panel's last LED and enters the next
panel's first, so they share an output. Give the second panel a `start` equal to the
number of LEDs before it, and move it on the canvas with `x` and `y`.

[`examples/chain.toml`](../../examples/chain.toml) chains two 16 × 16 panels side by
side on output 0:

```toml
[canvas]
width = 32
height = 16

[[segment]]
name = "left"
type = "matrix"
output = 0
start = 0
width = 16
height = 16
order = "columns"
serpentine = true

[[segment]]
name = "right"
type = "matrix"
output = 0
start = 256          # after the left panel's 16 x 16 = 256 LEDs
x = 16               # 16 pixels to the right
width = 16
height = 16
order = "columns"
serpentine = true
```

![two 16 x 16 panels chained on output 0](../img/chain.svg)

Read the diagram from the **out 0** tag, where the cable from the board's output 0
enters: LED 0, top-left. The strip runs down the first column, up the second, and so
on (the arrows). The numbers are LED positions on the output. The left panel ends with
LED 255 at its top-right corner, right beside the right panel's first LED, 256, where
the short cable between the two panels goes.

Why `order = "columns"`? Mounted side by side, a panel whose strip zig-zags down and up
its columns ends at the top-right corner, next to the following panel. A panel that
zig-zags along its rows would end at its bottom-left corner after 16 rows, and need a
long cable back across. Describe the panels the way they are wired and mounted; check
the arrows on the back of yours.

`x` and `y` are the canvas position of the matrix's top-left corner, whatever its
`origin`: `origin` only says where the strip starts within the matrix.

## Several outputs

The board drives up to four chains at once, one per output, and a long chain takes
longer to refresh (see [the device's limits](6-running.md#the-devices-limits)). Splitting
a large wall over outputs keeps the frame rate up.

[`examples/wall.toml`](../../examples/wall.toml) builds a 32 × 32 wall from four
16 × 16 panels: the top pair chained on output 0, the bottom pair on output 1. Each
output starts again at LED 0:

```toml
[canvas]
width = 32
height = 32

[[segment]]
name = "A"
type = "matrix"
output = 0
start = 0
width = 16
height = 16
order = "columns"
serpentine = true

[[segment]]
name = "B"
type = "matrix"
output = 0
start = 256
x = 16
width = 16
height = 16
order = "columns"
serpentine = true

[[segment]]
name = "C"
type = "matrix"
output = 1          # a second chain, on the next output
start = 0
y = 16              # 16 rows down
width = 16
height = 16
order = "columns"
serpentine = true

[[segment]]
name = "D"
type = "matrix"
output = 1
start = 256
x = 16
y = 16
width = 16
height = 16
order = "columns"
serpentine = true
```

![a 2 x 2 wall of 16 x 16 panels on two outputs](../img/wall.svg)

Each output has its own colour and its own **out** tag. Both outputs carry 512 LEDs,
so the device must be set to at least 512 LEDs per output:

```sh
sled-stream check examples/wall.toml --leds 512
```

## Panels with a coarser grid than the canvas

`scale` makes each LED of a matrix cover a block of canvas pixels. A 16 × 16 panel with
`scale = 4` covers 64 × 64 canvas pixels, and each LED takes the colour at the centre
of its 4 × 4 block. This is useful to combine a coarse panel with a finer one on the
same canvas:

```toml
[canvas]
width = 64
height = 64

[[segment]]
name = "coarse panel"
type = "matrix"
output = 0
width = 16
height = 16
scale = 4
serpentine = true
```

## Strips hung as columns

Long strips hung side by side make a picture of a few columns and many rows.
[`examples/strips.toml`](../../examples/strips.toml) hangs four 1000-LED strips, each
running from the floor up:

```toml
[canvas]
width = 4
height = 250
fit = "stretch"

[[segment]]
name = "strip 0"
type = "line"
output = 0
count = 1000
from = [0, 249]  # bottom of column 0
to = [0, 0]      # top

# ... strips 1 to 3 in columns 1 to 3
```

Each strip has 1000 LEDs over 250 canvas rows, four LEDs per row; the interpolation
blends between rows. A taller canvas (`height = 1000`) gives each LED its own pixel,
at the cost of more work per frame for ffmpeg. Either way works.

## Any shape: point lists

For layouts that are not lines or grids (rings, letters, a strip following a wall),
list every LED's position. [`examples/ring.toml`](../../examples/ring.toml) places a
60-LED ring from a CSV file:

```toml
[canvas]
width = 33
height = 33

[[segment]]
name = "ring"
type = "points"
output = 0
file = "ring.csv"
```

```
# 60 LEDs in a circle of radius 14 around (16, 16), clockwise from the top
x,y
16.000,2.000
17.463,2.077
18.911,2.307
...
```

![a 60-LED ring placed from a CSV file](../img/ring.svg)

The file has one `x,y` per LED, in LED order. Comments and a header line are allowed.
For a few LEDs, list them in the configuration instead:

```toml
[[segment]]
type = "points"
output = 2
points = [[0, 0], [4, 0], [8, 0], [8, 4], [8, 8]]
```

To build the list for a real installation, measure or export the LED positions (from a
drawing, a CAD model, a photo), then scale them so the layout fits the canvas. The
canvas only needs enough pixels that neighbouring LEDs do not land on the same one.

## A strip wired the other way

`reverse = true` reverses the order of a segment's LEDs: its first LED takes the last
position and the other way round. It works on any segment type, and is the quickest
fix for a strip or a point list that runs backwards.

## Putting it together

A configuration can mix all of these: panels, lines and point lists, on any outputs,
anywhere on one canvas. Run `check` after every change; it lists each segment with its
LEDs and where it lies on the canvas, and `preview` shows the result.

The [mapping reference](../reference/mapping.md) describes every option in detail.

**Next:** [Video and colour](5-video-and-colour.md)

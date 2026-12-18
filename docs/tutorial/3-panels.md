# 3. Mapping a panel

An LED panel is one long strip folded into a grid. To show a picture on it, sled-stream
needs to know where the strip starts and which way it folds. This step maps a 16 × 16
panel and shows how to find out how yours is wired.

## A matrix segment

[`examples/panel16.toml`](../../examples/panel16.toml):

```toml
[canvas]
width = 16
height = 16

[device]
psk_file = "psk.hex"

[[segment]]
name = "panel"
type = "matrix"
output = 0
width = 16             # LEDs across
height = 16            # LEDs down
origin = "top-left"    # the corner where the strip starts
order = "rows"         # it runs along rows first
serpentine = true      # every other row runs back
```

![one 16 x 16 panel](../img/panel16.svg)

The data enters at the top-left (**out 0**), runs along row 0 to LED 15, turns down
and comes back along row 1 from LED 16, and so on: the row starts alternate between the
left and right edges. The last LED, 255, is at the bottom-left.

A `matrix` is `width × height` LEDs, one per canvas pixel. It sits at the canvas's
top-left corner unless you move it with `x` and `y` (next step). Three options describe
the wiring:

### `origin`: where LED 0 is

`top-left`, `top-right`, `bottom-left` or `bottom-right`: the corner where the data
cable enters the panel.

### `order`: rows or columns

With `rows`, the LEDs run across the panel, row after row. With `columns`, they run up
or down, column after column.

### `serpentine`: zig-zag or not

Most panels are wired in a zig-zag: at the end of each row the strip turns and comes
back along the next one. That is `serpentine = true`. Some, often built from separate
strips each wired from the same side, start every row at the same edge:
`serpentine = false`.

Here are four ways of wiring a small 4 × 4 panel, each numbered along its strip. On
the first one, which is not serpentine, the faint dashed lines are where the data runs
back to the start of the next row:

![four ways to wire a 4 x 4 panel](../img/wiring.svg)

All 16 combinations are in the [mapping reference](../reference/mapping.md#matrix).

## Finding the wiring of your panel

Look at the panel's back first: there is usually an arrow, or a `DIN` marking where the
data comes in. That is the `origin`. The direction of the arrows tells you `order`,
and whether they turn at the end of a row tells you `serpentine`.

Then confirm it with a test picture. `test:testsrc` shows coloured bars and a moving
gradient with numbers, so it is easy to tell up from down:

```sh
sled-stream run examples/panel16.toml test:testsrc
```

Compare the panel with the preview from `sled-stream preview` and fix what differs:

| What the panel shows | What to change |
|---|---|
| The picture mirrored left to right | `origin`: swap left and right (`top-left` ↔ `top-right`) |
| The picture upside down | `origin`: swap top and bottom (`top-left` ↔ `bottom-left`) |
| Every other row shifted or mirrored | `serpentine`: flip it |
| The picture turned on its side | `order`: switch between `rows` and `columns`, then fix `origin` |
| Only part of the panel lit | `width` and `height`; and the LEDs per output on the device's control page |

Change one thing at a time, and the panel comes right within a few tries.

## Panels that are not square to the picture

If you hang a panel rotated by 90°, describe it as it is mounted. A panel whose rows
now run vertically becomes `order = "columns"`, with the corner where its first LED
now is as `origin`. sled-stream does not need to know how the panel was made, only
where each LED ends up.

**Next:** [Bigger layouts](4-bigger-layouts.md)

# Command line reference

```
sled-stream [--version] <command> ...
```

Every command exits with 0 on success and 1 on an error, printing the error on
standard error. Ctrl+C during `run` stops the stream normally (blank, restore the mode)
and exits with 0.

## `discover`

```
sled-stream discover [--timeout SECONDS] [--service TYPE]...
```

Browses mDNS and prints one line per device: label, address and port, instance name,
service type and capabilities. Exits with 1 when nothing is found.

| Option | Default | |
|---|---|---|
| `--timeout` | 3 | Seconds to browse |
| `--service` | the ShieldLED types | An mDNS service type such as `_sled_s3._udp`; repeat for several |

## `check`

```
sled-stream check CONFIG [--strips N] [--leds N]
```

Loads the configuration, compiles the mapping for a device of `--strips` outputs ×
`--leds` LEDs (4 × 1024 by default), and lists each segment with its LED range and its
extent on the canvas. Does not contact the device.

## `preview`

```
sled-stream preview CONFIG [SOURCE] [-o FILE] [--scale N] [--strips N] [--leds N]
```

Draws the mapping as an SVG diagram: the canvas with its coordinates, each matrix's
outline, every LED, the data path with arrows, LED numbers (positions on the output)
along the path, an **out N** tag at each output's first LED, a dashed link between
chained segments that are not neighbours, and a legend. Each output has its own colour.
With `SOURCE`, its first frame is shown under the LEDs.

| Option | Default | |
|---|---|---|
| `-o`, `--output` | `mapping.svg` | The SVG to write; the name must end in `.svg` |
| `--scale` | automatic | Diagram pixels per canvas pixel (automatic: about 960 pixels on the long side, at most 40 per canvas pixel) |
| `--strips`, `--leds` | 4, 1024 | The device geometry to check against |

## `run`

```
sled-stream run CONFIG [SOURCE] [options]
```

Streams `SOURCE` (or the configuration's `source`) to the device.

| Option | | |
|---|---|---|
| `--fps N` | | Frames per second, instead of `[stream] fps` |
| `--loop` | | Repeat a file source |
| `--duration S` | | Stop after `S` seconds |
| `--no-realtime` | | Decode files as fast as possible instead of at their own pace |
| `--keep-last` | | Leave the last frame on the LEDs when stopping, instead of blanking them |
| `--same-host` | | The device runs on this machine (needed for an emulator started elsewhere) |
| `--emulate` | | Stream to an emulated device started on this machine, instead of the configured one |
| `--strips N`, `--leds N` | 4, 1024 | With `--emulate`: the emulated device's geometry |
| `--rgbw` | | With `--emulate`: an RGBW device |

Sources: a file or URL, `cam:<n or device>`, `screen[:<display>]`, or
`test:<bars|testsrc|rgb|mandelbrot|life|color=<colour>>`. See
[sources](../tutorial/5-video-and-colour.md#sources).

## Environment

| Variable | |
|---|---|
| `SHIELDNET_PSK_FILE` | The PSK file, when `[device]` has no `psk_file` |

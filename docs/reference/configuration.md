# Configuration reference

A configuration is a TOML file with the tables below. Unknown tables and keys are
errors, so a typo does not pass unnoticed. Relative paths (`psk_file`, a points
segment's `file`) are relative to the configuration file.

```toml
[canvas]                 # required
width = 32
height = 32
fit = "cover"

[stream]                 # optional
source = "show.mp4"
fps = 30
loop = true

[color]                  # optional
gamma = 2.2
brightness = 1.0
white = "off"

[device]                 # optional
label = "Stage left"
psk_file = "psk.hex"

[[segment]]              # at least one
type = "matrix"
output = 0
width = 32
height = 32
serpentine = true
```

## `[canvas]`

| Key | Type | Default | |
|---|---|---|---|
| `width` | integer | required | Canvas width in pixels, 1–4096 |
| `height` | integer | required | Canvas height in pixels, 1–4096 |
| `fit` | string | `"cover"` | `cover`: fill the canvas, keeping proportions, and crop the overflow (centred). `contain`: show the whole picture, keeping proportions, with black bars. `stretch`: fill the canvas, distorting the picture |

The video is scaled with area averaging: each canvas pixel is the mean colour of its
part of the picture.

## `[stream]`

| Key | Type | Default | |
|---|---|---|---|
| `source` | string | none | The source when none is given on the command line. See [sources](../tutorial/5-video-and-colour.md#sources) |
| `fps` | number | `30` | Frames per second sent to the device, more than 0 and at most 240. ffmpeg repeats or drops frames to match. `--fps` overrides it |
| `loop` | boolean | `false` | Repeat a file source forever. `--loop` turns it on too |

## `[color]`

| Key | Type | Default | |
|---|---|---|---|
| `gamma` | number | `2.2` | 0.1–5. Each channel becomes `255 × (v / 255) ^ gamma`. 1.0 sends values unchanged |
| `brightness` | number | `1.0` | 0–1, multiplied in after gamma |
| `white` | string | `"off"` | `min`: on RGBW devices, W = min(R, G, B), subtracted from R, G and B. `off`: W stays 0. Ignored on RGB devices |

The device's own brightness (set on its control page or by a controller) applies on
top.

## `[device]`

| Key | Type | |
|---|---|---|
| `address` | string | IPv4 address, optionally with the port: `"192.168.1.50"`, `"192.168.1.50:7700"`. Default port 7700 |
| `instance` | string | The device's mDNS instance name, a UUID. The device_id is derived from it |
| `device_id` | string | 16 hex digits, for a device whose instance name is not a UUID |
| `label` | string | The device's label, matched during discovery |
| `psk_file` | string | The installation's PSK: 64 hex digits (whitespace ignored) or 32 raw bytes. Default: the file named by `$SHIELDNET_PSK_FILE` |
| `services` | list of strings | mDNS service types to browse. Default `["_sled_s3._udp", "_sled_s1._udp", "_sled_l1._udp", "_sled_x1._udp"]` |

How the device is chosen:

1. With `address` and `instance` (or `device_id`): connect directly, no discovery.
   Use this when the device is on another subnet; mDNS does not cross routers.
2. Otherwise browse mDNS for 3 seconds, and keep the devices that match every one of
   `instance`, `label` and `address` that is given.
3. Exactly one device must remain. With nothing given and one device on the network,
   that one is used.

## `[[segment]]`

One table per run of LEDs. The keys depend on `type`; all are described in the
[mapping reference](mapping.md).

| Key | Types | Default |
|---|---|---|
| `type` | all | required: `matrix`, `line` or `points` |
| `output` | all | required |
| `start` | all | `0` |
| `reverse` | all | `false` |
| `name` | all | `"segment N"` |
| `width`, `height` | matrix | required |
| `x`, `y` | matrix | `0` |
| `scale` | matrix | `1` |
| `origin` | matrix | `"top-left"` |
| `order` | matrix | `"rows"` |
| `serpentine` | matrix | `false` |
| `count` | line | required |
| `from`, `to` | line | required |
| `points` or `file` | points | one of them required |

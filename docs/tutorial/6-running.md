# 6. Running a show

This last step explains what happens while sled-stream runs, what the device can keep
up with, and what to do when something goes wrong.

## Starting and stopping

```sh
sled-stream run my-layout.toml show.mp4 --loop
```

When it starts, sled-stream:

1. finds the device and connects, then wipes the key from memory;
2. reads the device's layout (outputs, LEDs per output, RGB or RGBW) and checks the
   mapping against it. Any error stops here, before the device is touched;
3. warns if the device's output is switched off;
4. switches the device to PIXEL mode, the mode in which it shows frames from a
   controller, and remembers the mode it was in;
5. starts ffmpeg and streams.

It stops at the end of the source, after `--duration` seconds, or on Ctrl+C. It then
sends a black frame (`--keep-last` leaves the last picture up instead) and puts the
device back in its previous mode.

## Reading the status line

Every 5 seconds:

```
 30.2 fps sent, 3 busy, 0 source frames skipped, device dropped 0
```

| Field | Meaning |
|---|---|
| fps sent | Frames handed to the device per second |
| busy | Frames skipped because the previous one was still on its way. A few are normal on Wi-Fi; a steady climb means the link or the device cannot keep up |
| source frames skipped | Frames ffmpeg decoded that were replaced by a newer one before they could be sent |
| device dropped | Frames the device received but did not show |

sled-stream always sends the newest frame and skips the rest, so a slow moment never
builds up a delay: the LEDs stay in step with the video.

## The device's limits

On the reference board each LED takes 30 µs to update (40 µs on RGBW strips), so the
length of the outputs sets the fastest refresh:

| LEDs per output | Time per frame | Fastest refresh | Suggested `fps` |
|---|---|---|---|
| 1024 (RGB) or 768 (RGBW) | 30.7 ms | ~32 /s | 30 |
| 512 | 15.4 ms | ~60 /s | 50–60 |
| 300 | 9 ms | ~100 /s | 60 |

All outputs refresh together, so the longest output counts. A full frame of 4 × 1024
LEDs is 16 KiB, about 4 Mbit/s at 30 fps, which Wi-Fi handles easily where the signal
is good.

## Demo mode

If the device's built-in demo effects are on, it drops every frame from sled-stream.
sled-stream notices and says so:

```
hint: the device drops most frames; is its demo mode on? Turn it off with the button or the control page
```

## When the connection drops

If the session ends (Wi-Fi drops out, the device restarts), sled-stream reconnects for
up to 30 seconds, switches the device back to PIXEL mode and carries on:

```
session lost; reconnecting
reconnected
```

It reconnects to the same address. If the device came back with a new IP address,
restart sled-stream, which finds it again by mDNS (or update `address`).

Changing the LED type or the LEDs per output on the device's control page also ends
the session, since the layout changed. Restart sled-stream, so it checks the mapping
against the new layout.

## Keys

- Keep the PSK file readable only by you (`chmod 600`): it unlocks every device of the
  installation.
- Point to it from the configuration (`psk_file`) or with the `SHIELDNET_PSK_FILE`
  environment variable, rather than typing paths that end up in your shell history.
- sled-stream wipes its copy of the key as soon as the connection is made, and never
  prints it.

## Troubleshooting

| Message or symptom | What to do |
|---|---|
| `not found on the network` | Check the device is on and on the same network. On another subnet, set `address` and `instance` ([step 1](1-setup.md#tell-sled-stream-which-device)) |
| Connecting fails with an admission error | The PSK or the instance name is wrong for this device |
| `output N does not exist`, `outputs have N LEDs` | The mapping does not fit the device's layout: check the LEDs per output on its control page |
| `no PSK` | Set `psk_file` in `[device]`, or `SHIELDNET_PSK_FILE` |
| `ffmpeg: …` | ffmpeg could not open the source; try the same source with `ffplay` |
| `warning: the device's output is switched off` | Another controller turned the output off; it stays off until a controller turns it on |
| Nothing lights, frames are sent | Demo mode is on, or the device's brightness is 0 |
| Picture scrambled or mirrored | The mapping: see [Mapping a panel](3-panels.md#finding-the-wiring-of-your-panel) |
| Colours washed out | Raise `gamma` ([step 5](5-video-and-colour.md#gamma)) |

You now know everything needed to run sled-stream. The
[reference pages](../README.md#reference) list every option.

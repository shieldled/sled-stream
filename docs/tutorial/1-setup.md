# 1. Setting up

By the end of this step you will have sled-stream installed, have seen it stream to an
emulated device, and know how to point it at your real one.

## What you need

- A Linux machine with Python 3.10 or newer.
- ffmpeg, which decodes the video: `sudo apt install ffmpeg` on Debian and Ubuntu.
- A ShieldLED device on the network, such as the ESP32-S3 reference board, already
  provisioned on your Wi-Fi.
- The installation's **ShieldNet PSK**: the 64 hex digits entered (or generated) when
  the device was provisioned. Without it nothing can talk to the device; that is the
  point of it.

## Install

```sh
git clone https://github.com/shieldled/sled-stream.git
cd sled-stream
python3 -m venv .venv
. .venv/bin/activate
pip install .
```

`pip` fetches the two libraries sled-stream needs: pyshieldnet (the ShieldNet client)
and numpy. Check the install:

```sh
sled-stream --version
```

## A first stream, without hardware

sled-stream can start an emulated device on your own machine. It speaks the real
protocol, so this exercises everything except the LEDs:

```sh
sled-stream run examples/wall.toml test:testsrc --emulate --leds 512 --duration 10
```

```
streaming test:testsrc -> 4 x 512 LEDs (1024 mapped, RGB), canvas 32 x 32, 30 fps
 30.6 fps sent, 0 busy, 0 source frames skipped, device dropped 0
sent 300 frames, 0 skipped (device busy), 0 reconnects; the emulated device received 301 frames
```

Here `examples/wall.toml` describes a layout (four 16 × 16 panels on two outputs),
`test:testsrc` is a moving test picture built into ffmpeg, and `--leds 512` gives the
emulated device 512 LEDs per output. The extra frame at the end is the black frame sent on exit.

## Your device

### Find it

```sh
sled-stream discover
```

This browses mDNS for 3 seconds and lists every ShieldLED device it hears: its label,
address and port, and its *instance name*, a UUID that identifies it.

Nothing found? mDNS works only within one network segment. If your computer and the
device are on different subnets (for example a wired office network and a Wi-Fi
network for the installation), you will connect by address instead. Read the device's
instance name from its control page, `http://<device address>/api/info`
(`mdns_instance`), or from its serial console.

### Store the key

Put the PSK in a file only you can read, next to your configuration:

```sh
install -m 600 /dev/null psk.hex
$EDITOR psk.hex           # paste the 64 hex digits
```

Whitespace and line breaks in the file are ignored. A file with exactly 32 raw bytes
works too. sled-stream warns if anyone else can read the file, wipes the key from
memory as soon as it has connected, and never prints it.

### Tell sled-stream which device

Each configuration file has a `[device]` table. The simplest one finds the device by
its label:

```toml
[device]
label = "Stage left"
psk_file = "psk.hex"
```

On another subnet, give the address and the instance name; sled-stream then connects
directly without browsing:

```toml
[device]
address = "192.168.20.50"
instance = "3f9a1c2e-7b40-8d15-a6e2-24ec4a1b2c3d"
psk_file = "psk.hex"
```

With no `label`, `instance` or `address` at all, sled-stream uses the only device it
finds, and refuses to guess when there are several.

### Turn off demo mode

The reference board has built-in demo effects. While they run, it ignores frames from
controllers like sled-stream. Turn them off with a short press of the board's button,
or from its control page.

### Stream a test picture

Copy an example, add your `[device]` table to it, and run it with a test pattern:

```sh
cp examples/wall.toml my-layout.toml
$EDITOR my-layout.toml
sled-stream run my-layout.toml test:testsrc
```

Ctrl+C stops the stream, blanks the LEDs and puts the device back the way it was.

The example's mapping is probably not your layout yet; the picture on your LEDs may be
scrambled. The next steps are about describing your layout.

**Next:** [Your first mapping: a strip](2-first-mapping.md)

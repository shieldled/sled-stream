#!/usr/bin/env python3
# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""Stream video to a 241-LED WS2812B ring disc (rings of 1+8+12+16+24+32+40+48+60).

The rings are concentric, 10 mm apart, and chained into one strip on one output. The
mapping puts ring k (0 = the centre LED) at radius 2k around the centre of a 33 x 33
canvas. The flags describe the wiring; check it with a test pattern first:

    python ring241.py ring241.toml test:testsrc
    python ring241.py ring241.toml clip.mp4 --loop
    python ring241.py ring241.toml clip.mp4 --emulate      # no hardware
    python ring241.py --write-csv ring241.csv              # the mapping only

ring241.toml supplies [canvas], [device], [color] and [stream]; its segment is replaced
by the one these flags describe.
"""
import argparse
import math
import sys
import tomllib

from sledstream import cli
from sledstream.config import ConfigError, parse
from sledstream.device import DeviceError, load_psk, resolve, wipe
from sledstream.source import SourceError

RINGS = (1, 8, 12, 16, 24, 32, 40, 48, 60)
STEP = 2.0               # canvas pixels between rings
CENTRE = 16.0            # the disc's centre on the 33 x 33 canvas


def ring_points(inner_first=False, ccw=False, start_angle=0.0):
    """One (x, y) per LED in data order. Angles are clockwise from 12 o'clock, seen from
    the LED side; every ring's first LED sits at start_angle."""
    order = range(len(RINGS)) if inner_first else range(len(RINGS) - 1, -1, -1)
    sign = -1.0 if ccw else 1.0
    pts = []
    for k in order:
        n, r = RINGS[k], k * STEP
        for i in range(n):
            a = math.radians(start_angle + sign * 360.0 * i / n)
            pts.append((round(CENTRE + r * math.sin(a), 3), round(CENTRE - r * math.cos(a), 3)))
    return pts


def write_csv(path, pts, args):
    with open(path, "w") as f:
        f.write(f"# 241-LED ring disc, {'inner' if args.inner_first else 'outer'} ring first, "
                f"{'counter-clockwise' if args.ccw else 'clockwise'} from "
                f"{args.start_angle:g} degrees\n# rings {'+'.join(map(str, RINGS))}, "
                f"centre ({CENTRE:g}, {CENTRE:g}), {STEP:g} px between rings\nx,y\n")
        for x, y in pts:
            f.write(f"{x:.3f},{y:.3f}\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("config", nargs="?", help="sled-stream configuration (ring241.toml)")
    p.add_argument("source", nargs="?", help="video file, URL, cam:N, screen or test:<name>")
    p.add_argument("--inner-first", action="store_true",
                   help="data enters at the centre LED (default: at the 60-LED ring)")
    p.add_argument("--ccw", action="store_true", help="LEDs run counter-clockwise")
    p.add_argument("--start-angle", type=float, default=0.0,
                   help="where each ring's first LED is, degrees clockwise from 12 o'clock")
    p.add_argument("--output", type=int, default=0, help="device output (0)")
    p.add_argument("--start", type=int, default=0, help="first LED on the output (0)")
    p.add_argument("--write-csv", metavar="FILE", help="write the mapping as CSV and exit")
    p.add_argument("--fps", type=float)
    p.add_argument("--loop", action="store_true")
    p.add_argument("--duration", type=float)
    p.add_argument("--no-realtime", action="store_true")
    p.add_argument("--keep-last", action="store_true")
    p.add_argument("--same-host", action="store_true")
    p.add_argument("--emulate", action="store_true")
    p.add_argument("--strips", type=int, default=1, help="with --emulate (1)")
    p.add_argument("--leds", type=int, default=256, help="with --emulate (256)")
    p.add_argument("--rgbw", action="store_true", help="with --emulate")
    args = p.parse_args(argv)

    pts = ring_points(args.inner_first, args.ccw, args.start_angle)
    if args.write_csv:
        write_csv(args.write_csv, pts, args)
        print(f"wrote {len(pts)} LEDs to {args.write_csv}")
        return 0
    if not args.config:
        p.error("give a configuration, or --write-csv")

    try:
        with open(args.config, "rb") as f:
            data = tomllib.load(f)
        data["segment"] = [{"name": "ring241", "type": "points", "output": args.output,
                            "start": args.start, "points": [list(q) for q in pts]}]
        cfg = parse(data, args.config)
        cli._source(args, cfg)
        if args.emulate:
            return cli._run_emulated(args, cfg)
        from pyshieldnet.client import Context
        with Context() as ctx:
            psk = load_psk(cfg.device.psk_file)
            try:
                addr, port, did, label = resolve(ctx, cfg.device)
                print(f"connecting to {label or addr} at {addr}:{port}")
                dev = ctx.connect(addr, port, did, psk, same_host=args.same_host)
            finally:
                wipe(psk)
            with dev:
                return cli._stream(args, cfg, dev)
    except (OSError, tomllib.TOMLDecodeError, ConfigError, DeviceError, SourceError,
            RuntimeError) as e:
        return cli._die(str(e))


if __name__ == "__main__":
    sys.exit(main())

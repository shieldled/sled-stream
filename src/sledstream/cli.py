# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""sled-stream: stream video to a ShieldLED device."""
from __future__ import annotations

import argparse
import secrets
import sys

from . import __version__
from .config import DEFAULT_SERVICES, ConfigError, load
from .device import DeviceError, discover, load_psk, resolve, wipe
from .mapping import compile_mapping
from .source import SourceError, grab_frame


def _die(msg, code=1):
    print(f"sled-stream: {msg}", file=sys.stderr)
    return code


def _source(args, cfg):
    src = args.source or cfg.stream.source
    if not src:
        raise SourceError("no source: give one on the command line or as source in [stream]")
    return src


def cmd_discover(args):
    from pyshieldnet.client import Context
    with Context() as ctx:
        found = discover(ctx, args.services or DEFAULT_SERVICES, int(args.timeout * 1000))
    if not found:
        print("no devices found")
        return 1
    for f in found:
        print(f"{f.label or '-':20s} {f.addr}:{f.port:<5d} {f.instance}  {f.service} "
              f"caps={f.caps}")
    return 0


def _summary(cfg, m):
    print(f"canvas {cfg.canvas.width} x {cfg.canvas.height} ({cfg.canvas.fit}), device "
          f"{m.strips} x {m.leds}, {len(m.index)} LEDs mapped")
    for i, (seg, sl) in enumerate(m.segments):
        pts = m.points[sl]
        n = sl.stop - sl.start
        print(f"  {seg.name or f'segment {i + 1}':16s} {seg.type:7s} output {seg.output} "
              f"LEDs {seg.start}..{seg.start + n - 1} ({n}), x {pts[:, 0].min():g}..{pts[:, 0].max():g}"
              f" y {pts[:, 1].min():g}..{pts[:, 1].max():g}")


def cmd_check(args):
    cfg = load(args.config)
    m = compile_mapping(cfg.segments, args.strips, args.leds, cfg.canvas.width,
                        cfg.canvas.height)
    _summary(cfg, m)
    return 0


def cmd_preview(args):
    from .diagram import render_svg
    if not args.output.lower().endswith(".svg"):
        return _die("preview writes an SVG diagram: give a file name ending in .svg")
    cfg = load(args.config)
    m = compile_mapping(cfg.segments, args.strips, args.leds, cfg.canvas.width,
                        cfg.canvas.height)
    frame = None
    if args.source:
        frame = grab_frame(args.source, cfg.canvas.width, cfg.canvas.height, cfg.canvas.fit)
    with open(args.output, "w") as f:
        f.write(render_svg(m, args.scale, frame))
    _summary(cfg, m)
    print(f"wrote {args.output}")
    return 0


def _stream(args, cfg, dev, note=lambda: ""):
    from .stream import Streamer
    s = Streamer(cfg, dev, _source(args, cfg), loop=args.loop or None, fps=args.fps,
                 realtime=not args.no_realtime, blank_on_exit=not args.keep_last)
    try:
        st = s.run(args.duration)
    except KeyboardInterrupt:
        st = s.stats
    print(f"sent {st.sent} frames, {st.busy} skipped (device busy), "
          f"{st.reconnects} reconnects{note()}")
    return 0


def cmd_run(args):
    from pyshieldnet.client import Context
    cfg = load(args.config)
    _source(args, cfg)
    if args.emulate:
        return _run_emulated(args, cfg)
    with Context() as ctx:
        psk = load_psk(cfg.device.psk_file)
        try:
            addr, port, did, label = resolve(ctx, cfg.device)
            print(f"connecting to {label or addr} at {addr}:{port}")
            dev = ctx.connect(addr, port, did, psk, same_host=args.same_host)
        finally:
            wipe(psk)
        with dev:
            return _stream(args, cfg, dev)


def _run_emulated(args, cfg):
    from pyshieldnet.client import Context
    from pyshieldnet.device import DeviceEmulator, DeviceHandler, Geometry, local_ipv4
    addrs = local_ipv4()
    if not addrs:
        return _die("--emulate needs a non-loopback IPv4 interface")
    handler = DeviceHandler(Geometry(args.strips, args.leds, 4 if args.rgbw else 3, 16448))
    did = secrets.token_bytes(8)
    psk = bytearray(secrets.token_bytes(32))
    emu = DeviceEmulator(handler, did, psk, bind=addrs[0], source_check=False)
    with emu, Context() as ctx:
        try:
            dev = ctx.connect(addrs[0], emu.port, did, psk, same_host=True)
        finally:
            wipe(psk)
        with dev:
            return _stream(args, cfg, dev, lambda: f"; the emulated device received "
                                                   f"{handler.frame_count} frames")


def build_parser():
    p = argparse.ArgumentParser(prog="sled-stream", description=__doc__)
    p.add_argument("--version", action="version", version=f"sled-stream {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("discover", help="list ShieldNet devices on the network")
    d.add_argument("--timeout", type=float, default=3.0, help="seconds to browse (3)")
    d.add_argument("--service", dest="services", action="append",
                   help="mDNS service type to browse, repeatable (default: the ShieldLED ones)")
    d.set_defaults(fn=cmd_discover)

    def geometry(sp):
        sp.add_argument("--strips", type=int, default=4, help="outputs on the device (4)")
        sp.add_argument("--leds", type=int, default=1024, help="LEDs per output (1024)")

    c = sub.add_parser("check", help="validate a configuration and list its segments")
    c.add_argument("config")
    geometry(c)
    c.set_defaults(fn=cmd_check)

    v = sub.add_parser("preview", help="draw the mapping as an SVG diagram")
    v.add_argument("config")
    v.add_argument("source", nargs="?", help="video source to show under the LEDs (none)")
    v.add_argument("-o", "--output", default="mapping.svg", help="SVG file (mapping.svg)")
    v.add_argument("--scale", type=float, default=0,
                   help="diagram pixels per canvas pixel (auto)")
    geometry(v)
    v.set_defaults(fn=cmd_preview)

    r = sub.add_parser("run", help="stream a video source to the device")
    r.add_argument("config")
    r.add_argument("source", nargs="?",
                   help="file, URL, cam:<dev>, screen[:<display>] or test:<pattern>")
    r.add_argument("--fps", type=float, help="frames per second (default: [stream] fps)")
    r.add_argument("--loop", action="store_true", help="loop a file source")
    r.add_argument("--duration", type=float, help="stop after this many seconds")
    r.add_argument("--no-realtime", action="store_true",
                   help="decode files as fast as possible instead of at their own pace")
    r.add_argument("--keep-last", action="store_true",
                   help="leave the last frame on the LEDs instead of blanking them")
    r.add_argument("--same-host", action="store_true",
                   help="the device runs on this machine (an emulator)")
    r.add_argument("--emulate", action="store_true",
                   help="stream to an emulated device on this machine instead")
    r.add_argument("--rgbw", action="store_true", help="with --emulate: an RGBW device")
    geometry(r)
    r.set_defaults(fn=cmd_run)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (ConfigError, DeviceError, SourceError) as e:
        return _die(str(e))
    except RuntimeError as e:
        return _die(str(e))
    except KeyboardInterrupt:
        return 130
    except Exception as e:  # pyshieldnet errors
        from pyshieldnet.errors import SncError
        if isinstance(e, SncError):
            return _die(f"device: {e}")
        raise

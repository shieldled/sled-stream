# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""The TOML configuration: canvas, stream, colour, device and LED segments."""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    import tomli as tomllib

FITS = ("cover", "contain", "stretch")
ORIGINS = ("top-left", "top-right", "bottom-left", "bottom-right")
ORDERS = ("rows", "columns")
WHITES = ("off", "min")
SEGMENT_TYPES = ("matrix", "line", "points")
DEFAULT_PORT = 7700
DEFAULT_SERVICES = ("_sled_s3._udp", "_sled_s1._udp", "_sled_l1._udp", "_sled_x1._udp")


class ConfigError(ValueError):
    pass


@dataclass
class Canvas:
    width: int
    height: int
    fit: str = "cover"


@dataclass
class Stream:
    source: str | None = None
    fps: float = 30.0
    loop: bool = False


@dataclass
class Color:
    gamma: float = 2.2
    brightness: float = 1.0
    white: str = "off"


@dataclass
class DeviceRef:
    address: str | None = None      # IPv4
    port: int = DEFAULT_PORT
    instance: str | None = None     # mDNS instance name (a UUID)
    device_id: bytes | None = None  # 8 bytes
    label: str | None = None
    psk_file: str | None = None     # resolved against the config file's directory
    services: tuple[str, ...] = DEFAULT_SERVICES


@dataclass
class Segment:
    type: str
    output: int
    start: int = 0
    reverse: bool = False
    # matrix
    x: float = 0.0
    y: float = 0.0
    width: int = 0
    height: int = 0
    scale: float = 1.0
    origin: str = "top-left"
    order: str = "rows"
    serpentine: bool = False
    # line
    count: int = 0
    start_point: tuple[float, float] = (0.0, 0.0)
    end_point: tuple[float, float] = (0.0, 0.0)
    # points
    points: list[tuple[float, float]] = field(default_factory=list)
    name: str = ""


@dataclass
class Config:
    canvas: Canvas
    stream: Stream
    color: Color
    device: DeviceRef
    segments: list[Segment]
    path: str = ""


def _get(tbl, key, kind, where, default=None, required=False):
    if key not in tbl:
        if required:
            raise ConfigError(f"{where}: '{key}' is required")
        return default
    v = tbl[key]
    if kind is float and isinstance(v, int) and not isinstance(v, bool):
        v = float(v)
    if kind is int and isinstance(v, bool) or not isinstance(v, kind):
        name = kind.__name__ if isinstance(kind, type) else "/".join(k.__name__ for k in kind)
        raise ConfigError(f"{where}: '{key}' must be {name}, got {v!r}")
    return v


def _choice(tbl, key, choices, where, default):
    v = _get(tbl, key, str, where, default)
    if v not in choices:
        raise ConfigError(f"{where}: '{key}' must be one of {', '.join(choices)}, got {v!r}")
    return v


def _point(v, where):
    if (not isinstance(v, (list, tuple)) or len(v) != 2
            or not all(isinstance(c, (int, float)) and not isinstance(c, bool) for c in v)):
        raise ConfigError(f"{where}: a point is [x, y], got {v!r}")
    return float(v[0]), float(v[1])


def _unknown(tbl, allowed, where):
    extra = sorted(set(tbl) - set(allowed))
    if extra:
        raise ConfigError(f"{where}: unknown key(s) {', '.join(extra)}")


def load_points_csv(path):
    """x,y per line; blank lines, '#' comments and a non-numeric header line are skipped."""
    pts = []
    header = False
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = [p.strip() for p in line.replace(";", ",").split(",")]
            try:
                if len(parts) < 2:
                    raise ValueError
                pts.append((float(parts[0]), float(parts[1])))
            except ValueError:
                if not pts and not header:
                    header = True
                    continue
                raise ConfigError(f"{path}:{n}: want 'x,y', got {line!r}") from None
    return pts


def _segment(tbl, i, base_dir):
    where = f"segment {i + 1}"
    t = _choice(tbl, "type", SEGMENT_TYPES, where, None) if "type" in tbl else None
    if t is None:
        raise ConfigError(f"{where}: 'type' is required ({', '.join(SEGMENT_TYPES)})")
    common = ("type", "output", "start", "reverse", "name")
    s = Segment(type=t,
                output=_get(tbl, "output", int, where, required=True),
                start=_get(tbl, "start", int, where, 0),
                reverse=_get(tbl, "reverse", bool, where, False),
                name=_get(tbl, "name", str, where, ""))
    if s.output < 0 or s.start < 0:
        raise ConfigError(f"{where}: 'output' and 'start' must be >= 0")
    if t == "matrix":
        _unknown(tbl, common + ("x", "y", "width", "height", "scale", "origin", "order",
                                "serpentine"), where)
        s.x = _get(tbl, "x", float, where, 0.0)
        s.y = _get(tbl, "y", float, where, 0.0)
        s.width = _get(tbl, "width", int, where, required=True)
        s.height = _get(tbl, "height", int, where, required=True)
        s.scale = _get(tbl, "scale", float, where, 1.0)
        s.origin = _choice(tbl, "origin", ORIGINS, where, "top-left")
        s.order = _choice(tbl, "order", ORDERS, where, "rows")
        s.serpentine = _get(tbl, "serpentine", bool, where, False)
        if s.width < 1 or s.height < 1 or s.scale <= 0:
            raise ConfigError(f"{where}: 'width', 'height' and 'scale' must be positive")
    elif t == "line":
        _unknown(tbl, common + ("count", "from", "to"), where)
        s.count = _get(tbl, "count", int, where, required=True)
        if s.count < 1:
            raise ConfigError(f"{where}: 'count' must be >= 1")
        if "from" not in tbl or "to" not in tbl:
            raise ConfigError(f"{where}: 'from' and 'to' are required")
        s.start_point = _point(tbl["from"], f"{where} 'from'")
        s.end_point = _point(tbl["to"], f"{where} 'to'")
    else:
        _unknown(tbl, common + ("points", "file"), where)
        if ("points" in tbl) == ("file" in tbl):
            raise ConfigError(f"{where}: give exactly one of 'points' or 'file'")
        if "points" in tbl:
            pts = tbl["points"]
            if not isinstance(pts, list):
                raise ConfigError(f"{where}: 'points' must be a list of [x, y]")
            s.points = [_point(p, f"{where} point {k}") for k, p in enumerate(pts)]
        else:
            fp = _get(tbl, "file", str, where)
            s.points = load_points_csv(os.path.join(base_dir, fp))
        if not s.points:
            raise ConfigError(f"{where}: no points")
    return s


def _device(tbl, base_dir):
    where = "[device]"
    _unknown(tbl, ("address", "instance", "device_id", "label", "psk_file", "services"), where)
    d = DeviceRef()
    addr = _get(tbl, "address", str, where)
    if addr:
        host, _, port = addr.partition(":")
        d.address = host
        if port:
            try:
                d.port = int(port)
            except ValueError:
                raise ConfigError(f"{where}: bad port in address {addr!r}") from None
    d.instance = _get(tbl, "instance", str, where)
    did = _get(tbl, "device_id", str, where)
    if did is not None:
        try:
            d.device_id = bytes.fromhex(did)
        except ValueError:
            d.device_id = b""
        if len(d.device_id) != 8:
            raise ConfigError(f"{where}: 'device_id' must be 16 hex digits")
    d.label = _get(tbl, "label", str, where)
    psk = _get(tbl, "psk_file", str, where)
    if psk:
        d.psk_file = os.path.join(base_dir, os.path.expanduser(psk))
    sv = _get(tbl, "services", list, where)
    if sv is not None:
        if not sv or not all(isinstance(x, str) for x in sv):
            raise ConfigError(f"{where}: 'services' must be a list of '_<name>._udp'")
        d.services = tuple(sv)
    return d


def parse(data, path=""):
    base_dir = os.path.dirname(os.path.abspath(path)) if path else os.getcwd()
    _unknown(data, ("canvas", "stream", "color", "device", "segment"), path or "config")
    cv = data.get("canvas")
    if not isinstance(cv, dict):
        raise ConfigError("[canvas] with 'width' and 'height' is required")
    _unknown(cv, ("width", "height", "fit"), "[canvas]")
    canvas = Canvas(_get(cv, "width", int, "[canvas]", required=True),
                    _get(cv, "height", int, "[canvas]", required=True),
                    _choice(cv, "fit", FITS, "[canvas]", "cover"))
    if not (1 <= canvas.width <= 4096 and 1 <= canvas.height <= 4096):
        raise ConfigError("[canvas]: 'width' and 'height' must be 1..4096")

    st = data.get("stream", {})
    _unknown(st, ("source", "fps", "loop"), "[stream]")
    stream = Stream(_get(st, "source", str, "[stream]"),
                    _get(st, "fps", float, "[stream]", 30.0),
                    _get(st, "loop", bool, "[stream]", False))
    if not 0 < stream.fps <= 240:
        raise ConfigError("[stream]: 'fps' must be in (0, 240]")

    co = data.get("color", {})
    _unknown(co, ("gamma", "brightness", "white"), "[color]")
    color = Color(_get(co, "gamma", float, "[color]", 2.2),
                  _get(co, "brightness", float, "[color]", 1.0),
                  _choice(co, "white", WHITES, "[color]", "off"))
    if not 0.1 <= color.gamma <= 5 or not 0 <= color.brightness <= 1:
        raise ConfigError("[color]: 'gamma' must be 0.1..5 and 'brightness' 0..1")

    device = _device(data.get("device", {}), base_dir)

    segs = data.get("segment", [])
    if not isinstance(segs, list) or not segs:
        raise ConfigError("at least one [[segment]] is required")
    segments = [_segment(s, i, base_dir) for i, s in enumerate(segs)]
    return Config(canvas, stream, color, device, segments, path)


def load(path):
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        raise ConfigError(f"{path}: {e.strerror}") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path}: {e}") from None
    return parse(data, path)

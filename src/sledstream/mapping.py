# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""LED mapping: every LED gets a position on the canvas.

Canvas coordinates are pixel centres: (0, 0) is the centre of the top-left canvas
pixel and (width - 1, height - 1) the centre of the bottom-right one. A frame for the
device lists pixels output by output: LED `i` of output `s` is pixel `s * leds + i`.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import ConfigError, Segment


def segment_points(seg: Segment) -> np.ndarray:
    """The canvas position of each LED of a segment, in LED order: shape (n, 2), x then y."""
    if seg.type == "matrix":
        pts = _matrix_points(seg)
    elif seg.type == "line":
        if seg.count == 1:
            pts = np.array([seg.start_point], dtype=np.float64)
        else:
            t = np.linspace(0.0, 1.0, seg.count)[:, None]
            a = np.array(seg.start_point, dtype=np.float64)
            b = np.array(seg.end_point, dtype=np.float64)
            pts = a + (b - a) * t
    else:
        pts = np.array(seg.points, dtype=np.float64).reshape(-1, 2)
    if seg.reverse:
        pts = pts[::-1]
    return pts


def _matrix_points(seg: Segment) -> np.ndarray:
    w, h = seg.width, seg.height
    n = w * h
    k = np.arange(n)
    if seg.order == "rows":
        run, along = k // w, k % w          # run = row index, along = column within it
        if seg.serpentine:
            along = np.where(run % 2 == 1, w - 1 - along, along)
        col, row = along, run
    else:
        run, along = k // h, k % h          # run = column index, along = row within it
        if seg.serpentine:
            along = np.where(run % 2 == 1, h - 1 - along, along)
        col, row = run, along
    if seg.origin.endswith("right"):
        col = w - 1 - col
    if seg.origin.startswith("bottom"):
        row = h - 1 - row
    # Centre of each cell; a cell is `scale` canvas pixels wide.
    x = seg.x + (col + 0.5) * seg.scale - 0.5
    y = seg.y + (row + 0.5) * seg.scale - 0.5
    return np.stack([x, y], axis=1).astype(np.float64)


@dataclass
class Mapping:
    """A compiled mapping for one device geometry."""
    strips: int
    leds: int
    width: int
    height: int
    index: np.ndarray       # (n,) device pixel index of each mapped LED
    points: np.ndarray      # (n, 2) canvas position of each mapped LED
    segments: list          # [(Segment, slice into index/points)]
    _taps: tuple = ()       # bilinear sampling: 4 flat canvas indices and weights

    @property
    def pixels(self) -> int:
        return self.strips * self.leds

    def sample(self, frame: np.ndarray) -> np.ndarray:
        """The colour under each mapped LED: frame is (height, width, 3) uint8; returns (n, 3)."""
        flat = frame.reshape(-1, 3)
        idx, wts = self._taps
        if wts is None:
            return flat[idx[0]]
        acc = flat[idx[0]] * wts[0]
        for i in range(1, 4):
            acc += flat[idx[i]] * wts[i]
        return np.clip(np.rint(acc), 0, 255).astype(np.uint8)


def compile_mapping(segments, strips, leds, width, height) -> Mapping:
    """Place every segment on a device of `strips` x `leds`, checking that every LED is on
    an existing output, on the canvas, and mapped once."""
    if strips < 1 or leds < 1:
        raise ConfigError(f"the device reports no LEDs ({strips} x {leds})")
    owner = np.full(strips * leds, -1, dtype=np.int64)
    idx_parts, pt_parts, spans = [], [], []
    pos = 0
    for i, seg in enumerate(segments):
        name = seg.name or f"segment {i + 1}"
        pts = segment_points(seg)
        n = len(pts)
        if seg.output >= strips:
            raise ConfigError(f"{name}: output {seg.output} does not exist "
                              f"(the device has outputs 0..{strips - 1})")
        if seg.start + n > leds:
            raise ConfigError(f"{name}: LEDs {seg.start}..{seg.start + n - 1} on output "
                              f"{seg.output}, but outputs have {leds} LEDs")
        off = (pts[:, 0] < -1e-9) | (pts[:, 0] > width - 1 + 1e-9) | \
              (pts[:, 1] < -1e-9) | (pts[:, 1] > height - 1 + 1e-9)
        if off.any():
            k = int(np.argmax(off))
            raise ConfigError(f"{name}: LED {k} at ({pts[k, 0]:g}, {pts[k, 1]:g}) is off the "
                              f"{width} x {height} canvas")
        idx = seg.output * leds + seg.start + np.arange(n)
        clash = owner[idx] >= 0
        if clash.any():
            k = int(np.argmax(clash))
            other = segments[owner[idx[k]]]
            raise ConfigError(f"{name}: LED {seg.start + k} of output {seg.output} is also "
                              f"mapped by {other.name or f'segment {owner[idx[k]] + 1}'}")
        owner[idx] = i
        idx_parts.append(idx)
        pt_parts.append(pts)
        spans.append((seg, slice(pos, pos + n)))
        pos += n
    index = np.concatenate(idx_parts)
    points = np.concatenate(pt_parts)
    m = Mapping(strips, leds, width, height, index, points, spans)
    m._taps = _taps(points, width, height)
    return m


def _taps(points, width, height):
    x = np.clip(points[:, 0], 0, width - 1)
    y = np.clip(points[:, 1], 0, height - 1)
    if np.allclose(x, np.rint(x)) and np.allclose(y, np.rint(y)):
        flat = np.rint(y).astype(np.int64) * width + np.rint(x).astype(np.int64)
        return (flat,), None
    x0 = np.floor(x).astype(np.int64)
    y0 = np.floor(y).astype(np.int64)
    x1 = np.minimum(x0 + 1, width - 1)
    y1 = np.minimum(y0 + 1, height - 1)
    fx = (x - x0)[:, None]
    fy = (y - y0)[:, None]
    idx = (y0 * width + x0, y0 * width + x1, y1 * width + x0, y1 * width + x1)
    wts = ((1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy)
    return idx, wts

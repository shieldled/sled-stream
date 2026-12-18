#!/usr/bin/env python3
# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""Render demo.mp4, a one-minute animation made for the 241-LED ring disc.

Eight scenes crossfade into each other: rainbow spiral, ripples, plasma, pinwheel,
orbiting blobs, kaleidoscope, hyperspace and a finale burst. The video is square and
centred on the disc, so it plays with `fit = "cover"` as ring241.toml sets it.

    python make_demo.py                    # demo.mp4, 264 x 264, 30 fps
    python make_demo.py -o show.mp4 --size 528
"""
import argparse
import math
import subprocess
import sys

import numpy as np

FPS = 30
SCENE = 8.0              # seconds per scene, crossfades included
FADE = 1.0


def hsv(h, s, v):
    """Vectorised HSV to RGB, every argument in 0..1 (h wraps), result float 0..1."""
    h = np.mod(h, 1.0) * 6.0
    i = np.floor(h).astype(np.int8) % 6
    f = h - np.floor(h)
    s = np.broadcast_to(s, h.shape)
    v = np.broadcast_to(v, h.shape)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


class Grid:
    def __init__(self, n):
        c = (np.arange(n) + 0.5) / n * 2 - 1
        self.x, self.y = np.meshgrid(c, c)        # y grows downward, as on the canvas
        self.r = np.hypot(self.x, self.y)
        self.a = np.arctan2(self.x, -self.y)      # 0 at 12 o'clock, clockwise
        self.n = n


def spiral(g, t):
    h = g.a / (2 * math.pi) * 3 + g.r * 1.5 - t * 0.4
    v = 0.75 + 0.25 * np.sin(g.r * 18 - t * 6)
    return hsv(h, 1.0, v)


def ripples(g, t):
    out = np.zeros(g.r.shape + (3,))
    for k in range(4):
        age = (t * 0.45 + k / 4) % 1.0           # each ring is born at the centre
        front = age * 1.25
        w = np.exp(-((g.r - front) / 0.08) ** 2) * (1 - age) ** 0.5
        out += hsv(np.full_like(g.r, k / 4 + t * 0.05), 0.9, 1.0) * w[..., None]
    core = np.exp(-(g.r / 0.12) ** 2) * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 0.45))
    out += hsv(np.full_like(g.r, t * 0.05), 0.3, 1.0) * core[..., None]
    return np.clip(out, 0, 1)


def plasma(g, t):
    x, y = g.x * 3, g.y * 3
    v = (np.sin(x + t) + np.sin(y * 1.3 - t * 1.2) + np.sin((x + y) * 0.7 + t * 0.8)
         + np.sin(np.hypot(x + math.sin(t * 0.5) * 2, y + math.cos(t * 0.6) * 2) - t * 1.5))
    return hsv(v / 8 + t * 0.07, 0.95, 0.6 + 0.4 * np.cos(v * 1.2))


def pinwheel(g, t):
    blades = 6
    twist = np.sin(t * 0.7) * 2.5
    ang = g.a + g.r * twist - t * 1.6
    seg = np.floor(np.mod(ang / (2 * math.pi) * blades, blades))
    edge = np.abs(np.mod(ang / (2 * math.pi) * blades, 1.0) - 0.5) * 2
    v = np.where(edge > 0.92, 0.15, 1.0)
    return hsv(seg / blades + t * 0.03, 1.0, v)


def blobs(g, t):
    field = np.zeros_like(g.r)
    color = np.zeros(g.r.shape + (3,))
    for k in range(5):
        ph = k * 2 * math.pi / 5
        rad = 0.55 + 0.25 * math.sin(t * 0.9 + ph * 2)
        cx = rad * math.sin(t * (0.6 + 0.1 * k) + ph)
        cy = -rad * math.cos(t * (0.6 + 0.1 * k) + ph)
        f = 0.035 / ((g.x - cx) ** 2 + (g.y - cy) ** 2 + 0.002)
        field += f
        color += hsv(np.full_like(g.r, k / 5 + t * 0.04), 1.0, 1.0) * f[..., None]
    color /= field[..., None]
    lum = np.clip((field - 0.6) * 1.2, 0, 1) ** 0.8
    rim = np.exp(-((field - 1.0) / 0.25) ** 2) * 0.6
    return np.clip(color * lum[..., None] + rim[..., None], 0, 1)


def kaleidoscope(g, t):
    folds = 8
    sector = 2 * math.pi / folds
    a = np.abs(np.mod(g.a + t * 0.3, sector) - sector / 2)
    x, y = g.r * np.cos(a) * 4, g.r * np.sin(a) * 4
    v = np.sin(x * 1.7 + t * 1.3) * np.cos(y * 2.3 - t) + np.sin(g.r * 9 - t * 3) * 0.6
    return hsv(v * 0.25 + g.r * 0.5 + t * 0.1, 0.9, np.clip(0.45 + v * 0.6, 0, 1))


def hyperspace(g, t, _stars=np.random.default_rng(241).random((48, 3))):
    out = np.zeros(g.r.shape + (3,))
    for ang0, speed, hue in _stars:
        a = ang0 * 2 * math.pi
        head = ((t * (0.3 + speed * 0.7) + ang0 * 7) % 1.0) ** 2 * 1.5
        tail = max(head - 0.35 * (0.3 + speed), 0)
        da = np.abs(np.mod(g.a - a + math.pi, 2 * math.pi) - math.pi) * np.maximum(g.r, 0.05)
        along = np.clip((g.r - tail) / max(head - tail, 1e-3), 0, 1) * (g.r <= head)
        w = np.exp(-(da / 0.07) ** 2) * along ** 2
        out += hsv(np.array(hue), 0.7, 1.0) * w[..., None]
    glow = np.exp(-(g.r / 0.25) ** 2) * 0.35
    out += hsv(np.array(t * 0.1), 0.8, 1.0) * glow[..., None]
    return np.clip(out, 0, 1)


def finale(g, t):
    beat = (t * 1.25) % 1.0                       # 75 bpm pulses
    front = beat * 1.4
    shock = np.exp(-((g.r - front) / 0.1) ** 2) * (1 - beat)
    flash = math.exp(-beat * 8)
    base = hsv(g.a / (2 * math.pi) + g.r - t * 0.5, 1.0, 0.55 + 0.45 * np.cos(g.r * 12 - t * 8))
    white = np.ones_like(base)
    mix = np.clip(shock + flash * np.exp(-(g.r / 0.3) ** 2), 0, 1)[..., None]
    return base * (1 - mix) + white * mix


SCENES = (spiral, ripples, plasma, pinwheel, blobs, kaleidoscope, hyperspace, finale)


def frame(g, t):
    total = SCENE * len(SCENES)
    k = min(int(t // SCENE), len(SCENES) - 1)
    local = t - k * SCENE
    img = SCENES[k](g, t)
    if local > SCENE - FADE and k + 1 < len(SCENES):   # crossfade into the next scene
        w = (local - (SCENE - FADE)) / FADE
        w = w * w * (3 - 2 * w)
        img = img * (1 - w) + SCENES[k + 1](g, t) * w
    fade = min(t / FADE, (total - t) / FADE, 1.0)      # in from and out to black
    img = img * max(fade, 0.0)
    img[g.r > 1.02] = 0                                 # off the disc
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-o", "--output", default="demo.mp4")
    p.add_argument("--size", type=int, default=264, help="square frame size (264)")
    args = p.parse_args(argv)
    g = Grid(args.size)
    n = int(SCENE * len(SCENES) * FPS)
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{args.size}x{args.size}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", args.output], stdin=subprocess.PIPE)
    try:
        for i in range(n):
            enc.stdin.write(frame(g, i / FPS).tobytes())
            if i % FPS == 0:
                print(f"\r{i // FPS:3d}/{n // FPS} s", end="", file=sys.stderr, flush=True)
    finally:
        enc.stdin.close()
        rc = enc.wait()
    print(f"\rwrote {args.output}: {n} frames, {n / FPS:g} s", file=sys.stderr)
    return rc


if __name__ == "__main__":
    sys.exit(main())

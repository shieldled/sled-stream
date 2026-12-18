# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""An SVG diagram of a mapping: the canvas grid with its coordinates, each matrix's
outline, every LED, the data path in LED order with arrows, LED numbers along the path,
a tag where each output's cable enters, the link between segments chained on one
output, and a legend.

Each output has one colour. An LED's number is its position on its output (what the
strip's controller counts), so a second panel chained after a 256-LED one starts at 256.
"""
from __future__ import annotations

import base64
import math
import struct
import zlib
from html import escape

import numpy as np

from .mapping import Mapping

COLOURS = ["#2563eb", "#ea580c", "#16a34a", "#9333ea", "#dc2626", "#0d9488", "#db2777",
           "#92400e"]
FONT = "font-family='DejaVu Sans, Helvetica, Arial, sans-serif'"
TAG_W, TAG_H = 46, 18


def png_bytes(img: np.ndarray) -> bytes:
    h, w, _ = img.shape
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def _f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _tick_step(n):
    for step in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024):
        if n / step <= 16:
            return step
    return 2048


def _nice_every(n, want=12):
    raw = max(1, n / want)
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if step >= raw:
            return step
    return 1000


def _runs(pts):
    """Split a path into straight runs: lists of consecutive LED indices sharing a step."""
    runs, cur, d0 = [], [0], None
    for k in range(1, len(pts)):
        d = pts[k] - pts[k - 1]
        n = math.hypot(*d)
        d = tuple(np.round(d / n, 6)) if n else (0.0, 0.0)
        if d0 is None or d == d0:
            cur.append(k)
        else:
            runs.append(cur)
            cur = [k - 1, k]
        d0 = d
    runs.append(cur)
    return runs


def _describe(seg):
    if seg.type == "matrix":
        s = f"matrix {seg.width} x {seg.height}, {seg.origin}, {seg.order}"
        s += ", serpentine" if seg.serpentine else ""
        s += f", scale {_f(seg.scale)}" if seg.scale != 1 else ""
    elif seg.type == "line":
        s = f"line of {seg.count}"
    else:
        s = "points"
    return s + (", reversed" if seg.reverse else "")


def render_svg(mapping: Mapping, scale: float = 0, frame: np.ndarray | None = None) -> str:
    W, H = mapping.width, mapping.height
    s = scale or max(6.0, min(40.0, 960.0 / max(W, H)))
    leds = mapping.leds
    segs = []
    for seg, sl in mapping.segments:
        segs.append((seg, mapping.points[sl], mapping.index[sl] % leds))

    # where each output's "out N" tag goes: outside the canvas, on the side nearest LED 0
    tags = []
    for seg, pts, num in segs:
        if num[0] != 0:
            continue
        x, y = pts[0]
        dist = {"top": y, "bottom": H - 1 - y, "left": x, "right": W - 1 - x}
        tags.append((seg, min(dist, key=lambda k: (dist[k], list(dist).index(k)))))
    sides = {side for _, side in tags}
    gap = TAG_H + 12
    mt = 40 + (gap if "top" in sides else 0)
    ml = 44 + (TAG_W + 12 if "left" in sides else 0)
    mr = 24 + (TAG_W + 12 if "right" in sides else 0)
    mb = 16 + (gap if "bottom" in sides else 0)
    cw, ch = W * s, H * s
    legend_h = 16 + 20 * len(segs)
    vw, vh = ml + cw + mr, mt + ch + mb + legend_h

    def X(x):  # pixel-centre coordinate -> SVG
        return ml + (x + 0.5) * s

    def Y(y):
        return mt + (y + 0.5) * s

    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{_f(vw)}' height='{_f(vh)}' "
           f"viewBox='0 0 {_f(vw)} {_f(vh)}' {FONT}>",
           "<rect width='100%' height='100%' fill='#ffffff'/>",
           f"<rect x='{_f(ml)}' y='{_f(mt)}' width='{_f(cw)}' height='{_f(ch)}' "
           f"fill='#f6f7f9'/>"]
    if frame is not None:
        uri = base64.b64encode(png_bytes(np.ascontiguousarray(frame))).decode()
        out.append(f"<image x='{_f(ml)}' y='{_f(mt)}' width='{_f(cw)}' height='{_f(ch)}' "
                   f"opacity='0.45' preserveAspectRatio='none' "
                   f"style='image-rendering:pixelated' href='data:image/png;base64,{uri}'/>")
    if s >= 8 and W * H <= 128 * 128:
        grid = [f"M{_f(ml + i * s)} {_f(mt)}v{_f(ch)}" for i in range(1, W)]
        grid += [f"M{_f(ml)} {_f(mt + j * s)}h{_f(cw)}" for j in range(1, H)]
        out.append(f"<path d='{' '.join(grid)}' stroke='#e3e6ea' stroke-width='1'/>")
    out.append(f"<rect x='{_f(ml)}' y='{_f(mt)}' width='{_f(cw)}' height='{_f(ch)}' "
               f"fill='none' stroke='#9aa3ad' stroke-width='1.5'/>")
    fs = 11
    for i in range(0, W, _tick_step(W)):
        out.append(f"<text x='{_f(X(i))}' y='{_f(mt - 8)}' font-size='{fs}' fill='#6b7280' "
                   f"text-anchor='middle'>{i}</text>")
    for j in range(0, H, _tick_step(H)):
        out.append(f"<text x='{_f(ml - 8)}' y='{_f(Y(j) + fs * 0.35)}' font-size='{fs}' "
                   f"fill='#6b7280' text-anchor='end'>{j}</text>")
    out.append(f"<text x='{_f(ml + cw)}' y='{_f(mt - 24)}' font-size='{fs}' fill='#6b7280' "
               f"text-anchor='end'>x →</text>")
    out.append(f"<text x='{_f(ml - 8)}' y='{_f(mt - 8)}' font-size='{fs}' fill='#6b7280' "
               f"text-anchor='end'>y ↓</text>")

    # matrix outlines, with the name faint in the background
    for seg, pts, num in segs:
        if seg.type != "matrix":
            continue
        c = COLOURS[seg.output % len(COLOURS)]
        x0, y0 = ml + seg.x * s, mt + seg.y * s
        w, h = seg.width * seg.scale * s, seg.height * seg.scale * s
        out.append(f"<rect x='{_f(x0 + 2)}' y='{_f(y0 + 2)}' width='{_f(w - 4)}' "
                   f"height='{_f(h - 4)}' rx='{_f(min(8, s / 3))}' fill='{c}' "
                   f"fill-opacity='0.06' stroke='{c}' stroke-width='2'/>")
        size = min(w / max(len(seg.name), 3) * 1.5, h / 2.5)
        out.append(f"<text x='{_f(x0 + w / 2)}' y='{_f(y0 + h / 2 + size * 0.35)}' "
                   f"font-size='{_f(size)}' font-weight='bold' fill='{c}' fill-opacity='0.08' "
                   f"text-anchor='middle'>{escape(seg.name)}</text>")

    r_dot = max(2.0, 0.2 * s)
    sw = max(1.5, 0.08 * s)
    a = max(5.0, 0.3 * s)
    ends, radius = {}, {}
    for seg, pts, num in segs:
        c = COLOURS[seg.output % len(COLOURS)]
        P = np.column_stack([X(pts[:, 0]), Y(pts[:, 1])])
        ends[seg.name] = (P[0], P[-1])
        n = len(P)
        step = np.hypot(*(P[1:] - P[:-1]).T) if n > 1 else np.zeros(0)
        jump = step > 1.6 * np.median(step) if n > 2 else np.zeros(len(step), bool)

        # the path: solid along the strip, faint and dashed where it jumps back
        if n > 1:
            d, pen = [], False
            for k in range(n - 1):
                if jump[k]:
                    pen = False
                    continue
                if not pen:
                    d.append(f"M{_f(P[k][0])} {_f(P[k][1])}")
                    pen = True
                d.append(f"L{_f(P[k + 1][0])} {_f(P[k + 1][1])}")
            if d:
                out.append(f"<path d='{' '.join(d)}' fill='none' stroke='{c}' "
                           f"stroke-width='{_f(sw)}' stroke-linejoin='round' "
                           f"stroke-opacity='0.8'/>")
            jd = " ".join(f"M{_f(P[k][0])} {_f(P[k][1])}L{_f(P[k + 1][0])} {_f(P[k + 1][1])}"
                          for k in np.nonzero(jump)[0])
            if jd:
                out.append(f"<path d='{jd}' fill='none' stroke='{c}' stroke-width='1.2' "
                           f"stroke-opacity='0.45' stroke-dasharray='5 4'/>")

        # straight runs of 3 or more LEDs: a grid, numbered and arrowed per run
        runs = [r for r in _runs(P) if len(r) >= 3]
        grid = 2 <= len(runs) <= 64 and sum(len(r) for r in runs) >= 0.8 * n
        if grid:
            arrows = [r[(len(r) - 1) // 2] for r in runs]
        elif n > 1:
            every = max(1, n // 16)
            arrows = list(range(every // 2, n - 1, every))
        else:
            arrows = []
        all_numbered = n <= 36
        if all_numbered:
            label = set(range(n))
        else:
            label = {r[0] for r in runs} if grid else set()
            if not grid or max(len(r) for r in runs) > 24:
                every = _nice_every(n)
                label |= {k for k in range(n) if num[k] % every == 0}
        label |= {0, n - 1}
        r_lab = max(6.0, (0.3 if all_numbered else 0.4) * s)
        radius[seg.name] = r_lab

        out.append("".join(f"<circle cx='{_f(x)}' cy='{_f(y)}' r='{_f(r_dot)}' fill='#fff' "
                           f"stroke='{c}' stroke-width='1.2'/>" for x, y in P))
        for k in sorted(label):
            x, y = P[k]
            t = str(num[k])
            f = min(r_lab * 0.95, r_lab * 2.6 / max(len(t), 2))
            out.append(f"<circle cx='{_f(x)}' cy='{_f(y)}' r='{_f(r_lab)}' fill='{c}'/>"
                       f"<text x='{_f(x)}' y='{_f(y + f * 0.36)}' font-size='{_f(f)}' "
                       f"font-weight='bold' fill='#fff' text-anchor='middle'>{t}</text>")
        aa = min(a, 0.32 * s) if all_numbered else a
        for k in arrows:
            if k + 1 >= n or jump[k]:
                continue
            (x1, y1), (x2, y2) = P[k], P[k + 1]
            ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
            out.append(f"<path d='M{_f(aa * 0.6)} 0 L{_f(-aa * 0.5)} {_f(aa * 0.5)} "
                       f"L{_f(-aa * 0.5)} {_f(-aa * 0.5)} Z' fill='{c}' stroke='#fff' "
                       f"stroke-width='1' transform='translate({_f((x1 + x2) / 2)} "
                       f"{_f((y1 + y2) / 2)}) rotate({_f(ang)})'/>")

    # chained segments: a dashed cable from one segment's last LED to the next one's first
    first = {(seg.output, int(num[0])): seg for seg, pts, num in segs}
    for seg, pts, num in segs:
        nxt = first.get((seg.output, int(num[-1]) + 1))
        if nxt is None or nxt is seg:
            continue
        c = COLOURS[seg.output % len(COLOURS)]
        (x1, y1), (x2, y2) = ends[seg.name][1], ends[nxt.name][0]
        dx, dy = x2 - x1, y2 - y1
        dn = math.hypot(dx, dy) or 1
        if dn < 1.5 * s:   # neighbours: the numbers already say it
            continue
        bend = min(1.2 * s, dn / 4)
        cx, cy = (x1 + x2) / 2 - dy / dn * bend, (y1 + y2) / 2 + dx / dn * bend
        out.append(f"<path d='M{_f(x1)} {_f(y1)} Q{_f(cx)} {_f(cy)} {_f(x2)} {_f(y2)}' "
                   f"fill='none' stroke='{c}' stroke-width='{_f(max(2, 0.1 * s))}' "
                   f"stroke-dasharray='{_f(max(4, 0.25 * s))} {_f(max(3, 0.15 * s))}'/>")

    # "out N": where the cable from the board's output plugs in
    for seg, side in tags:
        c = COLOURS[seg.output % len(COLOURS)]
        x, y = ends[seg.name][0]
        if side == "top":
            tx, ty, lx, ly = x - TAG_W / 2, mt - 24 - TAG_H, x, mt - 24
        elif side == "bottom":
            tx, ty, lx, ly = x - TAG_W / 2, mt + ch + 8, x, mt + ch + 8
        elif side == "left":
            tx, ty, lx, ly = 4, y - TAG_H / 2, 4 + TAG_W, y
        else:
            tx, ty, lx, ly = ml + cw + 8, y - TAG_H / 2, ml + cw + 8, y
        tx = min(max(tx, 2), vw - TAG_W - 2)
        dn = math.hypot(x - lx, y - ly) or 1
        x, y = x - (x - lx) / dn * radius[seg.name], y - (y - ly) / dn * radius[seg.name]
        out.append(f"<path d='M{_f(lx)} {_f(ly)}L{_f(x)} {_f(y)}' stroke='{c}' "
                   f"stroke-width='2'/><rect x='{_f(tx)}' y='{_f(ty)}' width='{TAG_W}' "
                   f"height='{TAG_H}' rx='4' fill='{c}'/><text x='{_f(tx + TAG_W / 2)}' "
                   f"y='{_f(ty + 13)}' font-size='11' font-weight='bold' fill='#fff' "
                   f"text-anchor='middle'>out {seg.output}</text>")

    # legend
    y = mt + ch + mb + 18
    for seg, pts, num in segs:
        c = COLOURS[seg.output % len(COLOURS)]
        out.append(f"<rect x='{_f(ml)}' y='{_f(y - 11)}' width='14' height='14' rx='3' "
                   f"fill='{c}'/><text x='{_f(ml + 22)}' y='{_f(y)}' font-size='13' "
                   f"fill='#111827'><tspan font-weight='bold'>{escape(seg.name)}</tspan>"
                   f"  output {seg.output}, LEDs {int(num.min())}–{int(num.max())}, "
                   f"{escape(_describe(seg))}</text>")
        y += 20
    out.append("</svg>")
    return "\n".join(out) + "\n"

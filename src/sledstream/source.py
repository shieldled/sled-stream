# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""Video sources, decoded and scaled to the canvas by ffmpeg.

Source strings:
  <file or URL>             anything ffmpeg opens (files, http, rtsp, ...)
  cam:<device>              a V4L2 camera, e.g. cam:/dev/video0 or cam:0
  screen[:<display>]        X11 screen capture, e.g. screen or screen::0.0+0,0
  test:<pattern>            a built-in pattern: bars, testsrc, mandelbrot, life,
                            or color=<name|rrggbb>
"""
from __future__ import annotations

import re
import shutil
import subprocess
import threading
import time

import numpy as np

PATTERNS = {
    "bars": "smptehdbars",
    "testsrc": "testsrc2",
    "mandelbrot": "mandelbrot",
    "life": "life=mold=10:ratio=0.5:death_color=#000000:life_color=#ff8000",
    "rgb": "rgbtestsrc",
}


_URL_PASSWORD = re.compile(r"(://[^/\s:@]*:)[^/\s?#]*@")


def redact(text):
    """`text` with the password of any URL in it (scheme://user:password@host) as ***."""
    return _URL_PASSWORD.sub(r"\1***@", text)


class SourceError(RuntimeError):
    pass


def _fit_filter(fit, w, h):
    if fit == "stretch":
        return f"scale={w}:{h}:flags=area"
    if fit == "contain":
        return (f"scale={w}:{h}:force_original_aspect_ratio=decrease:flags=area,"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black")
    return f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=area,crop={w}:{h}"


def input_args(source, fps, loop=False, realtime=True):
    """ffmpeg arguments for the input side of `source`, and whether it is a live source."""
    if source.startswith("test:"):
        name = source[5:] or "testsrc"
        if name.startswith("color="):
            src = f"color=c={name[6:]}:size=320x240"
        elif name in PATTERNS:
            src = PATTERNS[name]
        else:
            raise SourceError(f"unknown test pattern {name!r}: "
                              f"{', '.join(PATTERNS)} or color=<colour>")
        src += f"{':' if '=' in src else '='}rate={fps:g}"
        return ["-re", "-f", "lavfi", "-i", src], False
    if source.startswith("cam:"):
        dev = source[4:] or "/dev/video0"
        if dev.isdigit():
            dev = f"/dev/video{dev}"
        return ["-f", "v4l2", "-i", dev], True
    if source == "screen" or source.startswith("screen:"):
        disp = source[7:] or ":0.0"
        return ["-f", "x11grab", "-framerate", f"{fps:g}", "-i", disp], True
    args = []
    if loop:
        args += ["-stream_loop", "-1"]
    if realtime:
        args += ["-re"]
    return args + ["-i", source], False


def ffmpeg_command(source, width, height, fit="cover", fps=30.0, loop=False, realtime=True,
                   frames=0):
    if shutil.which("ffmpeg") is None:
        raise SourceError("ffmpeg not found: install it (e.g. apt install ffmpeg)")
    inp, _ = input_args(source, fps, loop, realtime)
    vf = f"fps={fps:g},{_fit_filter(fit, width, height)},format=rgb24"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", *inp,
           "-an", "-sn", "-vf", vf]
    if frames:
        cmd += ["-frames:v", str(frames)]
    return cmd + ["-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"]


class FfmpegSource:
    """Runs ffmpeg and keeps only the newest decoded frame, so a slow consumer never builds
    up latency. `get()` waits for a frame newer than the last one returned."""

    def __init__(self, source, width, height, fit="cover", fps=30.0, loop=False,
                 realtime=True):
        self.width, self.height = width, height
        self.cmd = ffmpeg_command(source, width, height, fit, fps, loop, realtime)
        self.frame_bytes = width * height * 3
        self._cv = threading.Condition()
        self._frame = None
        self._seq = 0
        self._taken = 0
        self._eof = False
        self.decoded = 0
        self.skipped = 0  # decoded frames replaced before anyone took them
        self._proc = None
        self._thread = None

    def start(self):
        self._proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      bufsize=0)
        self._thread = threading.Thread(target=self._read, name="ffmpeg-reader", daemon=True)
        self._thread.start()
        return self

    def _read(self):
        out = self._proc.stdout
        while True:
            buf = bytearray(self.frame_bytes)
            view = memoryview(buf)
            n = 0
            while n < self.frame_bytes:
                k = out.readinto(view[n:])
                if not k:
                    break
                n += k
            if n < self.frame_bytes:
                break
            frame = np.frombuffer(buf, dtype=np.uint8).reshape(self.height, self.width, 3)
            with self._cv:
                if self._seq > self._taken:
                    self.skipped += 1
                self._frame = frame
                self._seq += 1
                self.decoded += 1
                self._cv.notify_all()
        with self._cv:
            self._eof = True
            self._cv.notify_all()

    def get(self, timeout=None):
        """The next frame, or None at the end of the source (or after `timeout` seconds)."""
        deadline = None if timeout is None else time.monotonic() + timeout
        with self._cv:
            while self._seq == self._taken and not self._eof:
                left = None if deadline is None else deadline - time.monotonic()
                if left is not None and left <= 0:
                    return None
                self._cv.wait(left)
            if self._seq == self._taken:
                return None
            self._taken = self._seq
            return self._frame

    @property
    def ended(self):
        """True once ffmpeg has stopped producing frames."""
        return self._eof

    def error(self):
        """ffmpeg's error output once it has exited, or ''."""
        if self._proc is None or self._proc.poll() is None:
            return ""
        err = self._proc.stderr.read().decode(errors="replace").strip()
        return redact(err) if self._proc.returncode else ""

    def stop(self):
        if self._proc and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(2)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait()
        if self._thread:
            self._thread.join(2)

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()


def grab_frame(source, width, height, fit="cover"):
    """One frame of `source` at canvas size, for previews."""
    cmd = ffmpeg_command(source, width, height, fit, fps=30.0, realtime=False, frames=1)
    cmd = [c for c in cmd if c != "-re"]
    r = subprocess.run(cmd, capture_output=True, timeout=30)
    if r.returncode != 0 or len(r.stdout) < width * height * 3:
        raise SourceError(f"ffmpeg could not read {redact(source)!r}: "
                          f"{redact(r.stderr.decode(errors='replace').strip()) or 'no frame'}")
    return np.frombuffer(r.stdout[:width * height * 3], dtype=np.uint8).reshape(height, width, 3)

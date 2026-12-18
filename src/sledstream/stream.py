# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""The streaming loop: source frames in, device frames out."""
from __future__ import annotations

import time
from dataclasses import dataclass

from pyshieldnet.errors import EAdmission, EIO, ESessionDead, SncError

from .color import FrameBuilder
from .config import Config
from .mapping import compile_mapping
from .source import FfmpegSource, redact

PIXEL_MODE = 1


@dataclass
class Stats:
    sent: int = 0
    busy: int = 0           # frames skipped because the device's slot was still full
    reconnects: int = 0


def log(msg):
    print(msg, flush=True)


class Streamer:
    """Streams `source` to a connected `dev` (a pyshieldnet Device) through cfg's mapping."""

    def __init__(self, cfg: Config, dev, source: str, *, loop=None, fps=None, realtime=True,
                 blank_on_exit=True, stats_every=5.0, logger=log):
        self.cfg, self.dev, self.source = cfg, dev, source
        self.loop = cfg.stream.loop if loop is None else loop
        self.fps = fps or cfg.stream.fps
        self.realtime = realtime
        self.blank_on_exit = blank_on_exit
        self.stats_every = stats_every
        self.log = logger
        self.stats = Stats()
        self.prev_mode = None
        self.info = dev.get_device_info(5000)
        if not self.info.has_pixel:
            raise RuntimeError("the device does not take pixel frames")
        self.mapping = compile_mapping(cfg.segments, self.info.strips, self.info.leds,
                                       cfg.canvas.width, cfg.canvas.height)
        need = self.mapping.pixels * 4
        cap = dev.frame_max_len()
        if need > cap:
            raise RuntimeError(f"a frame of {self.info.strips} x {self.info.leds} pixels needs "
                               f"{need} bytes; the device takes at most {cap}")
        self.builder = FrameBuilder(self.mapping, cfg.color, self.info.bpp == 4)

    def _enter_pixel_mode(self):
        mode = self.dev.get_mode(5000)[0]
        if self.prev_mode is None:
            self.prev_mode = mode
        if mode != PIXEL_MODE:
            self.dev.set_mode(PIXEL_MODE, 5000)

    def _reconnect(self, deadline_s=30.0):
        end = time.monotonic() + deadline_s
        while True:
            try:
                self.dev.reconnect()
                self._enter_pixel_mode()
                self.stats.reconnects += 1
                self.log("reconnected")
                return
            except (EAdmission, EIO, ESessionDead):
                if time.monotonic() > end:
                    raise
                time.sleep(1.0)

    def run(self, duration=None):
        st = self.dev.get_status(5000)
        if not st.output_enabled:
            self.log("warning: the device's output is switched off; frames will not show")
        self._enter_pixel_mode()
        dropped0 = st.pixel_frames_dropped
        hinted = False
        c = self.cfg.canvas
        src = FfmpegSource(self.source, c.width, c.height, c.fit, self.fps, self.loop,
                           self.realtime)
        n_map = len(self.mapping.index)
        self.log(f"streaming {redact(self.source)} -> {self.info.strips} x {self.info.leds} LEDs "
                 f"({n_map} mapped, {'RGBW' if self.info.bpp == 4 else 'RGB'}), canvas "
                 f"{c.width} x {c.height}, {self.fps:g} fps")
        t0 = last = time.monotonic()
        sent_last = 0
        frame_no = 0
        try:
            with src:
                while duration is None or time.monotonic() - t0 < duration:
                    frame = src.get(timeout=1.0)
                    if frame is None:
                        if src.ended:
                            err = src.error()
                            if err:
                                raise RuntimeError(f"ffmpeg: {err}")
                            self.log("end of source")
                            break
                        continue
                    px = self.builder.build(frame)
                    try:
                        if self.dev.push_frame(frame_no, px):
                            frame_no += 1
                            self.stats.sent += 1
                        else:
                            self.stats.busy += 1
                    except ESessionDead:
                        self.log("session lost; reconnecting")
                        self._reconnect()
                    now = time.monotonic()
                    if now - last >= self.stats_every:
                        fps = (self.stats.sent - sent_last) / (now - last)
                        msg = (f"{fps:5.1f} fps sent, {self.stats.busy} busy, "
                               f"{src.skipped} source frames skipped")
                        try:
                            ds = self.dev.get_status(1000)
                            dropped = ds.pixel_frames_dropped - dropped0
                            msg += f", device dropped {dropped}"
                            if dropped and not hinted and dropped >= (self.stats.sent // 2):
                                hinted = True
                                self.log("hint: the device drops most frames; is its demo "
                                         "mode on? Turn it off with the button or the "
                                         "control page")
                        except SncError:
                            pass
                        self.log(msg)
                        last, sent_last = now, self.stats.sent
        finally:
            self._finish(frame_no)
        return self.stats

    def _finish(self, frame_no):
        try:
            if self.blank_on_exit:
                for _ in range(50):
                    if self.dev.push_frame(frame_no, self.builder.black()):
                        break
                    time.sleep(0.01)
            for _ in range(50):
                if not self.dev.frame_busy():
                    break
                time.sleep(0.01)
            self.dev.ping(1000)
            if self.prev_mode is not None and self.prev_mode != PIXEL_MODE:
                self.dev.set_mode(self.prev_mode, 2000)
        except SncError as e:
            self.log(f"warning: while stopping: {e}")

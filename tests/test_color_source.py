# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
import shutil

import numpy as np
import pytest

from sledstream.color import FrameBuilder, gamma_lut
from sledstream.config import Color, Segment
from sledstream.mapping import compile_mapping
from sledstream.source import FfmpegSource, grab_frame, input_args, redact

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="no ffmpeg")


def test_gamma_lut():
    assert (gamma_lut(1.0, 1.0) == np.arange(256)).all()
    lut = gamma_lut(2.0, 0.5)
    assert lut[255] == 128 and lut[0] == 0 and lut[128] == 32


def test_frame_builder_rgb_and_rgbw():
    m = compile_mapping([Segment(type="points", output=1, start=1, points=[(0, 0)])], 2, 3, 1, 1)
    frame = np.array([[[200, 100, 50]]], dtype=np.uint8)
    rgb = FrameBuilder(m, Color(gamma=1.0), rgbw=False).build(frame)
    assert len(rgb) == 6 * 4 and rgb[16:20] == bytes([200, 100, 50, 0])
    assert rgb[:16] == bytes(16) and rgb[20:] == bytes(4)
    rgbw = FrameBuilder(m, Color(gamma=1.0, white="min"), rgbw=True).build(frame)
    assert rgbw[16:20] == bytes([150, 50, 0, 50])


def test_input_args():
    assert input_args("cam:2", 30)[0] == ["-f", "v4l2", "-i", "/dev/video2"]
    assert input_args("screen", 25)[0][:4] == ["-f", "x11grab", "-framerate", "25"]
    assert input_args("clip.mp4", 30, loop=True)[0] == ["-stream_loop", "-1", "-re", "-i",
                                                       "clip.mp4"]
    assert input_args("test:color=red", 30)[0][-1] == "color=c=red:size=320x240:rate=30"
    assert input_args("test:bars", 30)[0][-1] == "smptehdbars=rate=30"


@needs_ffmpeg
def test_grab_and_stream_solid_colour():
    f = grab_frame("test:color=red", 6, 4)
    assert f.shape == (4, 6, 3) and (f[..., 0] > 240).all() and (f[..., 1:] < 15).all()
    with FfmpegSource("test:color=blue", 5, 3, fps=60) as src:
        fr = src.get(timeout=5)
        assert fr is not None and fr.shape == (3, 5, 3) and (fr[..., 2] > 240).all()


@needs_ffmpeg
@pytest.mark.parametrize("fit", ["cover", "contain", "stretch"])
def test_fit_modes_give_canvas_size(fit):
    assert grab_frame("test:testsrc", 16, 9, fit).shape == (9, 16, 3)


def test_redact_hides_url_passwords():
    assert redact("rtsp://admin:s3cret@10.0.0.9:554/live") == "rtsp://admin:***@10.0.0.9:554/live"
    assert redact("Error opening http://u:p@cam/x and rtsp://v:q@cam/y") == \
        "Error opening http://u:***@cam/x and rtsp://v:***@cam/y"
    assert redact("rtsp://admin:p@ss@cam/live") == "rtsp://admin:***@cam/live"
    assert redact("rtsp://admin:a:b@cam:554/x") == "rtsp://admin:***@cam:554/x"
    for s in ("rtsp://cam.local/live", "http://user@cam/x", "cam:0", "test:bars", "clip.mp4"):
        assert redact(s) == s

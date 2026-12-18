# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""Colour correction and the device frame: 4 bytes per pixel, R, G, B, W."""
from __future__ import annotations

import numpy as np

from .config import Color
from .mapping import Mapping


def gamma_lut(gamma: float, brightness: float) -> np.ndarray:
    v = np.arange(256, dtype=np.float64) / 255.0
    return np.clip(np.rint(255.0 * brightness * v ** gamma), 0, 255).astype(np.uint8)


class FrameBuilder:
    """Turns a canvas frame into the device's pixel frame through a mapping."""

    def __init__(self, mapping: Mapping, color: Color, rgbw: bool):
        self.mapping = mapping
        self.lut = gamma_lut(color.gamma, color.brightness)
        self.white = rgbw and color.white == "min"
        self.out = np.zeros((mapping.pixels, 4), dtype=np.uint8)  # unmapped LEDs stay dark

    def build(self, frame: np.ndarray) -> bytes:
        rgb = self.lut[self.mapping.sample(frame)]
        px = self.out
        if self.white:
            w = rgb.min(axis=1)
            px[self.mapping.index, :3] = rgb - w[:, None]
            px[self.mapping.index, 3] = w
        else:
            px[self.mapping.index, :3] = rgb
        return px.tobytes()

    def black(self) -> bytes:
        return bytes(self.mapping.pixels * 4)

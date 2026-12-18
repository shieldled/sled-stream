# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
"""End to end: an ffmpeg source streamed to pyshieldnet's emulated device."""
import secrets
import shutil
import time

import pytest
from pyshieldnet.client import Context
from pyshieldnet.device import DeviceEmulator, DeviceHandler, Geometry, local_ipv4

from sledstream.config import parse
from sledstream.stream import Streamer

ADDRS = local_ipv4()
pytestmark = [pytest.mark.skipif(not ADDRS, reason="no non-loopback IPv4 interface"),
              pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="no ffmpeg")]

CFG = {
    "canvas": {"width": 8, "height": 2, "fit": "stretch"},
    "color": {"gamma": 1.0},
    "segment": [{"type": "line", "output": 1, "start": 4, "count": 6,
                 "from": [0, 0], "to": [7, 1]}],
}


def test_solid_colour_reaches_mapped_leds_only():
    handler = DeviceHandler(Geometry(strips=2, leds=16, bpp=3, max_payload=16448))
    handler.mode = 0
    did = secrets.token_bytes(8)
    psk = bytearray(secrets.token_bytes(32))
    emu = DeviceEmulator(handler, did, psk, bind=ADDRS[0], source_check=False)
    with emu, Context() as ctx:
        with ctx.connect(ADDRS[0], emu.port, did, psk, same_host=True) as dev:
            s = Streamer(parse(CFG), dev, "test:color=0x00ff00", stats_every=60,
                         logger=lambda m: None)
            st = s.run(duration=1.5)
            for _ in range(100):  # the final (black) frame arrives asynchronously
                if handler.frame_count >= st.sent + 1:
                    break
                time.sleep(0.01)
    assert st.sent >= 10
    assert handler.mode == 0  # restored on exit
    green = handler.frames[-2].pixels
    assert len(green) == 2 * 16 * 4
    for i in range(32):
        px = green[4 * i:4 * i + 4]
        if 16 + 4 <= i < 16 + 10:
            assert px[1] > 240 and px[0] < 15 and px[2] < 15 and px[3] == 0, i
        else:
            assert px == bytes(4), i
    assert handler.frames[-1].pixels == bytes(2 * 16 * 4)  # blanked on exit

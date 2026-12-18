# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
import os

import pytest

from sledstream.config import ConfigError, load, parse
from sledstream.device import DeviceError, load_psk

MIN = {"canvas": {"width": 8, "height": 4},
       "segment": [{"type": "line", "output": 0, "count": 8, "from": [0, 0], "to": [7, 0]}]}


def test_minimal_defaults():
    c = parse(MIN)
    assert c.canvas.fit == "cover" and c.stream.fps == 30 and c.color.gamma == 2.2
    assert c.device.port == 7700 and c.segments[0].count == 8


@pytest.mark.parametrize("patch,msg", [
    ({"canvas": {"width": 8}}, "'height' is required"),
    ({"canvas": {"width": 8, "height": 4, "fit": "zoom"}}, "must be one of"),
    ({"color": {"brightness": 2}}, "brightness"),
    ({"segment": []}, "at least one"),
    ({"segment": [{"type": "matrix", "output": 0, "width": 2}]}, "'height' is required"),
    ({"segment": [{"type": "line", "output": 0, "count": 2, "from": [0, 0], "to": [1, 0],
                   "bogus": 1}]}, "unknown key"),
    ({"device": {"device_id": "abcd"}}, "16 hex digits"),
    ({"extra": {}}, "unknown key"),
])
def test_errors(patch, msg):
    with pytest.raises(ConfigError, match=msg):
        parse({**MIN, **patch})


def test_device_address_and_points_file(tmp_path):
    (tmp_path / "ring.csv").write_text("# a comment\nx,y\n1,2\n3.5, 4\n")
    (tmp_path / "c.toml").write_text("""
[canvas]
width = 8
height = 8
[device]
address = "192.168.1.5:7800"
instance = "3f9a1c2e-7b40-8d15-a6e2-24ec4a1b2c3d"
psk_file = "k.hex"
[[segment]]
type = "points"
output = 0
file = "ring.csv"
""")
    c = load(str(tmp_path / "c.toml"))
    assert (c.device.address, c.device.port) == ("192.168.1.5", 7800)
    assert c.device.psk_file == os.path.join(str(tmp_path), "k.hex")
    assert c.segments[0].points == [(1.0, 2.0), (3.5, 4.0)]


def test_psk_hex_raw_and_bad(tmp_path):
    key = bytes(range(32))
    h = tmp_path / "k.hex"
    h.write_text(key.hex()[:32] + "\n" + key.hex()[32:] + "\n")
    os.chmod(h, 0o600)
    assert bytes(load_psk(str(h))) == key
    r = tmp_path / "k.bin"
    r.write_bytes(bytes(range(200, 232)))
    os.chmod(r, 0o600)
    assert bytes(load_psk(str(r))) == bytes(range(200, 232))
    b = tmp_path / "bad"
    b.write_text("xyz")
    os.chmod(b, 0o600)
    with pytest.raises(DeviceError, match="64 hex digits"):
        load_psk(str(b))

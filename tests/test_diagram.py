# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from sledstream.cli import main
from sledstream.config import load
from sledstream.diagram import render_svg
from sledstream.mapping import compile_mapping

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
NS = "{http://www.w3.org/2000/svg}"


def svg_for(name, leds):
    cfg = load(EXAMPLES / name)
    m = compile_mapping(cfg.segments, 4, leds, cfg.canvas.width, cfg.canvas.height)
    return ET.fromstring(render_svg(m))


def texts(root):
    return [t.text for t in root.iter(NS + "text") if t.text]


def test_chain_numbers_leds_per_output_and_tags_the_input():
    root = svg_for("chain.toml", 512)
    t = texts(root)
    # numbers are positions on the output: the right panel continues from 256
    for n in ("0", "255", "256", "511"):
        assert n in t
    assert t.count("out 0") == 1          # one cable into output 0
    legend = [e for e in root.iter(NS + "text") if e.find(NS + "tspan") is not None]
    assert [e.find(NS + "tspan").text for e in legend] == ["left", "right"]
    assert "LEDs 256–511" in "".join(legend[1].itertext())


def test_serpentine_rows_numbered_at_each_row_start():
    t = texts(svg_for("panel16.toml", 256))
    # rows zig-zag: row r starts at LED 16 r, alternately at the left and right edge
    assert all(str(16 * r) in t for r in range(16))
    assert "255" in t


def test_two_outputs_two_colours_and_tags():
    root = svg_for("wall.toml", 512)
    t = texts(root)
    assert t.count("out 0") == 1 and t.count("out 1") == 1
    swatches = {r.get("fill") for r in root.iter(NS + "rect")
                if r.get("width") == "14" and r.get("height") == "14"}
    assert len(swatches) == 2


def test_frame_is_embedded_under_the_leds():
    cfg = load(EXAMPLES / "panel16.toml")
    m = compile_mapping(cfg.segments, 4, 256, 16, 16)
    svg = render_svg(m, frame=np.zeros((16, 16, 3), np.uint8))
    assert re.search(r"href='data:image/png;base64,iVBORw0KGgo", svg)


def test_preview_writes_svg_and_refuses_other_formats(tmp_path, capsys):
    out = tmp_path / "m.svg"
    assert main(["preview", str(EXAMPLES / "strip.toml"), "-o", str(out), "--leds", "60"]) == 0
    ET.parse(out)
    assert main(["preview", str(EXAMPLES / "strip.toml"), "-o", str(tmp_path / "m.png"),
                 "--leds", "60"]) == 1
    assert "SVG" in capsys.readouterr().err

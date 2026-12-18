# Copyright (c) 2025-2026 BlackShield LDA
# SPDX-License-Identifier: Apache-2.0
import numpy as np
import pytest

from sledstream.config import ConfigError, Segment
from sledstream.mapping import compile_mapping, segment_points


def matrix(**kw):
    base = dict(type="matrix", output=0, width=3, height=2)
    base.update(kw)
    return Segment(**base)


def xy(seg):
    return [tuple(map(float, p)) for p in segment_points(seg)]


def test_matrix_rows_progressive():
    assert xy(matrix()) == [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]


def test_matrix_rows_serpentine():
    assert xy(matrix(serpentine=True)) == [(0, 0), (1, 0), (2, 0), (2, 1), (1, 1), (0, 1)]


def test_matrix_origin_bottom_right():
    assert xy(matrix(origin="bottom-right")) == [(2, 1), (1, 1), (0, 1), (2, 0), (1, 0), (0, 0)]


def test_matrix_columns_serpentine():
    assert xy(matrix(order="columns", serpentine=True)) == \
        [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0), (2, 1)]


def test_matrix_offset_and_scale():
    # 2 canvas pixels per cell: cell centres at 0.5, 2.5, 4.5 from the offset
    pts = xy(matrix(x=10, y=4, scale=2, height=1))
    assert pts == [(10.5, 4.5), (12.5, 4.5), (14.5, 4.5)]


def test_line():
    s = Segment(type="line", output=0, count=5, start_point=(0, 0), end_point=(8, 4))
    assert xy(s) == [(0, 0), (2, 1), (4, 2), (6, 3), (8, 4)]
    one = Segment(type="line", output=0, count=1, start_point=(3, 2), end_point=(9, 9))
    assert xy(one) == [(3, 2)]


def test_points_and_reverse():
    s = Segment(type="points", output=0, points=[(1, 1), (2, 2), (3, 3)], reverse=True)
    assert xy(s) == [(3, 3), (2, 2), (1, 1)]


def test_compile_indices():
    segs = [matrix(output=1, start=10), Segment(type="line", output=0, count=2,
                                                start_point=(0, 0), end_point=(2, 0))]
    m = compile_mapping(segs, 2, 20, 3, 2)
    assert list(m.index) == [30, 31, 32, 33, 34, 35, 0, 1]
    assert m.pixels == 40


@pytest.mark.parametrize("segs,msg", [
    ([matrix(output=2)], "output 2 does not exist"),
    ([matrix(start=18)], "outputs have 20 LEDs"),
    ([matrix(x=1)], "off the"),
    ([matrix(), matrix(start=5, name="b")], "also mapped by segment 1"),
])
def test_compile_errors(segs, msg):
    with pytest.raises(ConfigError, match=msg):
        compile_mapping(segs, 2, 20, 3, 2)


def test_sample_exact_and_bilinear():
    frame = np.zeros((2, 3, 3), dtype=np.uint8)
    frame[0, 0] = (200, 0, 0)
    frame[0, 1] = (0, 100, 0)
    exact = compile_mapping([matrix()], 1, 6, 3, 2)
    out = exact.sample(frame)
    assert out[0].tolist() == [200, 0, 0] and out[1].tolist() == [0, 100, 0]
    half = compile_mapping([Segment(type="points", output=0, points=[(0.5, 0)])], 1, 1, 3, 2)
    assert half.sample(frame)[0].tolist() == [100, 50, 0]

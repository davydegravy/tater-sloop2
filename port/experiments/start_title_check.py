#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the exact title and blank space on both startup screens."""
from array import array
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tater_title import caption


def verify(filename, rows):
    actual = array("H")
    actual.frombytes(Path(filename).read_bytes())
    assert len(actual) == 240*240
    line = caption("tater for Sloop 2.8.5")
    _, top, _, bottom = line.getbbox()
    y0 = (240 - (bottom-top))//2
    x0 = 120 - line.width//2
    for y in range(rows):
        for x in range(240):
            u, v = x-x0, y-y0+top
            ink = 0 <= u < line.width and top <= v < bottom and line.getpixel((u,v))
            assert actual[y*240+x] == (0x9000 if ink else 0xfe54), (filename, x, y)


if __name__ == "__main__":
    boot, welcome = sys.argv[1:]
    verify(boot, 240)
    verify(welcome, 188)  # The outlined welcome choices start here.
    print("Boot and welcome show only the centered title above the controls.")

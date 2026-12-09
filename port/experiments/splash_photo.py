#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare a real LCD capture of the boot and empty-course welcome to the installer photo."""
from array import array
from pathlib import Path
import sys

PORT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PORT))
from tater_splash import caption, photo


def verify(filename):
    actual = array("H")
    actual.frombytes(Path(filename).read_bytes())
    assert len(actual) == 240*240
    (w,h), pal, pixels = photo(PORT / "installer/tater.png")
    expected = [(r>>3)<<11 | (g>>2)<<5 | b>>3 for r,g,b in pal]
    # Compare the whole width so a leftover stock logo or a coloured border fails.
    for y in range(h*2):
        for x in range(240):
            src_x = (x-(120-w))//2
            i = pixels[(y//2)*w+src_x] if 0 <= src_x < w else 0
            assert actual[(40+y)*240+x] == expected[i], (filename,x,40+y)

    line = caption("for Sloop 2.8.5")
    for y in range(line.height):
        for x in range(240):
            u = x - (120-line.width//2)
            ink = 0 <= u < line.width and line.getpixel((u,y))
            assert actual[(155+y)*240+x] == (0x9000 if ink else expected[0]), (filename,x,155+y)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        verify(f)
    print("Boot and welcome render the installer photograph and exact mixed-case caption across both LCD bands.")

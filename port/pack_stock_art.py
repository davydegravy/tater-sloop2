# SPDX-License-Identifier: GPL-3.0-only
"""Make target-only headers that keep SLOOP's stock UI artwork in LZ4 blocks."""

import math
import re
from pathlib import Path

# This module is copied beside tools/lz4blk.py in the prepared SLOOP tree.
import lz4blk


def compact_header(source, destination, array):
    text = source.read_text()
    definition = re.compile(
        rf"static const uint8_t {array}(?P<shape>(?:\[\d+\])+)"
        r"\s*=\s*\{(?P<data>.*?)\};",
        re.DOTALL,
    )
    match = definition.search(text)
    if not match:
        raise ValueError(f"{source}: expected stock uint8_t array {array}")

    shape = match["shape"]
    data = re.sub(r"/\*.*?\*/", "", match["data"], flags=re.DOTALL)
    tokens = re.sub(r"[\s{},]+", " ", data).split()
    raw = bytes(int(token, 0) for token in tokens)
    expected = math.prod(int(n) for n in re.findall(r"\d+", shape))
    if not raw or len(raw) != expected:
        raise ValueError(f"{array}: expected {expected} stock bytes, found {len(raw)}")

    packed = lz4blk.compress(raw)
    if lz4blk.decompress(packed) != raw:
        raise ValueError(f"{array}: LZ4 round trip failed")
    rows = ["    " + ", ".join(f"0x{x:02x}" for x in packed[i:i + 16]) + ","
            for i in range(0, len(packed), 16)]
    replacement = "\n".join((
        f"#define TATER_PACKED_{array} 1",
        f"static uint8_t {array}{shape};",
        f"static const uint8_t {array}_LZ4[{len(packed)}] = {{", *rows, "};",
    ))
    destination.write_text(text[:match.start()] + replacement + text[match.end():])
    return len(raw), len(packed)


def pack_stock_art(generated):
    """Leave upstream headers in gen/ for host tools. Only target builds use stock-art/."""
    destination = Path(generated).parent / "stock-art"
    destination.mkdir(exist_ok=True)
    for filename, array in (("felucca_font.h", "FONT_S_DATA"),
                            ("felucca_icons.h", "ICON_DATA"),
                            ("sloop_logo.h", "SLOOP_SPLASH_RLE")):
        original, packed = compact_header(generated / filename, destination / filename, array)
        print(f"TATER stock artwork: {array} {original} -> {packed} bytes (lossless)")

# SPDX-License-Identifier: GPL-3.0-only
"""Make target-only headers that keep SLOOP's stock UI artwork in LZ4 blocks."""

import math
import re
from pathlib import Path

# This module is copied beside tools/lz4blk.py in the prepared SLOOP tree.
from stock_lz4 import compress


def fold_glyph_offsets(text):
    """Omit the pinned Terminus table only after checking every generated offset."""
    count, stride = 224, 24
    pattern = r"static const uint16_t FONT_S_OFF\[(\d+)\]\s*=\s*\{([^{}]*)\};"
    tables = list(re.finditer(pattern, text))
    if len(tables) != 1:
        raise ValueError("FONT_S_OFF: expected one generated glyph-offset table")
    table = tables[0]
    offsets = [int(item.strip(), 0) for item in table[2].split(",") if item.strip()]
    if int(table[1]) != count or offsets != list(range(0, count * stride, stride)):
        raise ValueError("FONT_S_OFF: generated offsets differ from the pinned 24-byte glyph layout")
    # Other fonts can keep explicit offset tables. Only this table becomes a null pointer.
    replacement = f"#define TATER_STOCK_GLYPH_STRIDE {stride}u\n#define FONT_S_OFF ((const uint16_t *)0)"
    return text[:table.start()] + replacement + text[table.end():]


def compact_header(source, destination, array):
    text = source.read_text()
    if array == "FONT_S_DATA":
        text = fold_glyph_offsets(text)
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

    packed = compress(raw)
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

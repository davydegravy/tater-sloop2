# SPDX-License-Identifier: GPL-3.0-only
"""Prepare the mixed-case boot title for an FM-1 without a lesson font."""
from pathlib import Path
import struct
import sys

from PIL import Image

FONT = Path(__file__).resolve().parents[1] / "tools/assets/fonts/lessons-font.bin"


def caption(text):
    """Read exact mixed-case glyphs from the default small lesson font before a pack exists."""
    data = FONT.read_bytes()
    face, = struct.unpack_from("<H", data, 4)
    bitmap = face + 6 + data[face]*8
    bits, cap_top = data[face+5], data[face+4]
    glyphs = [struct.unpack_from("<BBbbBxH", data, face+6+(ord(ch)-32)*8) for ch in text]
    line = Image.new("1", (sum(g[4] for g in glyphs), data[face+2]))
    pen = 0
    for w,h,dx,dy,advance,offset in glyphs:
        for y in range(h):
            for x in range(w):
                bit = (y*w+x)*bits
                at = bitmap + offset + bit//8
                pair = int.from_bytes(data[at:at+2], "big")
                alpha = (pair >> (16-bits-bit%8)) & ((1<<bits)-1)
                if alpha >= 1 << (bits-1):
                    line.putpixel((pen+dx+x, dy-cap_top+y), 255)
        pen += advance
    return line


TITLE = "tater for Sloop 2.8.5"


def encode(dest):
    line = caption(TITLE)
    _, top, _, bottom = line.getbbox()
    glyphs = line.crop((0, top, line.width, bottom))
    rows = [", ".join(f"0x{n:02x}" for n in row)
            for row in (glyphs.crop((0,y,line.width,y+1)).tobytes() for y in range(glyphs.height))]
    dest.write_text("/* Rendered by port/tater_title.py from the small lesson font. */\n"
                    f"#define TATER_TITLE_W {line.width}\n#define TATER_TITLE_H {glyphs.height}\n"
                    "static const uint8_t tater_title_bits[] = {\n" + ",\n".join(rows) + "\n};\n")


if __name__ == "__main__":
    encode(Path(sys.argv[1]))

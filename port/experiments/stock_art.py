#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare stock art with the fitted target C decoder, using the native compiler."""

import argparse
import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path, help="fresh tree from port/prepare-fit.sh")
    args = parser.parse_args()
    tree = args.prepared.resolve()
    tools = tree / "tools"
    sys.path.insert(0, str(tools))
    from pack_stock_art import fold_glyph_offsets, pack_stock_art

    with TemporaryDirectory() as temp:
        root = Path(temp)
        original = root / "gen"
        original.mkdir()
        for asset, filename in (("font", "felucca_font.h"), ("icons", "felucca_icons.h"),
                                ("logo", "sloop_logo.h")):
            subprocess.run([sys.executable, str(tools / f"gen_{asset}.py"), str(original / filename)],
                           check=True)
        pack_stock_art(original)
        # A single nonuniform offset invalidates the implicit-stride representation.
        stock_font = (original / "felucca_font.h").read_text()
        changed, matches = re.subn(r"(FONT_S_OFF\[224\] = \{0, )24,", r"\g<1>25,", stock_font)
        assert matches == 1
        try:
            fold_glyph_offsets(changed)
        except ValueError as error:
            assert "generated offsets differ" in str(error)
        else:
            raise AssertionError("accepted a nonuniform font-offset table")

        code = root / "art_check.c"
        code.write_text(r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void lcd_sync(void) {}
static void lcd_blit(uint32_t x, uint32_t y, uint32_t w, uint32_t h, const uint16_t *px) {
    (void)x; (void)y; (void)w; (void)h; (void)px;
}
#define __attribute__(x)
#include "gfx.c"
#undef __attribute__
static uint32_t st_crc32(const void *p, uint32_t n) { (void)p; (void)n; abort(); }
#include "felucca_icons.h"
#include "sloop_logo.h"
#ifdef TATER_PACKED_FONT_S_DATA
#include "tater_stock_art.h"
#endif
int main(void) {
#ifdef TATER_PACKED_FONT_S_DATA
    tater_expand_stock_art();
#endif
    fwrite(FONT_S_DATA, 1, sizeof FONT_S_DATA, stdout);
    fwrite(ICON_DATA, 1, sizeof ICON_DATA, stdout);
    fwrite(SLOOP_SPLASH_RLE, 1, sizeof SLOOP_SPLASH_RLE, stdout);
    /* Also check the generic explicit-offset path with deliberately reordered glyphs. */
    uint16_t offsets[224];
    for (unsigned i=0; i<224; i++) offsets[i]=(223-i)*24;
    felucca_font_t alternate = FONT_S;
    alternate.off = offsets;
    const felucca_font_t *fonts[] = { &FONT_S, &FONT_L, &alternate };
    for (unsigned f=0; f<3; f++) for (unsigned ch=0; ch<256; ch++) {
        char text[2] = { (char)ch, 0 };
        cv_begin(32, 32, 0x0044);
        int32_t width = text_w(fonts[f], text), end = cv_text(4, 0, fonts[f], text, 0xabcd);
        fwrite(&width, sizeof width, 1, stdout);
        fwrite(&end, sizeof end, 1, stdout);
        fwrite(cv_px, sizeof *cv_px, 32*32, stdout);
    }
    return ferror(stdout) != 0;
}
""")
        output = []
        for headers in (original, root / "stock-art"):
            program = root / (headers.name + "-check")
            subprocess.run(["cc", "-std=c11", "-O2", "-fsanitize=undefined",
                            "-I", str(headers), "-I", str(tree / "firmware/src"),
                            str(code), "-o", str(program)], check=True)
            output.append(subprocess.check_output([str(program)], timeout=15))
        if output[0] != output[1]:
            raise ValueError("fitted artwork, font metrics or glyph rendering differs from stock")
        print("Stock artwork, glyph pixels and metrics match for all 256 character codes "
              "at both sizes and for an alternate font with explicit offsets.")


if __name__ == "__main__":
    main()

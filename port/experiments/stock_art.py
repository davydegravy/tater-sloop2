#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare stock art with the fitted target C decoder, using the native compiler."""

import argparse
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
    from pack_stock_art import pack_stock_art

    with TemporaryDirectory() as temp:
        root = Path(temp)
        original = root / "gen"
        original.mkdir()
        for asset, filename in (("font", "felucca_font.h"), ("icons", "felucca_icons.h"),
                                ("logo", "sloop_logo.h")):
            subprocess.run([sys.executable, str(tools / f"gen_{asset}.py"), str(original / filename)],
                           check=True)
        pack_stock_art(original)
        # Both native programs use the actual stock glyph metrics type and headers.
        gfx = (tree / "firmware/src/gfx.c").read_text()
        font_decl = gfx.split("typedef struct {", 1)[1].split("} felucca_font_t;", 1)[0]
        code = root / "art_check.c"
        code.write_text("#include <stdint.h>\n#include <stdio.h>\n" +
                        "typedef struct {" + font_decl + "} felucca_font_t;\n" + r"""
#include "felucca_font.h"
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
            raise ValueError("fitted graphics differ from stock")
        print(f"Stock and target decoder match across {len(output[0]):,} artwork bytes.")


if __name__ == "__main__":
    main()

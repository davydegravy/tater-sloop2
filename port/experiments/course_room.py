#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare the actual fitted C boot decoder against every original drum and DSP value."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path, help="pinned stock source (firmware/ or a prepared tree)")
    parser.add_argument("--asan", action="store_true", help="also run AddressSanitizer where supported")
    args = parser.parse_args()
    stock = args.stock.resolve()
    port = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(port), str(stock / "tools")]
    from pack_course_room import pack_course_room
    from pack_stock_art import pack_stock_art

    with TemporaryDirectory() as temp:
        root = Path(temp)
        original = root / "gen"
        original.mkdir()
        for gen, filename in (("drumkits", "felucca_drumkits.h"), ("tables", "felucca_tables.h"),
                              ("font", "felucca_font.h"), ("icons", "felucca_icons.h"),
                              ("logo", "sloop_logo.h")):
            subprocess.run([sys.executable, str(stock / f"tools/gen_{gen}.py"), str(original / filename)],
                           check=True)
        pack_stock_art(original)
        pack_course_room(original)
        drums = (stock / "firmware/src/drum_synth.c").read_text()
        declarations = drums[drums.index("typedef struct {"):drums.index('#include "felucca_drumkits.h"')]
        gfx = (stock / "firmware/src/gfx.c").read_text()
        font = gfx.split("typedef struct {", 1)[1].split("} felucca_font_t;", 1)[0]
        code = root / "check.c"
        code.write_text("#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n" +
                        declarations + "typedef struct {" + font + "} felucca_font_t;\n" + r"""
#include "felucca_tables.h"
#include "felucca_drumkits.h"
#include "felucca_font.h"
#include "felucca_icons.h"
#include "sloop_logo.h"
#ifdef TATER_PACKED_KITS
#include "tater_stock_art.h"
#endif
int main(void)
{
#ifdef TATER_PACKED_KITS
    /* Poison the destinations to detect accidental reliance on zeroed storage. */
    memset(DS_KITS, 0xaa, sizeof DS_KITS);
    memset(SINE, 0xaa, sizeof SINE);
    memset(PITCH_OCT, 0xaa, sizeof PITCH_OCT);
    memset(TANH_Q15, 0xaa, sizeof TANH_Q15);
    memset(FM6_EXP2, 0xaa, sizeof FM6_EXP2);
    tater_expand_stock_art();
#endif
    for (unsigned i = 0; i < DS_NKITS; i++) {
        const dkit_t *kit = &DS_KITS[i];
        fwrite(kit->name, 1, strlen(kit->name) + 1, stdout);
        fwrite(kit->style, 1, strlen(kit->style) + 1, stdout);
        putchar(kit->crush);
        fwrite(kit->s, 1, sizeof kit->s, stdout);
    }
    fwrite(SINE, 1, sizeof SINE, stdout);
    fwrite(PITCH_OCT, 1, sizeof PITCH_OCT, stdout);
    fwrite(TANH_Q15, 1, sizeof TANH_Q15, stdout);
    fwrite(FM6_EXP2, 1, sizeof FM6_EXP2, stdout);
    return ferror(stdout) != 0;
}
""")
        output = []
        for headers in (original, root / "stock-art"):
            program = root / (headers.name + "-check")
            subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-O2", "-Wall", "-Werror",
                            "-fsanitize=" + ("address,undefined" if args.asan else "undefined"),
                            "-fno-sanitize-recover=all",
                            "-I", str(headers), "-I", str(port), str(code), "-o", str(program)], check=True)
            output.append(subprocess.check_output([str(program)], timeout=20))
        if output[0] != output[1]:
            first = next((i for i, (ref, got) in enumerate(zip(*output)) if ref != got), None)
            raise ValueError(f"stock and decoded sounds differ at byte {first}")
        print(f"All 32 named kits, 512 sounds and four DSP tables match stock ({len(output[0]):,} bytes).")


if __name__ == "__main__":
    main()

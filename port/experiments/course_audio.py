#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Render all factory drum kit voices using SLOOP's own renderer and the fitted C boot path."""
import argparse
import hashlib
from pathlib import Path
import os
import subprocess
import sys
import tempfile


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stock", type=Path, help="pinned SLOOP source or a prepared build tree")
    p.add_argument("headers", type=Path, help="upstream generated headers (build/gen)")
    args = p.parse_args()
    source, gen = args.stock.resolve(), args.headers.resolve()
    port = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(port), str(source / "tools")]
    from pack_course_room import pack_course_room
    from pack_stock_art import pack_stock_art
    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        original = td / "gen"
        original.symlink_to(gen, target_is_directory=True)
        pack_stock_art(original)
        pack_course_room(original)
        gfx = (source / "firmware/src/gfx.c").read_text()
        decl = gfx[gfx.index("typedef struct {"):gfx.index("} felucca_font_t;") + len("} felucca_font_t;")]
        # Run the original musical stimulus and the complete stock DSP without altering
        # either. The fitted native program expands the same data before host initialisation.
        code = (source / "tests/drum_level.c").read_text().replace("#undef main", "#undef main\n" +
                decl + '\n#include "felucca_font.h"\n#include "felucca_icons.h"\n#include "sloop_logo.h"\n'
                '#ifdef TATER_PACKED_KITS\n#include "tater_stock_art.h"\n#endif').replace(
                "    host_tracks_init();", "#ifdef TATER_PACKED_KITS\n    tater_expand_stock_art();\n#endif\n    host_tracks_init();")
        test = td / "audio.c"
        test.write_text(code)
        digests = []
        for headers in (original, td / "stock-art"):
            exe = td / "audio"
            subprocess.run([os.environ.get("CC", "cc"), "-std=gnu11", "-O2", "-Wno-macro-redefined", "-Wno-int-to-pointer-cast",
                            "-I", str(headers), "-I", str(gen), "-I", str(source / "firmware/src"),
                            "-I", str(source / "firmware/hal"), "-I", str(source / "tests"),
                            "-I", str(port), str(test), "-lm", "-o", str(exe)], check=True)
            pcm = td / "drums.pcm"
            subprocess.run([str(exe), str(pcm)], check=True, timeout=180)
            h = hashlib.sha256()
            with pcm.open("rb") as fp:
                for block in iter(lambda: fp.read(1 << 20), b""):
                    h.update(block)
            expected_size = 32 * 16 * (44100 * 2 // 32) * 32 * 4
            if pcm.stat().st_size != expected_size:
                raise ValueError(f"expected {expected_size} rendered PCM bytes")
            digests.append(h.hexdigest())
        if digests[0] != digests[1]:
            raise ValueError(f"stock/fitted PCM mismatched {digests}")
        print(f"32 factory kits × 16 drum sounds × two seconds: {expected_size:,} PCM bytes match. SHA-256 {digests[0]}")


if __name__ == "__main__":
    main()

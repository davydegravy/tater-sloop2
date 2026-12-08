#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the reference course checksum after saving progress, entirely in memory.

Usage: python3 port/experiments/pack_crc.py /path/to/teachie-beachie-fm1
"""

import argparse
from pathlib import Path
import runpy
import struct
import sys
from zlib import crc32


def installation_crc(data, pack_end, logo_start):
    """Recreate the transfer CRC by treating the progress area as freshly erased."""
    checksum = crc32(data[:pack_end])
    checksum = crc32(b"\xff" * (logo_start - pack_end), checksum)
    return crc32(data[logo_start:], checksum)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="complete Teachie Beachie checkout")
    packer_path = parser.parse_args().checkout.expanduser().resolve() / "tools" / "mkcourse.py"
    if not packer_path.is_file():
        parser.error(f"missing reference packer at {packer_path}")
    sys.dont_write_bytecode = True
    packer = runpy.run_path(str(packer_path))
    pack, lessons, _ = packer["build"](1, 30)
    header, data = packer["slot_image"](pack)
    size, expected, logo_start, logo_size = struct.unpack_from("<IIII", header, 16)
    pack_end = struct.unpack_from("<H", pack, 4)[0]
    assert pack[:4] == b"TPC4" and pack[6] == len(lessons) == 30
    assert size == len(data) == logo_start + logo_size
    assert len(pack) == pack_end < logo_start and data[:pack_end] == pack
    assert data[pack_end:logo_start] == b"\xff" * (logo_start - pack_end)
    assert data[logo_start:logo_start + 4] == b"TPL1" and logo_size > 6
    assert crc32(data) == installation_crc(data, pack_end, logo_start) == expected

    resumed = bytearray(data)
    resumed[pack_end] = 0x0f  # First four-set-bit record: lesson one in course.inc.
    assert crc32(resumed) != expected
    assert installation_crc(resumed, pack_end, logo_start) == expected

    first_lesson = struct.unpack_from("<H", pack, 8)[0]
    for index in (first_lesson + 2, logo_start + 6):  # Lesson title and picture data.
        damaged = resumed.copy()
        damaged[index] ^= 1
        assert installation_crc(damaged, pack_end, logo_start) != expected
    print(f"30 lessons, {pack_end:,} pack bytes, {logo_size:,} logo bytes. "
          f"CRC {expected:08x} survives a progress write with the gap treated as erased. "
          "Changes to either lesson text or picture data were detected.")


if __name__ == "__main__":
    main()

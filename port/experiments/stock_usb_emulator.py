#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Prove USB MIDI, flash reboot and interrupted writes with stock SLOOP 2.8.5."""

import argparse
from pathlib import Path
import shutil
import struct
import zlib

from usb_emulator import pack7, run_shot, sysex, u21


SAMPLE_BASES = (0xA0000, 0xB4000, 0xC8000, 0xE7000)
SAMPLE_BYTES = 0x14000
SAMPLE_DATA = 512
KIT_NAME = b"TEST KIT"
EMPTY_SAMPLE_SLOT = bytes(3)
PAIR_SAMPLE_INFO = bytes((4, 80)) + EMPTY_SAMPLE_SLOT * 2 + (b"\x01" + KIT_NAME + b"\0\x01") * 2
DRUM_KIT_PARAMETER = 63
DRUM_KIT_PAIR = 41


def sample_slot(note, value):
    """One 512-sample ADPCM drum zone in the stock 480-byte sample header."""
    data = bytes([value]) * 256
    header = struct.pack("<4sHBB8sIIII", b"FSMP", 1, 1, 0, KIT_NAME, len(data), zlib.crc32(data), 0, 0)
    zone = struct.pack("<IIIIIhhBBBB", 0, 512, 0, 511, 32768, note * 16, 0, 0, note, note, 0)
    return (header + zone).ljust(480, b"\0"), data


def sample_requests(slot, start, header, data):
    return [(start, sysex(11, (slot,))),
            (start + 100, sysex(12, (slot, *u21(SAMPLE_DATA), *pack7(data)))),
            (start + 200, sysex(13, (slot, *pack7(header))))]


def expect_sample_writes(shot, slot, start):
    shot.expect_reply(11, (slot, 0), start, start + 100)
    shot.expect_reply(12, (slot, *u21(SAMPLE_DATA), 0), start + 100, start + 200)
    shot.expect_reply(13, (slot, 0), start + 200, start + 300)


def sample_bytes(flash_file, slot):
    with flash_file.open("rb") as flash:
        flash.seek(SAMPLE_BASES[slot])
        result = flash.read(SAMPLE_BYTES)
    if len(result) != SAMPLE_BYTES:
        raise AssertionError(f"Incomplete USR{slot + 1} in {flash_file}")
    return result


def prepare_neighbor_kit(emulator, stock, output):
    """Build a two-half kit using stock USB operations. Leave USR1 and USR2 erased."""
    flash = output / "flash.bin"
    pair = ((2, 2200, *sample_slot(36, 0x27)), (3, 2600, *sample_slot(38, 0xA4)))
    usb = [(2000, sysex(25)), (2100, sysex(9, (2, 0)))]
    for slot, start, header, data in pair:
        usb.extend(sample_requests(slot, start, header, data))
    kit = (3, DRUM_KIT_PARAMETER, DRUM_KIT_PAIR, 64)
    usb.extend(((3000, sysex(15)), (3100, sysex(31, kit)), (3200, sysex(9, (1, 0)))))
    setup = run_shot(emulator, stock, output / "setup", duration=3700, usb=usb, flash=flash)
    setup.expect_reply(25, (0,), 2000, 2100)
    setup.expect_reply(9, (2, 0, 0), 2100, 2200)
    for slot, start, header, data in pair:
        expect_sample_writes(setup, slot, start)
        saved = sample_bytes(flash, slot)
        assert saved[:480] == header and saved[SAMPLE_DATA:SAMPLE_DATA + len(data)] == data
    setup.expect_reply(15, PAIR_SAMPLE_INFO, 3000, 3100)
    setup.expect_reply(31, kit, 3100, 3200)
    setup.expect_reply(9, (1, 0, 1), 3200)
    for slot in (0, 1):
        assert sample_bytes(flash, slot) == b"\xff" * SAMPLE_BYTES
    # A separate virtual machine proves that the project and both kit halves are on flash.
    usb = [(2000, sysex(9, (2, 0))), (2100, sysex(9, (0, 0))),
           (2200, sysex(31, kit[:2])), (2300, sysex(15))]
    reboot = run_shot(emulator, stock, output / "reboot", duration=2550, usb=usb, flash=flash)
    reboot.expect_reply(9, (2, 0, 1), 2000, 2100)
    reboot.expect_reply(9, (0, 0, 1), 2100, 2200)
    reboot.expect_reply(31, kit, 2200, 2300)
    reboot.expect_reply(15, PAIR_SAMPLE_INFO, 2300)
    return flash


def check_power_cut(emulator, stock, output, original):
    flash = output / "cut-flash.bin"
    shutil.copyfile(original, flash)
    header, data = sample_slot(40, 0x36)
    # With the calibrated flash, the first operation erases the header sector and
    # the second programs the first page. Cut during that program before END.
    requests = sample_requests(1, 2000, header, data)[:2]
    cut = run_shot(emulator, stock, output / "power-cut", duration=2750, usb=requests, flash=flash, flash_cut=2)
    cut.expect_reply(11, (1, 0), 2000, 2100)
    assert cut.power_cut_at == 2, cut.log
    # 0.4.0 models the flash losing power while the CPU can still acknowledge.
    cut.expect_reply(12, (1, *u21(SAMPLE_DATA), 0), 2100)
    saved = sample_bytes(flash, 1)
    assert saved[:SAMPLE_DATA] == b"\xff" * SAMPLE_DATA
    assert saved[SAMPLE_DATA:SAMPLE_DATA + 128] == data[:128]
    assert saved[SAMPLE_DATA + 128:SAMPLE_DATA + 256] == b"\xff" * 128
    reboot = run_shot(emulator, stock, output / "after-cut", duration=2300,
                      usb=[(2000, sysex(15))], flash=flash)
    reboot.expect_reply(15, PAIR_SAMPLE_INFO, 2000)
    for slot in (2, 3):
        assert sample_bytes(original, slot) == sample_bytes(flash, slot)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "stock", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    original = prepare_neighbor_kit(args.emulator, args.stock, output)
    print(f"Stock USB MIDI PING and saved USR3+4 kit survived reboot in {original}.", flush=True)
    check_power_cut(args.emulator, args.stock, output, original)
    print("Stock flash lost power halfway through a page program, preserved both kit slots, and rebooted.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Capture the stock synth and drum parameters for HOUSE ONE from a fresh 2.8.5 emulator."""
import argparse
from pathlib import Path
import struct
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from usb_emulator import run_shot, sysex


def wire_int(value, size):
    return bytes((value >> (7 * i)) & 127 for i in range(size))


def unpack7(payload):
    data = bytearray()
    for pos in range(0, len(payload), 8):
        mask = payload[pos]
        data.extend(b | ((mask >> i & 1) << 7) for i, b in enumerate(payload[pos + 1:pos + 8]))
    return data


def capture(live, stock, work):
    # MONO BASS, FM PLUCK and M1 PIANO in the SLOOP 2.8.5 factory banks.
    commands = []
    for track, engine, preset in [(0, 0, 18), (1, 1, 20), (2, 1, 4)]:
        commands.extend((sysex(27, [track]), sysex(8, [engine, preset])))
    commands.extend((sysex(27, [3]), sysex(3, bytes([0, 63]) + wire_int(8192 + 15, 2)), sysex(27, [1])))
    commands.append(sysex(34))
    for offset in range(0, 3816, 256):
        size = min(3816 - offset, 256)
        commands.append(sysex(35, bytes([0]) + wire_int(offset, 5) + wire_int(size, 2)))
    usb = [(2200 + 75 * i, command) for i, command in enumerate(commands)]
    shot = run_shot(live.resolve(), stock.resolve(), work.resolve(), duration=usb[-1][0] + 150, usb=usb)
    project = bytearray()
    crc = None
    for _, packet in shot.messages:
        if packet[:4] != b"\xf0\x7dFL" or packet[-1] != 247:
            continue
        if packet[4] == 34:
            assert packet[5] == packet[7] == 0, packet
            crc = sum(b << (7 * i) for i, b in enumerate(packet[13:18]))
        elif packet[4] == 35:
            assert packet[5:7] == bytes(2), packet
            assert sum(b << (7 * i) for i, b in enumerate(packet[7:12])) == len(project)
            decoded = unpack7(packet[14:-1])
            assert len(decoded) == (packet[12] | packet[13] << 7)
            project.extend(decoded)
    assert len(project) == 3816 and zlib.crc32(project) == crc
    for k, sound in enumerate([(0, 18), (1, 20), (1, 4)]):
        assert struct.unpack_from("BB", project, 76 + 934*k + 132) == sound
    assert struct.unpack_from("<h", project, 76 + 3*934 + 106)[0] == 15
    return project


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("live", "stock", "new_work_directory", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.write_bytes(capture(args.live, args.stock, args.new_work_directory))

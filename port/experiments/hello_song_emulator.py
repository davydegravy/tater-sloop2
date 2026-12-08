#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Seed a distinct song using SLOOP's editor and inspect the resulting virtual flash."""
import argparse
from pathlib import Path
import shutil
import struct
import zlib

from usb_emulator import run_shot, sysex


MARKERS = ((93, 42), (97, 46), (101, 49), (107, 54), (111, 58))
# Working project and four section objects, in the stock flash driver's A/B order.
OBJECTS = {0: (7, 0x9F000, 0xFE000),
           **{2 + slot: (1 + slot, 0x97000 + 8192 * slot, 0x98000 + 8192 * slot)
              for slot in range(4)}}
SETTINGS = (0, 0xFC000, 0xFD000)
LABEL = {0: "working loop", 2: "A", 3: "B", 4: "C", 5: "D"}
PROJECT_LENGTH = 3816
TRACK_BASE, TRACK_LENGTH, TRACK_STEPS = 76, 934, 134


def current_object(flash, locations):
    """Check both flash commit headers and payload CRCs, just as storage.c::st_current does."""
    object_type, *addresses = locations
    good = []
    for copy, start in enumerate(addresses):
        h = flash[start:start + 32]
        magic, kind, index, seq, length, crc, _, _, hcrc = struct.unpack("<IHH6I", h)
        if (magic, kind, index) != (0x554C4546, object_type, copy) or length > 3840 or zlib.crc32(h[:-4]) != hcrc:
            continue
        data = flash[start + 256:start + 256 + length]
        if len(data) == length and zlib.crc32(data) == crc:
            good.append((seq, -copy, data))
    assert good, f"no committed storage object of type {object_type}"
    return max(good)[2]


def project(raw):
    assert len(raw) == PROJECT_LENGTH and raw[:8] == struct.pack("<4sI", b"6NUF", PROJECT_LENGTH)
    checksum = 0x811c9dc5
    for byte in raw[:-4]:
        checksum = (checksum ^ byte) * 16777619 & 0xffffffff
    assert checksum == struct.unpack_from("<I", raw, len(raw) - 4)[0]
    g = struct.unpack_from("<32h", raw, 8)
    rows = []
    for track in range(4):
        base = TRACK_BASE + track * TRACK_LENGTH
        steps = [raw[base + TRACK_STEPS + 10 * step:base + TRACK_STEPS + 10 * (step + 1)]
                 for step in range(64)]
        if track == 3:
            events = {step: struct.unpack_from("<H", s)[0] for step, s in enumerate(steps) if s[0] or s[1]}
        else:
            events = {step: tuple(s[:s[4]]) for step, s in enumerate(steps) if s[4] and s[5] == 0}
        rows.append(dict(engine=raw[base + 132], preset=raw[base + 133],
                         length=struct.unpack_from("<h", raw, base + 58)[0], events=events))
    return dict(bpm=g[0], selected=raw[72], tracks=rows)


def disk_song(path):
    image = path.read_bytes()
    projects = {key: current_object(image, locations) for key, locations in OBJECTS.items()}
    settings = current_object(image, SETTINGS)
    return projects, settings[48:84]


def make_fixture(emulator, firmware, output, *, seed=None):
    """Write unique tempo and track-1 step-1 pitches to A/B/C/D and the autosaved working loop."""
    output.mkdir(parents=True)
    flash = output / "flash.bin"
    if seed is not None:
        shutil.copyfile(seed, flash)
    actions = [(2000, sysex(25))]
    # Deliberately enable a track 3 selection and a MIDI clock preference unrelated to the lesson.
    # Setup must select the lead, while clock output must still be on for the transport test.
    actions.extend(((2100, sysex(27, (2,))), (2200, sysex(3, (1, 48, 1, 64)))))
    for index, (tempo, note) in enumerate(MARKERS):
        time = 2400 + 500 * index
        actions.extend(((time, sysex(3, (1, 0, tempo, 64))),
                        (time + 80, sysex(30, (0, 0, 1, note, 0, 0, 0, 0, 0, 96)))))
        if index < 4:
            actions.append((time + 190, sysex(9, (1, index))))
    seeded = run_shot(emulator, firmware, output / "seed", duration=23500, flash=flash, usb=actions)
    seeded.expect_reply(25, (0,), 2000, 2100)
    for index, (tempo, _) in enumerate(MARKERS):
        time = 2400 + 500 * index
        seeded.expect_reply(3, (1, 0, tempo, 64), time, time + 80)
        if index < 4:
            seeded.expect_reply(9, (1, index, 1), time + 190, time + 500)
    saved, _ = disk_song(flash)
    for key, (bpm, note) in zip((2, 3, 4, 5, 0), MARKERS):
        parsed = project(saved[key])
        assert (parsed["bpm"], parsed["selected"], parsed["tracks"][0]["events"][0]) == (bpm, 2, (note,)), (key, parsed)
    reboot = run_shot(emulator, firmware, output / "reboot", duration=2500, flash=flash,
                      usb=[(2000, sysex(2, (1, 0))), (2150, sysex(27)), (2300, sysex(30, (0, 0)))])
    reboot.expect_reply(2, (1, 0, 111, 64), 2000, 2150)
    assert reboot.replies(27, 2150, 2300)[0][:2] == bytes((2, 4)), reboot.log
    assert reboot.replies(30, 2300)[0][:4] == bytes((0, 0, 1, 58)), reboot.log
    return flash


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "firmware", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print("All five distinct musical markers survived a reboot:", make_fixture(args.emulator, args.firmware, args.output))

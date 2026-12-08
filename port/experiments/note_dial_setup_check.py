#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check lesson 8 against SLOOP's committed native projects before any key entry."""
import argparse
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from house_one import SCORE, make_sections
from hello_song_emulator import (LABEL, SETTINGS, TRACK_BASE, TRACK_LENGTH, TRACK_STEPS,
                                current_object, disk_song, project)


def advance_enabled(settings):
    # project.c settings_write: persist_t (88), four synth kits (1464), then
    # optional MIDI LEARN / preferences. Older settings use advance-on-release.
    midi = settings[88 + 1464:]
    assert len(midi) in (0, 32, 36, 40), "unrecognized SLOOP MIDI settings size"
    return len(midi) < 36 or not (midi[35] & 0x40)


def check_setup(before, after, advance):
    old, _ = disk_song(before)
    saved, order = disk_song(after)
    original_order, sections = make_sections(json.loads(SCORE.read_text()))
    assert order == original_order, "HOUSE ONE song order changed"
    assert all(old[key] != saved[key] for key in saved), "expected five distinct pre-lesson project markers"
    for slot, reference in enumerate(sections, start=2):
        assert saved[slot] == reference, f"stored section {LABEL[slot]} differs from the course"

    settings = [current_object(path.read_bytes(), SETTINGS) for path in (before, after)]
    assert all(advance_enabled(s) == advance for s in settings), "STEP ADVANCE changed or fixture has wrong mode"
    assert settings[0][:48] + settings[0][84:] == settings[1][:48] + settings[1][84:], "unrelated settings changed"

    actual = saved[0]
    checked = project(actual)  # size, magic, native FNV checksum
    assert (checked["bpm"], checked["selected"]) == (122, 0), "wrong tempo or bass track"
    expected = bytearray(sections[2][:-4])  # the complete four-bar C as stored, excluding its own checksum
    expected[72] = 0
    # The working project takes these settings/commands from the instrument on a stock load.
    for param in (12, 13, 14, 16, 18):  # MIDI, SYNC, ROUTE, SLOT, LOAD
        pos = 8 + 2 * param
        expected[pos:pos + 2] = old[0][pos:pos + 2]
    synth_rest = bytes((0, 0, 0, 0, 0, 2, 0, 0, 0, 0))
    for track in range(4):
        base = TRACK_BASE + track * TRACK_LENGTH
        struct.pack_into("<h", expected, base + 2 * 29, 16)  # LEN
        struct.pack_into("<h", expected, base + 2 * 40, int(track in (1, 2)))  # MUTE
        start = base + TRACK_STEPS
        first = 0 if track == 0 else 16
        empty = bytes(10) if track == 3 else synth_rest
        expected[start + 10 * first:start + 640] = empty * (64 - first)
        expected[start + 640 + first:start + 704] = bytes(64 - first)  # microtiming and fills
        for lock in range(start + 704, base + TRACK_LENGTH, 4):
            if expected[lock] >= first:
                expected[lock:lock + 4] = bytes((255, 0, 0, 0))
    if actual[:-4] != expected:
        pos = next(i for i, v in enumerate(expected) if actual[i] != v)
        raise AssertionError(f"working project differs at byte {pos}: {actual[pos]} != {expected[pos]}")
    return [len(t["events"]) for t in checked["tracks"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--advance", choices=("on", "off"), required=True)
    args = parser.parse_args()
    events = check_setup(args.before, args.after, args.advance == "on")
    print(f"All sections and working loop verified. STEP ADVANCE {args.advance}. Events by track: {events}")

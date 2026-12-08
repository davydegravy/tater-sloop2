#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise lesson 2's music through a clean stock SLOOP boot and its ordinary song editor."""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import sys

from hello_emulator import keys_for
from hello_song_audio import RATE, take
from hello_song_emulator import disk_song, project
from host_backup_emulator import Session
from house_one import (REST, SCORE, STEPS_OFFSET, STEP_SIZE, TRACK_OFFSET, TRACK_SIZE,
                       editor_song, encode_song, fnv, make_sections)
from tater_song import write_object
from usb_emulator import run_shot, sysex


BOXES = (1, 5, 7, 9, 13)
PLAY = 2700
UNMUTE = 7100
STOP = 16500


def opening_project(section):
    """Build the test fixture from full C, trimming the working copy as in the bass trial."""
    data = bytearray(section)
    data[72] = 0  # bass
    for track in range(4):
        base = TRACK_OFFSET + track * TRACK_SIZE
        struct.pack_into("<h", data, base + 2 * 29, 16)  # LEN
        struct.pack_into("<h", data, base + 2 * 40, int(track < 3))  # MUTE
        start = base + STEPS_OFFSET
        first = 16 if track < 3 else 0
        data[start + first * STEP_SIZE:start + 64 * STEP_SIZE] = (REST if track < 3 else bytes(10)) * (64 - first)
        timing = start + 64 * STEP_SIZE
        data[timing + first:timing + 64] = bytes(64 - first)  # nudge and fill per step
        for pos in range(timing + 64, base + TRACK_SIZE, 4):
            if data[pos] >= first:
                data[pos:pos + 4] = bytes((255, 0, 0, 0))
    struct.pack_into("<I", data, len(data) - 4, fnv(data[:-4]))
    return bytes(data)


def check_flash(flash, reference, *, bass, mutes, kicks):
    saved, order = disk_song(flash)
    expected_order, sections = reference
    assert order == expected_order and [saved[i] for i in range(2, 6)] == sections, "changed saved song"
    working = project(saved[0])
    assert working["bpm"] == 122 and working["selected"] == (0 if bass else 3), working
    assert [track["length"] for track in working["tracks"]] == [16] * 4
    assert working["tracks"][3]["events"] == {box - 1: 1 for box in kicks}
    m = tuple(struct.unpack_from("<h", saved[0], TRACK_OFFSET + i * TRACK_SIZE + 80)[0] for i in range(4))
    assert m == mutes, (m, mutes)
    opening = opening_project(sections[2])
    for i in range(3):
        a = TRACK_OFFSET + i * TRACK_SIZE + STEPS_OFFSET
        b = TRACK_OFFSET + (i + 1) * TRACK_SIZE
        assert saved[0][a:b] == opening[a:b], f"changed accompaniment on track {i+1}"
    return working


def rms(data):
    samples = array("h")
    samples.frombytes(data)
    if sys.byteorder != "little":
        samples.byteswap()
    return math.sqrt(sum(sample * sample for sample in samples) / len(samples))


def verify(emulator, firmware, directory):
    stock_sha = "b0446effb840740a3aa5c386ce004e79334e4f833d48d82a9eb5edbfde92ae67"
    assert hashlib.sha256(firmware.read_bytes()).hexdigest() == stock_sha, "supply released SLOOP 2.8.5"
    reference = make_sections(json.loads(SCORE.read_text()))
    directory.mkdir(parents=True)
    opening = directory / "opening.bin"
    # With a new flash path the emulator boots the supplied stock executable.
    session = Session(emulator, firmware, opening, directory)
    _, previous = session.capture("clean-stock")
    session.restore("load-house-one", editor_song(encode_song()), previous)
    projects, order = disk_song(opening)
    assert order == reference[0] and [projects[i] for i in range(2, 6)] == reference[1]
    writes = []

    def record(command, payload):
        writes.append((command, payload))
        return payload[:2] + bytes(1)

    write_object(record, 0, opening_project(projects[4]))
    replies = session.send("load-working-project", writes, settle=18000)
    assert replies == [data[:2] + bytes(1) for _, data in writes]
    muted = (1, 1, 1, 0)
    opening_state = check_flash(opening, reference, bass=True, mutes=muted, kicks=())

    edited = directory / "five-kicks.bin"
    shutil.copyfile(opening, edited)
    session = Session(emulator, firmware, edited, directory)
    drum_steps = [bytes((box - 1, 1)) + bytes(12) for box in BOXES]
    requests = [(77, bytes((0,))), (27, bytes((3,))), *((33, step) for step in drum_steps)]
    opening_live, selected, *written = session.send("write-kicks", requests, settle=18000)
    # LIVE state reports transport, track mutes, solo, record and selection.
    assert opening_live[1] == 0 and opening_live[9:13] == bytes((7, 0, 0, 0))
    assert selected[:2] == bytes((3, 4)) and written == drum_steps
    check_flash(edited, reference, bass=False, mutes=muted, kicks=BOXES)

    transport = [(PLAY, "PLAY"), (STOP, "PLAY")]
    band = [transport[0]]
    for i, key in enumerate(("F3", "G3", "A3")):
        at = UNMUTE + 300 * i
        band.extend(((at, "GLO"), (at + 35, key)))
    band.append(transport[1])
    # The three performances share identical PLAY/STOP timing. Only the band run changes mutes.
    runs = (("empty", opening, transport), ("kick", edited, transport), ("band", edited, band))
    with ThreadPoolExecutor(max_workers=3) as pool:
        captures = [pool.submit(take, emulator, firmware, source, directory / label, actions, STOP + 18000)
                    for label, source, actions in runs]
        (empty, _), (kick, kick_flash), (mixed, mix_flash) = [f.result() for f in captures]
    check_flash(kick_flash, reference, bass=False, mutes=muted, kicks=BOXES)
    check_flash(mix_flash, reference, bass=False, mutes=(0, 0, 0, 0), kicks=BOXES)
    assert len(empty) == len(kick) == len(mixed), "unequal capture lengths"

    def window(data, start, end):
        return data[round(start * RATE) * 4:round(end * RATE) * 4]

    # These interiors are well clear of boot latency, unmute, stop and effect tails.
    before = [window(x, 3.5, 6.5) for x in (empty, kick, mixed)]
    after = [window(x, 8.5, 15.0) for x in (empty, kick, mixed)]
    assert before[1] == before[2], "the band differed from the kick before unmuting"
    assert before[0] != before[1] and after[1] != after[2], "expected two audible changes"
    levels = [rms(x) for x in (*before[:2], *after[1:])]
    assert levels[1] > levels[0] and levels[3] > levels[2], levels

    clone = directory / "transport.bin"
    shutil.copyfile(edited, clone)
    times = (2300, 6500, 8400, 16200, 17200)
    shot = run_shot(emulator, firmware, directory / "transport", duration=18000, flash=clone,
                    keys=keys_for(band), usb=[(at, sysex(77, (0,))) for at in times])
    for at, flags, mute_mask in zip(times, (0, 1, 1, 1, 0), (7, 7, 0, 0, 0)):
        reply, = shot.replies(77, at, at + 200)
        assert (reply[1] & 15, reply[9], reply[10]) == (flags, mute_mask, 0), (at, reply)
    counts = [len(t["events"]) for t in opening_state["tracks"]]
    print(f"Section C at 122 BPM, 16 steps on all tracks. Opening event counts {counts}.")
    print(f"Working kick boxes {BOXES} survived unmuting and stopping. Full saved A–D and order match.")
    print(f"Stereo RMS in signed 16-bit units: empty {levels[0]:.2f}, kick {levels[1]:.2f} before the band; "
          f"kick control {levels[2]:.2f}, with band {levels[3]:.2f} after unmuting.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "stock_firmware", "new_directory"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify(args.emulator.resolve(), args.stock_firmware.resolve(), args.new_directory.resolve())

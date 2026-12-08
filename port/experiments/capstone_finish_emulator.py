#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Verify octave, guarded finish and genuine section persistence on a disposable FM-1."""
import argparse
import json
from pathlib import Path

from course_walk import FIT, Panel, lesson_source, plan, scratch_flash
from five_step_emulator import LOCAL, STEP, guide
from hello_emulator import seeded
from hello_song_emulator import OBJECTS, current_object, project
from tater_host import state as guide_state
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, out, seed=None):
    out.mkdir(parents=True)
    flash = out / "flash.bin"
    if not seed:
        seed = seeded(emulator, firmware, pack, out / "seed")
    scratch_flash(seed, pack, 30, flash)
    source, = (FIT / "lessons").glob("30-*.md")
    phrases, steps = lesson_source(source)
    intro = plan(30, phrases, steps, True, {}, overrides={(30, 3): "right"})
    free = next(t for t, n, kind, _ in intro.checks if n == 9 and kind == "gesture")
    panel = Panel(free + 350)
    panel.edges.extend((t, edge) for t, edge in intro.edges if t < free)
    checks, requests = [], []

    def check(label, step, playing=False):
        t = panel.time
        requests.extend(((t, guide(1)), (t + 80, sysex(77, (0,)))))
        checks.append((t, label, step, playing))
        panel.time += 240

    check("free on TRACKS", 9)
    panel.play("press SEQ, tap A3, press HOME, hold SAVE, tap box 6 6", phrases)
    check("saved B during free composition", 9)
    panel.tap("OCTUP")
    check("octave up on TRACKS", 9)
    panel.play("press SEQ, tap A3, press HOME", phrases)
    panel.tap("OCTDN")
    check("octave down on TRACKS", 9)
    panel.play("press SEQ, tap A3, press HOME", phrases)
    panel.play("press SAVE, press PLAY", phrases)
    check("playing on SONG", 9, True)
    panel.edge("OCTUP", 350)
    check("held finish while playing", 9, True)
    panel.tap("PLAY")
    check("stopped with previous press still held", 9)
    panel.edge("OCTUP^", 360)
    check("released previous playing press", 9)
    panel.tap("OCTUP")
    check("fresh stopped SONG finish", 10)
    panel.play("press HOME, hold SAVE, tap box 7 7", phrases)
    check("saved C after finish", 11)
    shot = run_shot(emulator, firmware, out / "panel", flash=flash, duration=panel.time + 13000,
                    keys=",".join(f"{t}:{key}" for t, key in panel.edges), usb=requests)
    results = {}
    for t, label, expected_step, playing in checks:
        msg, = shot.replies(78, t, t + 72)
        mode, number, step, view, *_ = guide_state(msg)
        assert (mode, number, step, view) == (LOCAL, 30, expected_step, STEP), (label, step, shot.log)
        live, = shot.replies(77, t + 80, t + 200)
        assert bool(live[1] & 1) == playing, (label, live, shot.log)
        results[label] = {"step": step, "playing": playing}

    # Storage's newest committed B and C each have an intact header and CRC.
    # B contains the first A3; C preserves it alongside the same white key
    # entered after octave up and again after returning to the starting octave.
    image = flash.read_bytes()
    for label, obj in (("B", 3), ("C", 4)):
        tracks = project(current_object(image, OBJECTS[obj]))["tracks"]
        results[label] = [n for i, notes in sorted(tracks[0]["events"].items()) for n in notes]
    first, = results["B"]
    assert results["C"] == [first, first + 12, first], results
    (out / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print(f"Lesson 30: both octave directions reached the stock notes {results['C']}, "
          f"the gate required a fresh stopped SONG press, and B/C persisted separately.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("emulator", "firmware", "pack", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--seed", type=Path, help="disposable flash with this exact course already installed")
    arg = parser.parse_args()
    verify(arg.emulator.resolve(), arg.firmware.resolve(), arg.pack.resolve(), arg.output.resolve(), arg.seed)

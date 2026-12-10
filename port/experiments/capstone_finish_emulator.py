#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the capstone's octave controls, guarded finish and optional section save."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from course_walk import FIT, Panel, lesson_source, plan, scratch_flash, verify_seed_firmware
from five_step_emulator import DONE, LOCAL, STEP, guide
from hello_emulator import seeded
from hello_song_emulator import OBJECTS, SETTINGS, current_object, project
from tater_host import state as guide_state
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, out, seed=None):
    out.mkdir(parents=True)
    if not seed:
        seed = seeded(emulator, firmware, pack, out / "seed")
    verify_seed_firmware(firmware, seed)
    source, = (FIT / "lessons").glob("30-*.md")
    phrases, steps = lesson_source(source)
    fresh, = (side for key, side in (("OCT-", "left"), ("OCT+", "right"))
              if steps[0][key].startswith("Start empty"))
    intro = plan(30, phrases, steps, True, {}, overrides={(30, 1): fresh, (30, 3): "right"})
    free = next(t for t, n, kind, _ in intro.checks if n == 9 and kind == "gesture")
    panel = Panel(free + 350)
    panel.edges.extend((t, edge) for t, edge in intro.edges if t < free)
    opening = deepcopy(panel)
    checks = []

    def check(label, step, playing=False):
        checks.append((panel.time, label, step, playing))
        panel.time += 300

    check("free on TRACKS", 9)
    panel.play("press SEQ, tap A3, press HOME, hold SAVE, tap box 5 6 7", phrases)
    check("saved one note in A, B and C during composition", 9)
    panel.tap("OCTUP")
    check("octave up on TRACKS", 9)
    panel.play("press SEQ, tap A3, press HOME", phrases)
    panel.tap("OCTDN")
    check("octave down on TRACKS", 9)
    panel.play("press SEQ, tap A3, press HOME, hold SAVE, tap box 8", phrases)
    check("saved all three notes in D during composition", 9)
    panel.play("press PLAY, hold SAVE, tap box 16, let go", phrases)
    check("playing on SONG", 9, True)
    panel.edge("OCTUP", 350)
    check("held finish while playing", 9, True)
    panel.tap("PLAY")
    check("stopped with previous press still held", 9)
    panel.edge("OCTUP^", 360)
    check("released previous playing press", 9)
    panel.tap("OCTUP")
    check("fresh stopped SONG finish", 10)
    prefix, prefix_checks = panel, checks

    # Reuse identical panel inputs up to the save strip. Compare both copies
    # of every native section object, including commit headers and generations.
    images, results = {}, {}
    for route in ("before-next", "already-saved", "optional-save", "working-loop", "partial-before", "partial-order"):
        panel, checks = deepcopy(prefix), list(prefix_checks)
        if route == "working-loop":
            panel, checks = deepcopy(opening), []
            panel.play("press SEQ, tap A3, hold SAVE, tap box 16, let go, press OCT+", phrases)
            check("no saved sections", 10)
        if route.startswith("partial-"):
            panel, checks = deepcopy(opening), []
            panel.play("press SEQ, tap A3, press HOME, hold SAVE, tap box 6, let go, "
                       "press SEQ, tap C4, press HOME, press SAVE, turn KNOB 4 right 1, "
                       "press SAVE, press OCT+", phrases)
            check("B saved, A empty, order A then B", 10)
        if route == "optional-save":
            panel.play("press HOME, hold SAVE, tap box 1", phrases)
            check("wrong key for A leaves three-note working loop intact", 10)
            panel.play("hold SAVE, tap box 7 7", phrases)
            check("confirmed occupied C and still on save strip", 10)
        if route != "before-next":
            panel.tap("OCTUP")
            check("Next reached the self-assessment", 11)
        if route in ("working-loop", "partial-order"):
            panel.tap("OCTUP")
            panel.time += 1100
            check("working preview plays", 13, True)
            panel.tap("OCTUP")
            panel.time += 700
            check("stopped after the working preview", 15)
            panel.tap("OCTUP")
            panel.time += 600
            check("last card", 16)
            panel.tap("OCTUP")
            panel.time += 650
            check("course complete", 0)
        flash = out / f"{route}.bin"
        scratch_flash(seed, pack, 30, flash)
        requests = [(t + delay, msg) for t, *_ in checks
                    for delay, msg in ((0, guide(1)), (80, sysex(77, (0,))), (170, sysex(30, (0, 2))))]
        shot = run_shot(emulator, firmware, out / route, flash=flash, duration=panel.time + 13000,
                        keys=",".join(f"{t}:{key}" for t, key in panel.edges), usb=requests)
        state = {}
        for t, label, step, playing in checks:
            msg, = shot.replies(78, t, t + 80)
            assert guide_state(msg)[:4] == (LOCAL, 30, step, STEP if step else DONE), (label, msg, shot.log)
            live, = shot.replies(77, t + 80, t + 170)
            assert bool(live[1] & 1) == playing, (label, live, shot.log)
            note, = shot.replies(30, t + 170, t + 300)
            assert note[:2] == bytes((0, 2)), (label, note)
            state[label] = {"step": step, "playing": playing, "slot_mask": live[19],
                            "song_mode": bool(live[1] & 4), "third_note": list(note[3:3+note[2]])}
        image = flash.read_bytes()
        if route.startswith("partial-"):
            snapshots = {i: current_object(image, obj) for i, obj in OBJECTS.items()}
            order = current_object(image, SETTINGS)[48:84]
            assert order[0]==2 and order[4]==0 and order[6]==1
            assert [len(snapshots[i]) for i in range(2,6)] == [0,3816,0,0]
            saved = project(snapshots[3])["tracks"][0]["events"]
            working = project(snapshots[0])["tracks"][0]["events"]
            assert len(working)==2 and len(saved)==1 and saved[0]==working[0]
            assert all(s["slot_mask"]==2 for s in state.values())
            if route=="partial-order":
                assert not state["working preview plays"]["song_mode"]
            images[route]=(snapshots,order)
            results[route]={"checks":state,"order":list(order),"working_notes":working,"saved_B_notes":saved}
            continue
        if route == "working-loop":
            assert not state["working preview plays"]["song_mode"]
            assert all(s["slot_mask"] == 0 for s in state.values()), state
            assert all(not current_object(image, OBJECTS[i]) for i in range(2, 6))
            melody = project(current_object(image, OBJECTS[0]))["tracks"][0]["events"]
            assert len(melody) == 1 and len(melody[0]) == 1, melody
            results[route] = {"checks": state, "working_notes": list(melody[0])}
            continue
        images[route] = {s: b"".join(image[a:a+4096] for a in OBJECTS[i][1:])
                         for i, s in enumerate("ABCD", 2)}
        notes = {}
        for i, key in enumerate("ABCD", 2):
            events = project(current_object(image, OBJECTS[i]))["tracks"][0]["events"]
            notes[key] = [n for _, values in sorted(events.items()) for n in values]
        first, = notes["B"]
        assert notes["A"] == [first] and notes["D"] == [first, first+12, first], notes
        assert notes["C"] == (notes["D"] if route == "optional-save" else notes["B"]), notes
        if route == "optional-save":
            assert state["fresh stopped SONG finish"]["third_note"] == [first]
            assert state["wrong key for A leaves three-note working loop intact"]["third_note"] == [first]
        results[route] = {"checks": state, "notes": notes, "order": list(current_object(image, SETTINGS)[48:84])}
    assert images["partial-before"] == images["partial-order"], "Preview changed an incomplete song"
    assert images["already-saved"] == images["before-next"], "Next wrote to a saved section"
    assert {k for k in "ABCD" if images["optional-save"][k] != images["before-next"][k]} == {"C"}
    assert all(results[r]["order"] == results["before-next"]["order"] for r in ("already-saved", "optional-save"))
    assert results["working-loop"]["working_notes"] == results["before-next"]["notes"]["A"]
    (out / "checks.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Lesson 30: Next preserved every saved section and the song order. A mistaken load left the "
          "working melody intact. Confirming C changed only C. Both an empty and a partially saved song "
          "reached course completion while preserving the unsaved working loop.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("emulator", "firmware", "pack", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--seed", type=Path, help="disposable flash with this exact course already installed")
    arg = parser.parse_args()
    verify(arg.emulator.resolve(), arg.firmware.resolve(), arg.pack.resolve(), arg.output.resolve(), arg.seed)

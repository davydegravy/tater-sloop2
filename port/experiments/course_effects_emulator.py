#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Hold a different native punch effect before each of lesson 18's six requested effects."""
import argparse
from pathlib import Path

from course_walk import DONE, FIT, LOCAL, STEP, Panel, lesson_source, plan, run_pass
from hello_emulator import seeded


def verify(args):
    args.output.mkdir(parents=True)
    if not args.seed:
        args.seed = seeded(args.emulator, args.firmware, args.pack, args.output / "seed")
    source, = (FIT / "lessons").glob("18-*.md")
    phrases, steps = lesson_source(source)
    # Each incorrect effect is the *next* named effect, or STOP at the last task.
    # After its fresh native activation and release, read the actual guide step
    # while there is time to tell a wrong effect from the next correct one.
    wrong = {4: 3, 6: 9, 7: 15, 8: 6, 9: 12, 10: 7}
    offsets = {}
    for number, key in wrong.items():
        step = steps[number - 1]
        actual = step.get("Robot") or step["Do"]
        wrong_gesture = f"hold FX, long box {key}, let go"
        probe = Panel(0)
        probe.play(wrong_gesture, phrases)
        offsets[number] = probe.time
        step["Robot"] = f"{wrong_gesture}, wait 0.5, {actual}"
    schedule = plan(18, phrases, steps, True, {})
    probes = {}
    for t, number, kind, _ in list(schedule.checks):
        if kind == "gesture" and number in wrong:
            when = t + 70 + offsets[number] + 180
            probes[when] = number
            schedule.checks.append((when, number, "after wrong effect", str(wrong[number])))
            schedule.revisions[when] = schedule.revisions[t]
    samples, _ = run_pass(args, 18, args.output / "negative-actions", schedule)
    for when, number, kind, gesture in schedule.checks:
        assert samples[when][:4] == (LOCAL, 18, number, STEP), (number, kind, gesture, samples[when])
    assert list(samples.values())[-1][:4] == (LOCAL, 18, 0, DONE)
    print(f"All {len(probes)} wrong effects remained on their prompt. "
          "The six named effects, native lock/unlock, and normal PLAY stop reached DONE.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for item in ("emulator", "firmware", "pack", "output"):
        parser.add_argument(item, type=Path)
    parser.add_argument("--seed", type=Path, help="disposable flash with this course already installed")
    verify(parser.parse_args())

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Reproduce the title and completion screens with a real course on disposable emulator flash."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil

from PIL import Image, ImageChops

from five_step_emulator import CLOSED, DONE, LOCAL, PLAIN, STEP, WELCOME, guide, save_screen, state_at
from hello_emulator import ACTIONS, END, play, seeded
from note_dial_emulator import local_plan, panel_run, prefs
from usb_emulator import run_shot


REFERENCE = Path(__file__).resolve().parents[1] / 'evidence/title-screen'


def compare_frame(shot, name, output):
    actual = output / name
    save_screen(shot, actual)
    with Image.open(actual) as screen, Image.open(REFERENCE / name) as expected:
        assert screen.size == expected.size == (240, 240), name
        difference = ImageChops.difference(screen.convert('RGB'), expected.convert('RGB')).getbbox()
        assert difference is None, (name, difference)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('emulator', 'firmware', 'course', 'output'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    emulator, firmware, course, output = (path.resolve() for path in
                                         (args.emulator, args.firmware, args.course, args.output))
    output.mkdir(parents=True)
    # seeded() also checks that the OCT− shortcut leaves the previous song intact.
    seed = seeded(emulator, firmware, course, output / 'seed')
    title = run_shot(emulator, firmware, output / 'title', duration=2250, flash=seed,
                     cable=False, timed_lcd=True)
    compare_frame(title, 'title-screen.png', output)

    def hello_end(label, key, expected):
        duration = 42600 if key else END
        actions = (*ACTIONS, (40200, key)) if key else ACTIONS
        sample = duration - 100
        shot = play(emulator, firmware, seed, output, label, duration, actions=actions,
                    usb=[(3800, guide(1)), (sample, guide(1))], timed=True)
        first = state_at(shot, 3800)
        assert (first.mode, first.lesson, first.step, first.view) == (LOCAL, 1, 2, STEP)
        last = state_at(shot, sample)
        assert (last.mode, last.lesson, last.step, last.view) == expected, (label, last)
        if key is None:
            compare_frame(shot, 'lesson-complete.png', output)

    with ThreadPoolExecutor(max_workers=3) as pool:
        cases = [('complete', None, (LOCAL, 1, 0, DONE)),
                 ('next', 'OCTUP', (LOCAL, 2, 2, STEP)),
                 ('just-play', 'OCTDN', (PLAIN, 0, 0, CLOSED))]
        jobs = [pool.submit(hello_end, *case) for case in cases]
        for job in jobs:
            job.result()

    # Use flash from this same firmware: emulator saves also contain executable code.
    second = output / 'second-lesson.bin'
    shutil.copyfile(output / 'next/flash.bin', second)
    prefs(emulator, firmware, second, output / 'advance-off', False)
    actions = local_plan(False, False)
    done = panel_run(emulator, firmware, second, output / 'last-lesson', 13800, actions,
                     [(13600, guide(1))])
    assert state_at(done, 13600).view == DONE
    save_screen(done, output / 'continue.png')
    with Image.open(output / 'continue.png') as last, Image.open(REFERENCE / 'lesson-complete.png') as first:
        # Only the right caption changes from "Next lesson" to "Continue".
        assert last.crop((0, 0, 240, 214)).tobytes() == first.crop((0, 0, 240, 214)).tobytes()
        assert last.crop((0, 214, 120, 240)).tobytes() == first.crop((0, 214, 120, 240)).tobytes()
        assert last.crop((120, 214, 240, 240)).tobytes() != first.crop((120, 214, 240, 240)).tobytes()

    back = panel_run(emulator, firmware, second, output / 'back-to-title', 14000,
                     [*actions, (13200, 'OCTUP')], [(13800, guide(1))])
    assert state_at(back, 13800).view == WELCOME
    compare_frame(back, 'title-screen.png', output)
    print('Title and completion matched all 240 × 240 pixels. Start lesson, Just play, Next lesson and Continue passed.')


if __name__ == '__main__':
    main()

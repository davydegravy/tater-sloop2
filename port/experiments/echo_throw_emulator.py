#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Play lesson 19 and compare its throw step with the stock SLOOP live effect."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from course_walk import FIT, guide, lesson_source, plan, scratch_flash, verify_seed_firmware
from five_step_emulator import DONE, LOCAL, STEP, state_at
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, seed, output):
    verify_seed_firmware(firmware, seed)
    phrases, steps = lesson_source(FIT / 'lessons/19-echo-and-space.md')
    schedule = plan(19, phrases, steps, True, {})
    throw = next(n for n, step in enumerate(steps, 1) if step.get('Do') == 'hold FX, press OCT+')
    card_at, = (t+55 for t, n, kind, _ in schedule.checks if n == throw-1 and kind == 'answer')
    start, = (t+70 for t, n, kind, _ in schedule.checks if n == throw and kind == 'gesture')
    assert steps[throw]['Do'] == 'press HOME' and steps[throw+1]['Until'] == 'stopped'
    assert 'Cheat sheet' in steps[throw+2]['Card'] and steps[throw+2]['OCT+'] == 'Done'
    output.mkdir(parents=True)

    # Stock SLOOP turns on an echo whenever the two buttons overlap, regardless
    # of which finger landed first. Exercise both release orders as well.
    def run(case):
        name, first, second, lead, overlap, release, card_chord = case
        folder = output / name
        folder.mkdir()
        flash = folder / 'flash.bin'
        scratch_flash(seed, pack, 19, flash)
        edges = [(t, key) for t, key in schedule.edges if t < (card_at if card_chord else start)]
        observations = []  # time, lesson step (None for a held throw), native effect bits

        def observe(t, step, bits=0):
            observations.append((t, step, bits))

        observe(card_at-120, throw-1)
        if card_chord:
            # A learner trying the gesture on the explanation card still has
            # to make a fresh throw after Next. Held inputs must not leak through.
            edges += [(card_at, 'FX'), (card_at+60, 'OCTUP'),
                      (card_at+210, 'OCTUP^'), (card_at+350, 'FX^')]
            observe(card_at+120, throw-1)

        observe(start-80, throw)
        if name == 'oct-first':
            # No overlap, a long hold of FX by itself, and a real *reverb* throw.
            edges += [(start, 'OCTUP'), (start+100, 'OCTUP^'),
                      (start+260, 'FX'), (start+660, 'FX^'),
                      (start+900, 'FX'), (start+970, 'OCTDN'),
                      (start+1160, 'OCTDN^'), (start+1230, 'FX^')]
            for at in (50, 185, 520, 730):
                observe(start+at, throw)
            observe(start+1060, throw, 1)
            observe(start+1350, throw)

        at = start+1560
        end = at+lead+overlap
        other = second if release == first else first
        edges += [(at, first), (at+lead, second), (end, release+'^'), (end+85, other+'^')]
        observe(at+lead+10, None, 2)  # native echo engaged
        if overlap > 55:
            observe(end-18, None, 2)  # the guide leaves the echo on while held
        observe(end+125, throw+1)     # the effect is off and HOME is expected
        edges += [(end+400, 'HOME'), (end+500, 'HOME^'),
                  (end+980, 'PLAY'), (end+1080, 'PLAY^'),
                  (end+1570, 'OCTUP'), (end+1670, 'OCTUP^')]
        observe(end+740, throw+2)
        observe(end+1320, throw+3)
        observe(end+1900, 0)
        usb = [(t, guide(1)) for t, _, _ in observations]
        usb += [(t+8, sysex(77, (0,))) for t, _, _ in observations]
        shot = run_shot(emulator, firmware, folder/'machine', duration=end+2020, usb=usb, flash=flash,
                        keys=','.join(f'{t}:{k}' for t, k in edges))
        for t, step, bits in observations:
            state = state_at(shot, t)
            live, = shot.replies(77, t+8, t+40)
            # Stock LIVE command reply byte 33 reports reverb (1), echo (2), or both.
            assert live[33] == bits, (name, t, 'native throw', live[33], bits, shot.log)
            assert (state.mode, state.lesson, state.view) == (LOCAL, 19, DONE if step == 0 else STEP)
            assert state.step in ((throw, throw+1) if step is None else (step,)), (name, t, state, step, shot.log)
            assert bool(live[1] & 1) == (t < end+1080), (name, t, 'transport', live, shot.log)
        return name

    with ThreadPoolExecutor(max_workers=3) as pool:
        cases = [('oct-first', 'OCTUP', 'FX', 90, 115, 'OCTUP', False),
                 ('fx-first', 'FX', 'OCTUP', 15, 60, 'FX', True),
                 ('together', 'FX', 'OCTUP', 0, 95, 'OCTUP', False),
                 ('quick-tap', 'OCTUP', 'FX', 30, 28, 'FX', False)]
        for name in pool.map(run, cases):
            print(f'{name}: native echo throw recognized, HOME reached, transport stopped, cheat sheet completed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator', 'firmware', 'pack', 'seed', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify(args.emulator, args.firmware, args.pack, args.seed, args.output)

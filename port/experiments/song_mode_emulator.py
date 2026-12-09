#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check lesson 25's song-mode and playback prompts against SLOOP's live arranger."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from course_late_probe import completed, entries
from course_walk import FIT, Panel, guide, lesson_source, scratch_flash, verify_seed_firmware
from five_step_emulator import LOCAL, STEP, state_at
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, seed, walk, output):
    verify_seed_firmware(firmware, seed)
    output.mkdir(parents=True)
    phrases, steps = lesson_source(next((FIT / 'lessons').glob('25-*.md')))
    mode, = (i for i, step in enumerate(steps, 1)
             if 'song mode is on' in step.get('Until', ''))
    listen, = (i for i, step in enumerate(steps, 1)
               if step.get('Until') == 'song playing')
    assert mode < listen and steps[listen-1]['Do'] == 'press PLAY'
    run, _ = completed(walk, 25)
    with (run/'phases.tsv').open() as f:
        ready = next(int(row['ms']) for row in csv.DictReader(f, delimiter='\t') if int(row['step']) == mode)
    with (run/'panel.tsv').open() as f:
        prefix = [(int(row['ms']), row['panel']) for row in csv.DictReader(f, delimiter='\t')
                  if int(row['ms']) < ready]
    stop = max(t for t, key in prefix if key == 'PLAY')

    def take(case):
        flash = output/(case+'.bin')
        scratch_flash(seed, pack, 25, flash)
        p = Panel(ready+200)
        if case == 'already-on':
            # Turn on song mode while finishing the recording, then stop as the
            # original panel replay did. All edges here reach the instrument.
            early = Panel(stop)
            early.play('hold SAVE, tap box 13', phrases)
            delta = early.time-stop
            p.edges = [(t,k) for t,k in prefix if t<stop] + early.edges
            p.edges += [(t+delta,k) for t,k in prefix if t>=stop]
            p.time += delta
        else:
            p.edges = prefix.copy()
        observations = []

        def check(label, step, native):
            observations.append((p.time, label, step, native))
            p.time += 100

        # LIVE status bits: 1=transport, 4=song mode selected, 8=song
        # arrangement running. TATER's visible prompt is read independently.
        if case == 'already-on':
            check('already in song mode, no second toggle', listen, 4)
        else:
            check('loop mode and stopped', mode, 0)
            if case == 'loop-first':
                p.tap('PLAY')
                check('loop playback alone leaves the mode prompt active', mode, 1)
            p.play('hold SAVE, tap box 13', phrases)
            if case == 'loop-first':
                check('song selected during a loop', listen, 5)
                p.tap('PLAY')
            check('song selected and stopped', listen, 4)
            if case == 'toggled-back':
                p.play('hold SAVE, tap box 13', phrases)
                p.tap('PLAY')
                check('an audible ordinary loop cannot satisfy song playback', listen, 1)
                p.tap('PLAY')
                p.play('hold SAVE, tap box 13', phrases)
                check('song mode restored before restarting', listen, 4)
        p.tap('PLAY')
        check('genuine arrangement playback', listen+1, 13)
        # Let the recorded phrase play out and give the stock settings writer
        # a stopped, quiet transport so the saved order can be checked in flash.
        p.time += 24000
        check('recorded song ended naturally', listen+1, 4)
        p.time += 100
        reads = [(t, guide(1)) for t, *_ in observations]
        reads += [(t+14, sysex(77, (0,))) for t, *_ in observations]
        shot = run_shot(emulator, firmware, output/case, duration=p.time, flash=flash,
                        keys=','.join(f'{t}:{k}' for t,k in p.edges), usb=reads)
        for t, label, step, native in observations:
            state = state_at(shot,t)
            live, = shot.replies(77,t+14,t+80)
            assert (state.mode,state.lesson,state.view,state.step) == (LOCAL,25,STEP,step), (case,label,state,step)
            assert live[1] & 13 == native and live[16] == 3, (case,label,live,native)
        order = entries(flash)
        assert [name for name, bars in order if bars > 0] == list('ABC'), (case,order)
        return case

    with ThreadPoolExecutor(max_workers=3) as pool:
        for case in pool.map(take, ('normal', 'loop-first', 'already-on', 'toggled-back')):
            print(f'{case}: native mode, playback, TATER prompts and recorded A/B/C order verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','walk','output'):
        parser.add_argument(name,type=Path)
    verify(**vars(parser.parse_args()))

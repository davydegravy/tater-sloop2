#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Play lesson 26 through early starts, a declined save and a return to loop mode."""
import argparse
import csv
from pathlib import Path

from course_late_probe import completed, entries
from course_walk import FIT, Panel, guide, lesson_source, scratch_flash, verify_seed_firmware
from five_step_emulator import DONE, LOCAL, STEP, state_at
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, seed, walk, output):
    verify_seed_firmware(firmware, seed)
    _, steps = lesson_source(next((FIT/'lessons').glob('26-*.md')))
    save, = (i for i, step in enumerate(steps, 1) if step.get('Until') == 'says only SONG SAVED')
    mode, listen = save + 1, save + 2
    assert steps[mode-1]['Until'] == 'song mode is on' and steps[listen-1]['Until'] == 'song playing'
    run, _ = completed(walk, 26)
    with (run/'phases.tsv').open() as f:
        ready = next(int(r['ms']) for r in csv.DictReader(f, delimiter='\t') if int(r['step']) == save)
    p = Panel(ready+250)
    with (run/'panel.tsv').open() as f:
        p.edges = [(int(r['ms']), r['panel']) for r in csv.DictReader(f, delimiter='\t') if int(r['ms']) < ready]
    checks = []

    def check(label, step, flags):
        checks.append((p.time, label, step, flags))
        p.time += 150

    # SLOOP LIVE bit 0 = transport, bit 2 = song mode and bit 3 = song running.
    check('ready to save the four entries', save, 0)
    p.tap('PLAY')
    p.tap('SAVE')
    check('save declined while the loop plays', save, 1)
    p.tap('PLAY')
    check('stopping alone did not confirm the save', save, 0)
    p.tap('SAVE')
    check('fresh SONG SAVED confirmation accepted', mode, 0)
    p.tap('PLAY')
    p.tap('OCTDN')
    check('mode selection declined while loop plays', mode, 1)
    p.tap('PLAY')
    check('stopped, still in loop mode', mode, 0)
    p.tap('OCTDN')
    check('song mode on, waiting for playback', listen, 4)
    p.tap('OCTDN')
    p.tap('PLAY')
    check('ordinary loop does not satisfy song playing', listen, 1)
    p.tap('PLAY')
    p.tap('OCTDN')
    check('song selected again while stopped', listen, 4)
    p.tap('PLAY')
    check('arranger actually playing', listen+1, 13)
    p.tap('OCTUP')
    p.time += 750
    check('cheat sheet after the transport stopped', len(steps), 0)
    p.tap('OCTUP')
    check('lesson complete', 0, 0)

    output.mkdir(parents=True)
    flash = output/'flash.bin'
    scratch_flash(seed, pack, 26, flash)
    reads = [(t, guide(1)) for t, *_ in checks]
    reads += [(t+14, sysex(77, (0,))) for t, *_ in checks]
    shot = run_shot(emulator, firmware, output/'machine', duration=p.time+180, flash=flash,
                    usb=reads, keys=','.join(f'{t}:{k}' for t,k in p.edges))
    for t, label, step, flags in checks:
        state = state_at(shot, t)
        live, = shot.replies(77,t+14,t+100)
        assert (state.mode,state.lesson,state.step,state.view) == (LOCAL,26,step,STEP if step else DONE), (label,state)
        assert live[1] & 13 == flags and live[16] == 4, (label,live,flags)
    order = entries(flash)
    assert order == [('A',4), ('B',4), ('C',8), ('D',4)], order
    print(f'Lesson 26 passed {len(checks)} guide + native transport checks. Saved A4 B4 C8 D4 and reached Done.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','walk','output'):
        parser.add_argument(name, type=Path)
    verify(**vars(parser.parse_args()))

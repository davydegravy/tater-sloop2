#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Play lesson 6 on the emulated panel and check the three extra kicks, undo/redo, and the saved beat."""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import re
import sys

from course_walk import FIT, guide, lesson_source, plan, scratch_flash, verify_seed_firmware
from hello_song_emulator import disk_song, project
from house_one import SCORE, STEP_SIZE, STEPS_OFFSET, TRACK_OFFSET, TRACK_SIZE, make_sections
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, seed, output):
    output.mkdir(parents=True)
    verify_seed_firmware(firmware, seed)
    phrases, steps = lesson_source(FIT / 'lessons/06-faster-slower-oops.md')
    # Each snapshot is taken before the next panel gesture while the beat keeps playing.
    # The last undo only affects box 10. Boxes 2 and 6 must be tapped off manually.
    expected_inputs = ['tap box 2 6', 'tap box 10', 'hold EDIT, press OCT-',
                       'hold EDIT, press OCT+', 'hold EDIT, press OCT-', 'tap box 2 6']
    edits = [n for n, step in enumerate(steps, 1) if step.get('Do') in expected_inputs]
    stop = next(n for n, step in enumerate(steps, 1) if step.get('Until') == 'stopped')
    schedule = plan(6, phrases, steps, True, {n: 2400 for n in [*edits, stop]})
    checks = [(t + 70, action) for t, n, kind, action in schedule.checks
              if kind == 'gesture' and n in [*edits, stop]]
    assert [action for _, action in checks] == expected_inputs + ['press PLAY']
    times = [t for t, _ in checks]
    states = [(), (2, 6), (2, 6, 10), (2, 6), (2, 6, 10), (2, 6), ()]
    snapshots = [(t - 1900, boxes) for t, boxes in zip(times, states)]
    usb = []
    for t, _ in snapshots:
        # TRACK_STEP is useful for synth notes; DRUM_STEP includes all sixteen lanes' velocities and ratchets.
        usb += [(t + 20*(track*16+step), sysex(30, (track, step))) for track in range(3) for step in range(16)]
        usb += [(t + 20*(48+step), sysex(33, (step,))) for step in range(16)]
        usb.append((t + 1300, sysex(77, (0,))))
    usb.append((schedule.duration - 120, guide(1)))

    def take(name, reference):
        flash = output / (name + '.bin')
        scratch_flash(seed, pack, 6, flash)
        # Freeze the control immediately before the edit. It keeps playing the same loop.
        keys = ','.join(f'{t}:{key}' for t, key in schedule.edges if not reference or t < times[0])
        duration = times[2] - 300 if reference else schedule.duration
        return run_shot(emulator, firmware, output / name, duration=duration, flash=flash,
                        keys=keys, usb=[(t, req) for t, req in usb if t < duration],
                        record_usb_audio=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(take, 'learner', False)
        b = pool.submit(take, 'control', True)
        learner, control = a.result(), b.result()

    baseline = None
    for t, boxes in snapshots:
        synth = learner.replies(30, t, t+960)
        drums = learner.replies(33, t+960, t+1300)
        live, = learner.replies(77, t+1300, t+1400)
        assert live[1] & 1 and live[9] == 0 and live[12] == 3, (boxes, live)
        assert len(synth) == 48 and all(row[:2] == bytes(divmod(i, 16)) for i, row in enumerate(synth))
        assert len(drums) == 16 and all(len(row) == 14 and row[0] == i for i, row in enumerate(drums))
        if baseline is None:
            baseline = synth, drums
            assert [i+1 for i, row in enumerate(drums) if row[1] & 1] == [1, 5, 9, 13]
        clean_synth, clean_drums = baseline
        expected = [row[:1] + bytes([row[1] | 1]) + row[2:] if i+1 in boxes else row
                    for i, row in enumerate(clean_drums)]
        assert synth == clean_synth and drums == expected, (t, boxes, drums, expected)
    final, = learner.replies(78, schedule.duration - 120)
    assert final[:6] == bytes((1, 0, 1, 6, 0, 4)), final

    # Verify the section that survives power-off, independently of the last in-memory snapshot.
    order, sections = make_sections(json.loads(SCORE.read_text()))
    saved, saved_order = disk_song(output/'learner.bin')
    assert saved_order == order and [saved[n] for n in (3, 4, 5)] == sections[1:]
    assert [r['length'] for r in project(saved[2])['tracks']] == [16]*4
    for track in range(4):
        at = TRACK_OFFSET + track*TRACK_SIZE + STEPS_OFFSET
        bar = slice(at, at + 16*STEP_SIZE)
        assert saved[2][bar] == sections[2][bar], ('section A', track)

    def audio(shot):
        log = shot.log.read_text()
        start = int(re.search(r'usb\s+(\d+): audio: streaming at 44100 Hz', log)[1])
        assert '0 of them underruns' in log, shot.log
        data = array('h')
        data.frombytes((shot.log.parent / 'usb-audio.s16le').read_bytes())
        if sys.byteorder != 'little':
            data.byteswap()
        return start, data

    start, edited = audio(learner)
    start2, original = audio(control)
    assert start == start2
    # Compare the very same bar in a second take that never added the three hits.
    def window(data, begin, end):
        return data[2*round((begin-start)*44.1):2*round((end-start)*44.1)]
    def rms(values):
        return math.sqrt(sum(v*v for v in values) / len(values))
    before = window(original, times[0]-1600, times[0]-400)
    assert rms(before) > 10 and before == window(edited, times[0]-1600, times[0]-400)
    begin, end = times[1]+600, times[2]-400
    assert end-begin >= 2 * 240000 / 122
    a, b = window(edited, begin, end), window(original, begin, end)
    assert len(a) == len(b) and len(a) > 2*44100*3
    delta = rms([x-y for x, y in zip(a,b)])
    assert delta > 10, f'No audible difference from the original beat (RMS {delta:.1f}).'
    print('Lesson 6 completed. Extra kicks on 2, 6 and 10, undo/redo of 10, original bar saved in A.')
    print(f'All other voices and drum settings matched. Clean/changed stereo difference (RMS): {delta:.1f}.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator', 'firmware', 'pack', 'seed', 'output'):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    verify(a.emulator, a.firmware, a.pack, a.seed, a.output)

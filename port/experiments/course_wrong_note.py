#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Play lesson 6 on the emulated panel and compare the actual edits and stereo audio."""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import math
from pathlib import Path
import re
import sys

from course_walk import FIT, guide, lesson_source, plan, scratch_flash, verify_seed_firmware
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, seed, output):
    output.mkdir(parents=True)
    verify_seed_firmware(firmware, seed)
    phrases, steps = lesson_source(FIT / 'lessons/06-faster-slower-oops.md')
    edits = [n for n, s in enumerate(steps, 1) if s.get('Do') in
             ('turn KNOB 2 left 1', 'hold EDIT, press OCT-', 'hold EDIT, press OCT+')]
    assert len(edits) == 4, 'Expected a pitch change, undo, redo and undo.'
    # Leave time to read each track through the stock read-only editor requests.
    stop = next(n for n, s in enumerate(steps, 1) if s.get('Until') == 'stopped')
    schedule = plan(6, phrases, steps, True, {step: 2300 for step in [*edits, stop]})
    times = [t + 70 for t, n, kind, _ in schedule.checks if kind == 'gesture' and n in edits]
    pitch, undo, redo, undo_again = times
    states = [('clean', pitch - 1800), ('wrong', undo - 1800), ('undone', redo - 1800),
              ('redone', undo_again - 1800), ('restored', undo_again + 600)]
    usb = [(time + 20 * (16 * track + step), sysex(30, (track, step)))
           for _, time in states for track in range(4) for step in range(16)]
    usb += [(t + 1300, sysex(77, (0,))) for _, t in states]
    usb.append((schedule.duration - 120, guide(1)))

    def take(name, reference):
        flash = output / (name + '.bin')
        scratch_flash(seed, pack, 6, flash)
        # Freeze the control immediately before the edit. It keeps playing the same loop.
        keys = ','.join(f'{t}:{key}' for t, key in schedule.edges if not reference or t < pitch)
        duration = undo - 300 if reference else schedule.duration
        return run_shot(emulator, firmware, output / name, duration=duration, flash=flash,
                        keys=keys, usb=[(t, req) for t, req in usb if t < duration],
                        record_usb_audio=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(take, 'learner', False)
        b = pool.submit(take, 'control', True)
        learner, control = a.result(), b.result()

    pictures = []
    for name, t in states:
        raw = learner.replies(30, t, t + 1300)
        assert len(raw) == 64 and all(v[:2] == bytes(divmod(i, 16)) for i, v in enumerate(raw)), name
        live, = learner.replies(77, t + 1300, t + 1400)
        assert live[1] & 1 and not live[9] and live[12] == 1, (name, live)  # playing, all audible, lead selected
        pictures.append(raw)
    clean, wrong, undone, redone, restored = pictures
    assert clean[16][2:4] == bytes((1, 76)) and wrong[16][2:4] == bytes((1, 75))
    # The full native step includes velocity, note type, flags and ratchet settings. One pitch byte may change.
    expected = list(clean)
    expected[16] = clean[16][:3] + bytes([75]) + clean[16][4:]
    assert wrong == expected and redone == expected and undone == restored == clean
    melody = [(v[1] + 1, v[3]) for v in clean[16:32] if v[2] and v[7] == 0]
    assert melody == [(1, 76), (4, 74), (7, 72), (9, 69)], melody
    final, = learner.replies(78, schedule.duration - 120)
    assert final[:6] == bytes((1, 0, 1, 6, 0, 4)), final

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
    # Check the baseline and later full bars. At least two visits to the
    # downbeat after the key/knob interaction must audibly differ from the clean take.
    def window(data, begin, end):
        return data[2 * round((begin - start) * 44.1):2 * round((end - start) * 44.1)]
    def rms(values):
        return math.sqrt(sum(v*v for v in values) / len(values))
    before = window(original, pitch - 1900, pitch - 500)
    assert rms(before) > 10 and before == window(edited, pitch - 1900, pitch - 500)
    levels = []
    for begin in (pitch + 600, pitch + 2750):
        assert begin + 2000 < undo - 300
        a, b = window(edited, begin, begin + 2000), window(original, begin, begin + 2000)
        assert len(a) == len(b) and len(a) > 170000
        delta = rms([x - y for x, y in zip(a,b)])
        assert delta > 10, f'The wrong note made no audible difference. RMS {delta:.1f}'
        levels.append(round(delta, 1))
    print('Lesson 6 reached its completion card. Lead step 1 changed E5 → D#5 → E5 → D#5 → E5.')
    print('The remaining 63 steps matched at every edit. Clean/wrong stereo difference across two bars (RMS):', levels)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator', 'firmware', 'pack', 'seed', 'output'):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    verify(a.emulator, a.firmware, a.pack, a.seed, a.output)

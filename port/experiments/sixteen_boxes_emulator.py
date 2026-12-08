#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the native Sixteen boxes controls on stock and fitted SLOOP 2.8.5 in fm1-live."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from five_step_emulator import CLOCK_OUT, audio_peak, note_messages, save_screen
from note_dial_emulator import events, glyph
from usb_emulator import run_shot, sysex


# Each e1 pulse is a separate clockwise detent of the printed ALGORITHM knob.
# White keys 1, 5, 7, 9, 13 are F3, C4, E4, G4, D5. Black 2 = G#3, black 1 = F#3.
AUDITION = (4200, 'F3')
WRITE_ONE = (6600, 'F3')
PANEL = [(3100, 'e1:+1'), (3410, 'e1:+1'), (3720, 'e1:+1'), AUDITION, (5500, 'SEQ'),
         WRITE_ONE, (7500, 'PLAY'), (12000, 'G#3'), (12400, 'C4'), (12800, 'C4'),
         (13300, 'F#3'), (13700, 'C4'), (14100, 'G4'), (14500, 'D5'),
         (14900, 'G4'), (15300, 'G4'), (15700, 'E4'), (16100, 'E4'), (16900, 'PLAY')]
# Isolate the drums on a fresh stock 16-step loop. No grid or track selection
# is injected. MIDI clock output lets us count elapsed bars independently of the LCD.
SETUP = [CLOCK_OUT, (2110, sysex(3, (1, 0, 120, 64))),
         *((2230 + i*80, sysex(31, (i, 40, 1, 64))) for i in range(3))]
LIVE = sysex(77, (0,))


def shot(emulator, firmware, directory, fitted, end, *, reads=(), omit=()):
    actions = [(2700, 'OCTDN')] if fitted else []  # choose Just play at the fitted welcome screen
    actions.extend(a for a in PANEL if a[0] < end and a not in omit)
    # fm1-live creates disposable flash for each invocation. It never opens a MIDI device.
    return run_shot(emulator, firmware, directory, duration=end, keys=events(actions),
                    usb=[*SETUP, *reads], timed_lcd=True)


def word(image, x, y, length):
    return ''.join(glyph(image, x + i*8, y) or '?' for i in range(length))


def grid(image, selected_lane):
    assert word(image, 194, 41, 4) == 'GRID'
    active = image.getpixel((189, 49))  # orange stripe beside grid / kit / sound
    assert active[0] > active[1] > active[2]
    assert image.getpixel((4, 88 + 6*selected_lane)) == active
    return active


def check_firmware(emulator, firmware, output, fitted):
    output.mkdir(parents=True)
    track_reads = [(t, sysex(27)) for t in (2950, 3250, 3560, 3870)]
    # Check each edit where it happened, including the wrong lane during playback.
    edits = [(6800, 1, 1), (12600, 5, 4), (13020, 5, 0), (13900, 5, 1),
             (14300, 9, 1), (14700, 13, 1), (15100, 9, 0), (15500, 9, 1),
             (15900, 7, 1), (16300, 7, 0)]
    final = [(17500 + i*30, i+1, int(i in (0, 4, 8, 12))) for i in range(16)]
    drum_reads = [(t, sysex(33, (box-1,))) for t, box, _ in [*edits, *final]]
    # The LIVE response contains native transport, track number, mutes and all playheads.
    times = [2990, *range(7600, 11901, 100), 17100, 18000]
    reads = [*track_reads, *drum_reads, *((ms, LIVE) for ms in times)]
    run = shot(emulator, firmware, output/'walk', fitted, 18300, reads=reads)
    for index, (ms, _) in enumerate(track_reads):
        data, = run.replies(27, ms, ms+80)
        assert data[:2] == bytes((index, 4)), (ms, data)
    for ms, box, mask in [*edits, *final]:
        data, = run.replies(33, ms, ms+25)
        assert data[:4] == bytes((box-1, mask, 0, 0)), (ms, box, data)
    positions = []
    for ms in times:
        live, = run.replies(77, ms, ms+50)
        assert live[9] == 7 and live[30] == 16, (ms, 'mutes or drum length', live)
        assert bool(live[1] & 1) == (7500 < ms < 16900), (ms, 'transport', live)
        if 7500 < ms < 16900:
            positions.append(live[29])  # native drum sequencer position, zero based
    assert set(positions) == set(range(16))
    assert sum(b < a for a, b in zip(positions, positions[1:])) == 2, positions
    transport = [packet for _, packet in run.messages if packet in (b'\xfa', b'\xfc')]
    assert transport == [b'\xfa', b'\xfc'], transport
    clocks = sum(7800 <= t < 11800 and packet == b'\xf8' for t, packet in run.messages)
    assert clocks == 192, clocks  # two 4/4 bars at 24 MIDI clocks per quarter
    kick = note_messages(run, 4000, 5000)
    assert kick == [bytes((0x99, 36, 100)), bytes((0x89, 36, 0))], kick
    assert not note_messages(run, 5500, 7400), 'grid taps must not audition MIDI notes'

    # Reboot into each scene and read the LCD that a learner sees. Measure grid
    # silence from a boot without the earlier audition, excluding its reverb tail.
    scenes = [('tracks', 3050, ()), ('audition', 4560, ()), ('audition-control', 4560, (AUDITION,)),
              ('empty-grid', 6450, (AUDITION,)), ('one', 7020, (AUDITION,)),
              ('snare', 12550, ()), ('playing', 16650, ()), ('playing-next', 16800, ()),
              ('stopped', 19400, ())]
    def capture(scene):
        name, end, omit = scene
        result = shot(emulator, firmware, output/name, fitted, end, omit=omit)
        path = output/(name+'.png')
        save_screen(result, path)
        with Image.open(path) as image:
            if name in ('tracks', 'audition', 'audition-control'):
                assert word(image, 188, 5, 6) == 'TRACKS', (name, path)
            else:
                active = grid(image, 2 if name == 'snare' else 0)
                if name in ('empty-grid', 'one', 'stopped'):
                    assert word(image, 14, 224, 4) == 'KICK'
                    boxes = [i+1 for i in range(16) if image.getpixel((16+i*14, 88)) == active]
                    assert boxes == {'empty-grid': [], 'one': [1], 'stopped': [1, 5, 9, 13]}[name], boxes
        return name, audio_peak(result)
    with ThreadPoolExecutor(max_workers=3) as pool:
        peaks = dict(pool.map(capture, scenes))
    assert peaks['audition-control'] == peaks['empty-grid'] == peaks['one'] == 0, peaks
    assert peaks['audition'] > 1000 and peaks['playing'] > 1000, peaks
    assert peaks['stopped'] < peaks['playing']//100, peaks
    # On an empty, unselected lane the stock grid lights one column at a time.
    # The saved kick pattern is identical in all three of these captures.
    with Image.open(output/'stopped.png') as stopped:
        columns = []
        for name in ('playing', 'playing-next'):
            with Image.open(output/(name+'.png')) as image:
                marked = [i for i in range(16)
                          if image.getpixel((16+i*14, 100)) != stopped.getpixel((16+i*14, 100))]
                column, = marked
                columns.append(column)
        assert columns[1] == (columns[0]+1) % 16, columns
    return peaks


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator', 'stock', 'fitted', 'output'):
        args.add_argument(name, type=Path)
    paths = args.parse_args()
    for name in ('stock', 'fitted'):
        peaks = check_firmware(paths.emulator, getattr(paths, name), paths.output/name, name == 'fitted')
        print(f'{name}: ALGORITHM selects tracks 1, 2, 3, 4. Lowest white key = MIDI 36. '
              f'F3 on the grid writes silently. Playback crosses all 16 boxes twice. '
              f'KICK = 1,5,9,13 after wrong-lane and toggle checks. PCM peak (last 0.5 s): {peaks}',
              flush=True)


if __name__ == '__main__':
    main()

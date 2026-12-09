#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check every LCD write while composing on lesson 30, including between screenshots."""
import argparse
from pathlib import Path
import re

from PIL import Image

from course_walk import FIT, Panel, guide, lesson_source, plan, scratch_flash, verify_seed_firmware
from five_step_emulator import GUIDE, LOCAL, SCREEN, STEP, decode_state
from hello_scene_check import host_renderer, rgb565
from tater_course4 import parse_course
from tater_scene import CORNER
from usb_emulator import USB_MIDI_MESSAGE, run_shot, sysex

WINDOW = re.compile(r'^lcd: RAMWR window \((\d+), (\d+), (\d+), (\d+)\)', re.MULTILINE)


def lcd_windows(log):
    return [tuple(map(int, m.groups())) for m in WINDOW.finditer(log)]


def touches(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def guide_view(shot, time):
    # A timed SPI transfer can delay a USB reply by more than one UI frame.
    reply, = shot.replies(GUIDE, time, time+150)
    assert reply.startswith(bytes((1,0))), reply
    return decode_state(reply)[:4]


def verify(emulator, firmware, pack, seed, output):
    verify_seed_firmware(firmware, seed)
    phrases, steps = lesson_source(next((FIT/'lessons').glob('30-*.md')))
    free, = (n for n, step in enumerate(steps, 1) if 'Strip corner' in step)
    course, _ = parse_course(pack.read_bytes())
    badge, = course[29][free-1].all('TEXT')
    strip, = course[29][free].all('TEXT')
    assert badge[0] == CORNER and 120 <= strip[0] < 240
    corner = (0, 0, badge[1]-1, badge[2]-1)
    bottom = (0, strip[0], 239, 239)
    choices = {(30,3):'right'}
    for key, side in [('OCT-', 'left'), ('OCT+', 'right')]:
        if steps[0].get(key, '').startswith('Start empty'):
            choices[30,1] = side
    intro = plan(30, phrases, steps, True, {}, overrides=choices)
    begin = next(t for t, n, kind, _ in intro.checks if n == free and kind == 'gesture')
    panel = Panel(begin + 500)
    panel.edges.extend((t, key) for t, key in intro.edges if t < begin)
    points = []
    def mark(label, step, playing):
        points.append((panel.time, label, step, playing))
        panel.time += 150

    mark('corner stopped', free, False)
    panel.time += 1700
    panel.tap('PLAY')
    mark('TRACKS playing', free, True)
    panel.time += 8000
    mark('before changing page', free, True)
    panel.tap('SEQ')
    mark('SEQ playing', free, True)
    panel.time += 3800
    panel.tap('HOME')
    panel.time += 1600
    panel.tap('PLAY')
    panel.time += 800
    panel.tap('SAVE')
    mark('SONG stopped', free, False)
    panel.time += 900
    mark('before finishing', free, False)
    panel.tap('OCTUP')
    mark('ordinary strip', free+1, False)
    panel.tap('HOME')
    panel.tap('PLAY')
    mark('ordinary strip playing', free+1, True)
    panel.time += 3000
    mark('ordinary strip settled', free+1, True)

    output.mkdir(parents=True)
    flash = output/'flash.bin'
    scratch_flash(seed, pack, 30, flash)
    reads = [(t, guide(1)) for t, *_ in points]
    reads += [(t+40, sysex(77,(0,))) for t, *_ in points]
    shot = run_shot(emulator, firmware, output/'machine', duration=panel.time+100, usb=reads,
                    flash=flash, keys=','.join(f'{t}:{k}' for t,k in panel.edges),
                    timed_lcd=True, trace_lcd=True)
    log = shot.log.read_text()
    # A USB state reply and a new LCD window share the emulator's ordered log.
    # Use the actual reply offsets, not wall time, to delimit the display writes.
    marks = [(int(m[1]), m.end()) for m in USB_MIDI_MESSAGE.finditer(log)
             if bytes.fromhex(m[2]).startswith(sysex(78,(1,0))[:-1])]
    offsets = {}
    for t, label, step, playing in points:
        state = guide_view(shot, t)
        assert state == (LOCAL,30,step,STEP), (label, state)
        live, = shot.replies(77,t+40,t+150)
        assert bool(live[1] & 1) == playing, (label, live)
        offsets[label], = (offset for at,offset in marks if t <= at < t+150)
    def between(first, last):
        return lcd_windows(log[offsets[first]:offsets[last]])

    assert corner in lcd_windows(log[:offsets['corner stopped']]), 'corner never drawn'
    assert bottom in between('before finishing','ordinary strip'), 'save strip never drawn'
    # Verify that the protected area actually contains all authored pixels.
    # The shot above ends on the full-width strip. Replay into the middle of
    # active playback for a second capture of the smaller reminder.
    render_dir = output/'reference'
    render_dir.mkdir()
    render = host_renderer(render_dir)
    halfway = next(t for t,s,*_ in points if s == 'TRACKS playing') + 4000
    mid_flash = output/'corner-flash.bin'
    scratch_flash(seed, pack, 30, mid_flash)
    mid = run_shot(emulator, firmware, output/'playing', duration=halfway,
                   keys=','.join(f'{t}:{k}' for t,k in panel.edges if t<halfway),
                   flash=mid_flash, timed_lcd=True, usb=[(halfway-150, guide(1))])
    assert guide_view(mid, halfway-150) == (LOCAL,30,free,STEP)
    for captured, scene, rect in [(mid, badge, corner), (shot, strip, bottom)]:
        x, y, right, last = rect
        box = (x, y, right+1, last+1)
        ref = Image.frombytes('RGB',(240,240),render(scene),'raw','BGR;16')
        with Image.open(captured.panel) as frame:
            actual = frame.crop(SCREEN).resize((240,240), Image.Resampling.NEAREST)
        assert rgb565(actual.crop(box)) == rgb565(ref.crop(box)), ('strip pixel mismatch',rect)
    failure = []
    for first, last, rect in [('corner stopped','before finishing',corner),
                               ('ordinary strip','ordinary strip settled',bottom)]:
        windows = between(first,last)
        crossing = [w for w in windows if w != rect and touches(w,rect)]
        print(f'{first}: {len(windows)} LCD windows, {len(crossing)} stock overlaps, '
              f'{windows.count(rect)} complete strip writes')
        if crossing:
            failure.append((first, len(crossing), crossing[:3]))
    # No keys change during this interval. A repeated repaint on the beat is a
    # regression even if nobody samples the moment before it restores the badge.
    playback = between('TRACKS playing', 'before changing page')
    if corner in playback:
        failure.append(('badge repaints during undisturbed playback', playback.count(corner)))
    assert not failure, failure
    assert any(w[0] == corner[2]+1 and w[1] <= corner[3] for w in playback), 'clock at right stalled'
    assert any(w[1] > corner[3] for w in playback), 'stock page below corner stalled'
    ordinary = between('ordinary strip playing','ordinary strip settled')
    assert ordinary and not any(touches(w,bottom) for w in ordinary), 'ordinary strip or playback stalled'
    print('Lesson 30 corner stayed steady through TRACKS, SEQ, SONG and a transport stop. '
          'The full-width save strip remained protected during playback.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','output'):
        parser.add_argument(name,type=Path)
    verify(**vars(parser.parse_args()))

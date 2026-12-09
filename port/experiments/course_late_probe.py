#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check stored song orders and re-read the four HAT levels during a completed course walk."""
import argparse
import csv
import json
from pathlib import Path

from course_walk import scratch_flash
from hello_song_emulator import OBJECTS, SETTINGS, current_object, project
from usb_emulator import run_shot, sysex


def completed(walk, lesson):
    directory = walk / f'lesson-{lesson:02}'
    for run in sorted(directory.glob('run-*'), reverse=True):
        with (run / 'states.tsv').open() as f:
            rows = list(csv.DictReader(f, delimiter='\t'))
        if (rows[-1]['step'], rows[-1]['view']) == ('0', '4'):
            return run, rows
    raise ValueError(f'Provide a successful lesson {lesson} walk')


def entries(flash):
    order = current_object(flash.read_bytes(), SETTINGS)[48:84]
    return [('ABCD'[order[4+2*i]], order[5+2*i]) for i in range(order[0])]


def unpack_seven_bit_groups(parts):
    return sum(payload << (7 * i) for i, payload in enumerate(parts))


def check(args):
    directory = args.output
    directory.mkdir(parents=True)
    walk = args.walk
    saved = {}
    for n in (25, 26, 30):
        run, _ = completed(walk, n)
        order = entries(run / 'flash.bin')
        if n == 25:
            assert [s for s, _ in order] == list('ABC') and all(b >= 1 for _, b in order), order
        elif n == 26:
            assert order == [('A',4), ('B',4), ('C',8), ('D',4)], order
        else:
            assert [s for s, _ in order] == list('ABC'), order
            image = (run / 'flash.bin').read_bytes()
            slots = [project(current_object(image, OBJECTS[slot])) for slot in (2,3,4)]
            assert all(all(t['events'] for t in p['tracks']) for p in slots)
            patterns = [p['tracks'][3]['events'] for p in slots]
            assert all(patterns[i] != patterns[j] for i in range(3) for j in range(i))
        saved[str(n)] = {'entries': [{'section': section, 'bars': bars} for section, bars in order]}
        if n == 30:
            saved[str(n)]['occupied_boxes_per_track'] = [
                [len(t['events']) for t in slot['tracks']] for slot in slots
            ]
        print(f'Lesson {n} saved order: {order}')
    (directory/'saved-orders.json').write_text(json.dumps(saved, indent=2)+'\n')

    run, states = completed(walk, 28)
    # Read during the next instructional step, with the preceding target settled.
    boxes = (4, 8, 12, 16)
    probes = {}
    for done, current in enumerate((9, 11, 12, 13, 14)):
        enter = next(int(r['ms']) for r in states if r['step'] == str(current))
        for j, box in enumerate(boxes):
            probes[enter + 20 + j*80] = (box, 3 if j < done else 2)
    with (run/'panel.tsv').open() as f:
        edges = [(int(r['ms']), r['panel']) for r in csv.DictReader(f, delimiter='\t')]
    flash = directory / 'swing.bin'
    scratch_flash(args.seed, args.pack, 28, flash)
    shot = run_shot(args.emulator, args.firmware, directory/'hat-readback', flash=flash,
                    duration=max(probes)+900, keys=','.join(f'{t}:{k}' for t,k in edges if t<max(probes)+900),
                    usb=[(t, sysex(33,(box-1,))) for t,(box,_) in probes.items()])
    report = []
    for t, (box,want) in probes.items():
        data, = shot.replies(33,t,t+78)
        assert data[0] == box-1 and unpack_seven_bit_groups(data[1:4]) & (1<<4), (t,box,data)
        level = (unpack_seven_bit_groups(data[4:9]) >> 8) & 3
        assert level == want, (t,box,level,want)
        report.append((t,box,'hard' if level==3 else 'soft'))
    with (directory/'hat-levels.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(('emulated_ms','box','HAT_level'))
        w.writerows(report)
    print('Lesson 28: twenty native lane readbacks confirm each requested HAT changed from SOFT to HARD in turn.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('emulator', 'firmware', 'pack', 'seed', 'walk', 'output'):
        p.add_argument(field,type=Path)
    check(p.parse_args())

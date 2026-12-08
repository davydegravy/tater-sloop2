#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise lesson 29's panel gestures and read every stock drum step before clearing and after recall."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil

from hello_song_emulator import disk_song, project
from host_backup_emulator import Session
from house_one import SCORE, editor_song, encode_song, make_sections
from usb_emulator import run_shot, sysex


def tap(actions, time, key):
    actions.extend(((time, key), (time + 95, key + '^')))


def verify(emulator, firmware, out, seed=None):
    out.mkdir(parents=True)
    flash = out / 'lesson-29.bin'
    if seed:
        shutil.copyfile(seed, flash)
    else:
        session = Session(emulator, firmware, flash, out)
        _, previous = session.capture('before-install')
        session.restore('install-house-one', editor_song(encode_song()), previous)
    order, reference = make_sections(json.loads(SCORE.read_text()))
    projects, original_order = disk_song(flash)
    assert original_order == order and [projects[i] for i in range(2, 6)] == reference
    assert project(reference[0])['tracks'] != project(reference[2])['tracks']

    # Recall C into the working loop, select drums, then perform the learner's
    # SAVE A, destructive drum-track clear, and LOAD A, in one uninterrupted boot.
    actions = [(2400, 'SAVE'), (2900, 'SAVE^'), (3450, 'e1:+1'), (3800, 'e1:+1'),
               (4150, 'e1:+1'), (13600, 'SAVE'), (14800, 'SAVE^'),
               (16100, 'REC'), (18800, 'REC^'), (27800, 'SAVE'), (28550, 'SAVE^')]
    tap(actions, 2600, 'A3')   # SAVE + key 3 loads section C
    tap(actions, 13900, 'C4')  # SAVE + key 5, confirm replacing A
    tap(actions, 14400, 'C4')
    tap(actions, 15300, 'PLAY')
    tap(actions, 26900, 'PLAY')
    tap(actions, 28100, 'F3')  # SAVE + key 1 recalls A
    tap(actions, 36800, 'PLAY')
    tap(actions, 41300, 'PLAY')
    phases = {'opening': 5500, 'cleared': 19400, 'recalled': 29100}
    # ED_DRUM_STEP returns all 16 lane bits, hit levels and ratchets for each box.
    requests = [(start + i*110, sysex(33, (i,))) for start in phases.values() for i in range(64)]
    live_times = [(4750, False), (15750, True), (26600, True), (27300, False),
                  (36350, False), (40900, True), (41900, False)]
    requests += [(t, sysex(77, (0,))) for t, _ in live_times]
    shot = run_shot(emulator, firmware, out/'walk', flash=flash, duration=60000,
                    keys=','.join(f'{t}:{key}' for t, key in sorted(actions)), usb=requests)
    patterns = {}
    report = {}
    for label, start in phases.items():
        rows = []
        for index in range(64):
            time = start + 110*index
            reply, = shot.replies(33, time, time + 109)
            assert len(reply) == 14 and reply[0] == index
            rows.append(reply[1:])
        patterns[label] = rows
        masks = [row[0] | row[1] << 7 | row[2] << 14 for row in rows]
        report[label] = {'boxes_with_hits': sum(bool(mask) for mask in masks),
                         'total_hits': sum(bin(mask).count('1') for mask in masks),
                         'wire_sha256': hashlib.sha256(b''.join(rows)).hexdigest()}
    expected = project(reference[2])['tracks'][3]['events']
    assert expected == {i: row[0] | row[1] << 7 | row[2] << 14
                        for i, row in enumerate(patterns['opening']) if any(row[:3])}
    assert report['cleared']['total_hits'] == 0
    assert patterns['recalled'] == patterns['opening']
    for time, playing in live_times:
        live, = shot.replies(77, time, time + 200)
        assert bool(live[1] & 1) == playing
    saved, final_order = disk_song(flash)
    assert final_order == order and [saved[i] for i in (3, 4, 5)] == reference[1:]
    assert project(saved[2])['tracks'] == project(reference[2])['tracks']
    assert project(saved[0])['tracks'] == project(saved[2])['tracks']
    report['transport'] = [int(flag) for _, flag in live_times]
    (out/'results.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


def verify_guided(emulator, firmware, pack, seed, walk, out):
    """Replay the actual local lesson's panel schedule up to each checkpoint."""
    from course_late_probe import completed
    from course_walk import scratch_flash

    out.mkdir(parents=True)
    run, states = completed(walk, 29)
    with (run/'panel.tsv').open() as f:
        edges = [(int(row['ms']), row['panel']) for row in csv.DictReader(f, delimiter='\t')]
    rows_by_phase = {}
    for step, label in ((7, 'saved'), (10, 'cleared'), (12, 'recalled')):
        # Stop adding panel events once this lesson screen is reached. The
        # instrument keeps running while the editor reads the complete pattern.
        at = next(int(r['ms']) for r in states if r['step'] == str(step))
        scratch = out/label
        scratch.mkdir()
        flash = scratch/'flash.bin'
        scratch_flash(seed, pack, 29, flash)
        reads = [(at+200+i*110, sysex(33,(i,))) for i in range(64)]
        shot = run_shot(emulator, firmware, scratch/'machine', flash=flash, duration=at+7400,
                        keys=','.join(f'{t}:{k}' for t,k in edges if t<at), usb=reads)
        rows = []
        for i,(ms,_) in enumerate(reads):
            data, = shot.replies(33,ms,ms+109)
            assert len(data)==14 and data[0]==i
            rows.append(data[1:])
        rows_by_phase[label] = rows
    assert rows_by_phase['saved'] == rows_by_phase['recalled']
    counts = {stage: sum(bin(row[0]|row[1]<<7|row[2]<<14).count('1') for row in rows)
              for stage,rows in rows_by_phase.items()}
    assert counts == {'saved':72,'cleared':0,'recalled':72}, counts
    print('Local lesson 29, all 64 native drum boxes read three times:',counts)
    return counts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for param in ('emulator','firmware','output'):
        parser.add_argument(param, type=Path)
    parser.add_argument('--seed', type=Path, help='disposable image with HOUSE ONE in A–D')
    parser.add_argument('--pack', type=Path, help='full fitted course when checking a local lesson walk')
    parser.add_argument('--walk', type=Path, help='course_walk output containing a completed local lesson 29')
    args = parser.parse_args()
    if args.pack or args.walk:
        if not all((args.pack,args.walk,args.seed)):
            parser.error('guided checks require --pack, --walk and --seed')
        verify_guided(args.emulator.resolve(), args.firmware.resolve(), args.pack, args.seed,
                      args.walk, args.output.resolve())
    else:
        verify(args.emulator.resolve(), args.firmware.resolve(), args.output.resolve(), args.seed)

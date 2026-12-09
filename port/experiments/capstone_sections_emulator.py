#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Try four mistaken recalls after lesson 29, save an original section, and revisit it."""
import argparse
import json
from pathlib import Path

from course_late_probe import completed
from course_walk import FIT, Panel, lesson_source, plan, scratch_flash, verify_seed_firmware
from five_step_emulator import LOCAL, STEP, guide, state_at
from hello_song_emulator import disk_song, project
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, walk, output):
    run, _ = completed(walk, 29)
    seed = run / 'flash.bin'
    verify_seed_firmware(firmware, seed)
    sections, order = disk_song(seed)
    # Lesson 29 deliberately stores House One C in A after selecting the drums.
    assert all(project(sections[i])['tracks'][3]['events'] for i in range(2, 6))
    assert project(sections[2])['tracks'] == project(sections[4])['tracks']
    phrases, steps = lesson_source(next((FIT / 'lessons').glob('30-*.md')))
    free, = (i for i, s in enumerate(steps, 1) if 'Strip corner' in s)
    output.mkdir(parents=True)
    flash = output / 'flash.bin'
    scratch_flash(seed, pack, 30, flash)
    report, transport = {}, {}

    def start(action):
        side, = (side for key,side in (('OCT+', 'right'), ('OCT-', 'left'))
                 if steps[0].get(key, '').startswith(action))
        intro = plan(30, phrases, steps, True, {}, overrides={(30, 1): side, (30, 3): 'right'})
        t = next(t for t, n, kind, _ in intro.checks if n == free and kind == 'gesture')
        p = Panel(t + 400)
        p.edges.extend((at, key) for at, key in intro.edges if at < t)
        return p

    def replay(label, panel, checks):
        requests = []
        for at, _ in checks:
            requests.extend(((at, guide(1)), (at+60, sysex(77, (0,))), (at+120, sysex(30, (0, 0))),
                             (at+180, sysex(30, (0, 1))), (at+240, sysex(33, (0,)))))
        shot = run_shot(emulator, firmware, output / label, flash=flash, duration=panel.time + 24000,
                        keys=','.join(f'{t}:{k}' for t,k in panel.edges), usb=requests)
        for at, name in checks:
            state = state_at(shot, at)
            assert (state.mode, state.lesson, state.step, state.view) == (LOCAL, 30, free, STEP), (name,state)
            live, = shot.replies(77, at+60, at+110)
            note0, = shot.replies(30, at+120, at+170)
            note1, = shot.replies(30, at+180, at+230)
            drum, = shot.replies(33, at+240, at+295)
            assert note0[:2] == b'\0\0' and note1[:2] == b'\0\1' and drum[0] == 0
            transport[name] = dict(playing=live[1] & 1, section=live[5], queued=live[6], chain=live[7], index=live[8])
            report[name] = dict(slots=live[19], song_length=live[16],
                                notes=[list(n[3:3+n[2]]) for n in (note0,note1)],
                                drum=drum[1] | drum[2] << 7 | drum[3] << 14)
        (output / 'checks.json').write_text(json.dumps(dict(music=report, live=transport), indent=2)+'\n')

    panel = start('Start empty')
    checks = []

    def check(name):
        checks.append((panel.time, name))
        panel.time += 350

    check('start empty')
    panel.play('hold EDIT, press OCT-, let go', phrases)
    check('undo after start empty')
    panel.play('press SEQ, tap A3, press HOME', phrases)
    check('own note')
    for i in range(1, 5):
        panel.play(f'hold SAVE, tap box {i}', phrases)
        check(f'mistaken recall {i}')
    panel.play('hold SAVE, tap box 7', phrases)  # one tap stores a previously empty C
    check('saved C')
    # Native note entry advanced the cursor. Put the next note in the working loop only.
    panel.play('press SEQ, tap C4, press HOME', phrases)
    check('working edit')
    panel.play('hold SAVE, tap box 3', phrases)
    check('first C recall keeps working edit')
    replay('fresh', panel, checks)
    start_empty, own = report['start empty'], report['own note']
    assert all(report[f'mistaken recall {i}']['notes'] == own['notes'] and
               report[f'mistaken recall {i}']['drum'] == own['drum'] for i in range(1,5)), report
    assert start_empty['slots'] == 0 and start_empty['song_length'] == 1 and start_empty['notes'] == [[],[]] and not start_empty['drum'], report
    assert report['undo after start empty'] == start_empty, report
    assert len(own['notes'][0]) == 1 and not own['notes'][1], own
    assert report['first C recall keeps working edit'] == report['working edit'], report
    assert report['saved C']['slots'] == 4 and report['working edit']['slots'] == 4, report
    sections, fresh_order = disk_song(flash)
    assert order != fresh_order and fresh_order[0] == 1 and fresh_order[4] == 0
    assert all(not sections[i] for i in (2,3,5))
    saved = project(sections[4])['tracks'][0]['events']
    working = project(sections[0])['tracks'][0]['events']
    assert saved == {0: tuple(own['notes'][0])} and len(working) == 2 and working[0] == saved[0], (saved, working)
    assert [list(working[i]) for i in (0,1)] == report['working edit']['notes']

    panel, checks = start('Keep song'), []
    check('keep after reboot')
    panel.play('hold SAVE, tap box 1', phrases)
    check('A still empty after reboot')
    panel.play('hold SAVE, tap box 3', phrases)
    check('first C recall after reboot')
    # Keep SAVE down: these three presses are close enough for a stale confirmation to fire.
    panel.edge('SAVE', 350)
    panel.tap('F3')   # first white key, empty A
    panel.tap('A3')   # third white key, occupied C
    panel.edge('SAVE^', 200)
    check('different empty slot cancelled C')
    panel.time += 3200
    panel.play('hold SAVE, tap box 3', phrases)
    check('expired C confirmation asked again')
    panel.play('hold SAVE, tap box 3', phrases)
    check('confirmed own C')
    replay('keep', panel, checks)
    assert report['keep after reboot'] == report['working edit'], report
    assert report['A still empty after reboot'] == report['working edit'], report
    assert report['first C recall after reboot'] == report['working edit'], report
    assert report['different empty slot cancelled C'] == report['working edit'], report
    assert report['expired C confirmation asked again'] == report['working edit'], report
    assert report['confirmed own C'] == report['saved C'], report
    after, after_order = disk_song(flash)
    assert all(after[i] == sections[i] for i in range(2,6)) and after_order == fresh_order
    # Also revisit a song that still contains examples. The learner's saved B
    # and a later working edit coexist with the unchanged House One A/C/D.
    flash = output / 'mixed.bin'
    scratch_flash(seed, pack, 30, flash)
    panel, checks = start('Keep song'), []
    check('kept examples')
    panel.play('turn ALGORITHM left 4, press SEQ, tap A3, press HOME, '
               'hold SAVE, tap box 6 6', phrases)
    check('custom B')
    panel.play('press SEQ, tap C4, press HOME', phrases)
    check('mixed working edit')
    for i in (1,2,1):
        panel.play(f'hold SAVE, tap box {i}', phrases)
        check(f'mixed first {i} at {len(checks)}')
    panel.play('hold SAVE, tap box 1', phrases)
    check('confirmed House One A')
    replay('mixed', panel, checks)
    assert report['kept examples']['slots'] == 15 and report['kept examples']['song_length'] == order[0]
    assert report['mixed working edit']['notes'] != report['custom B']['notes']
    assert all(report[name] == report['mixed working edit'] for _,name in checks if name.startswith('mixed first'))
    assert report['confirmed House One A']['notes'] == report['kept examples']['notes']
    final, final_order = disk_song(flash)
    initial, initial_order = disk_song(seed)
    assert final_order == initial_order and all(final[i] == initial[i] for i in (2,4,5))
    b_notes = project(final[3])['tracks'][0]['events']
    assert list(b_notes[0]) == report['custom B']['notes'][0]
    assert final[3] != initial[3]
    # Loop playback uses a different native path: one tap ordinarily queues the
    # section for the next bar, then more taps in the same SAVE hold make a chain.
    seed_mixed, flash = flash, output / 'playing.bin'
    scratch_flash(seed_mixed, pack, 30, flash)
    panel, checks = start('Keep song'), []
    panel.play('hold SAVE, tap box 2 2, let go, press SEQ, tap C4, press HOME, press PLAY', phrases)
    check('playing own edit')
    panel.play('hold SAVE, tap box 1', phrases)
    check('one A while playing')
    panel.time += 3400  # cross the next bar and expire confirmation
    check('still own loop after downbeat')
    panel.play('hold SAVE, tap box 1 1 2 3', phrases)
    check('intentional A B C chain')
    for i in range(35):
        panel.time += 230  # including the reads this samples every 580 ms
        check(f'chain sample {i}')
    panel.tap('PLAY')
    replay('playing', panel, checks)
    own_playing = report['playing own edit']
    assert own_playing['notes'] != report['kept examples']['notes']
    for label in ('playing own edit', 'one A while playing', 'still own loop after downbeat'):
        assert report[label] == own_playing and transport[label] == dict(playing=1, section=2, queued=0, chain=0, index=0)
    sequence = []
    for i in range(35):
        t = transport[f'chain sample {i}']
        assert t['playing'] and t['chain'] == 3, t
        if t['section'] == t['index'] + 1 and (not sequence or sequence[-1] != t['section']):
            sequence.append(t['section'])
    assert sequence[:3] == [1,2,3], sequence
    print('After lesson 29, all four mistaken recalls preserved the new loop. Section C, the separate working '
          'edit, three empty slots and the order survived the power cycle and Keep choice. A first occupied recall and '
          'an expired confirmation left edits in place. While playing, a single recall left the edit intact beyond the '
          'next bar, and the deliberate A–B–C chain played in order.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','walk','output'):
        parser.add_argument(name, type=Path)
    verify(**vars(parser.parse_args()))

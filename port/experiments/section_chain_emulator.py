#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Play lesson 25's live chain with a slow entry, a wrong order and an early stop."""
import argparse
import csv
import json
from pathlib import Path

from course_late_probe import completed, entries
from course_walk import FIT, Panel, guide, lesson_source, scratch_flash, verify_seed_firmware
from five_step_emulator import DONE, LOCAL, STEP, state_at
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, pack, seed, walk, output):
    verify_seed_firmware(firmware, seed)
    output.mkdir(parents=True)
    phrases, steps = lesson_source(next((FIT/'lessons').glob('25-*.md')))
    chain, = (i for i,s in enumerate(steps,1) if s.get('Until')=='chain is A B C')
    stop, = (i for i,s in enumerate(steps,1) if s.get('Until')=='stopped')
    assert stop==chain+1 and steps[-1].get('OCT+')=='Done'
    # Begin at the actual chain prompt using the successful walk's real panel inputs.
    run, _ = completed(walk, 25)
    with (run/'phases.tsv').open() as f:
        ready = next(int(row['ms']) for row in csv.DictReader(f, delimiter='\t') if int(row['step'])==chain)
    with (run/'panel.tsv').open() as f:
        prefix = [(int(row['ms']),row['panel']) for row in csv.DictReader(f,delimiter='\t')
                  if int(row['ms'])<ready]

    for case in ('listen','early-stop-and-retry'):
        flash = output/(case+'.bin')
        scratch_flash(seed,pack,25,flash)
        p = Panel(ready+150)
        p.edges = list(prefix)
        checks = []
        def check(label, step, playing, length=None):
            checks.append((p.time,label,step,playing,length))
            p.time += 150

        check('chain prompt',chain,1,0)
        if case=='early-stop-and-retry':
            p.tap('PLAY')
            check('stopped before entering any keys',chain,0,0)
            p.play('hold SAVE, tap box 1 2 3',phrases)
            check('three keys while stopped do not start a chain',chain,0,0)
            p.tap('PLAY')
            check('ordinary loop is playing again',chain,1,0)
            for box in (1,2,3):
                p.play(f'hold SAVE, tap box {box}',phrases)
            check('releasing SAVE between taps only selects individual sections',chain,1,0)
            p.play('hold SAVE, tap box 1 3 2',phrases)
            check('wrong three-part chain stays on this prompt',chain,1,3)
        # Keep the modifier held and pause between taps, even over a bar boundary.
        p.edge('SAVE',350)
        for key in ('F3','G3','A3'):
            p.tap(key)
            p.time += 600
        check('taps alone do not finish until SAVE is released',chain,1,0)
        p.edge('SAVE^',300)
        check('correct chain, waiting for PLAY to stop',stop,1,3)
        if case=='listen':
            # Sample nearly two full A/B/C cycles, without any panel input.
            for _ in range(50):
                p.time += 80
                check('listen',stop,1,3)
        p.tap('PLAY')
        check('one PLAY reaches cheat sheet',len(steps),0)
        p.tap('OCTUP')
        check('lesson complete',0,0)
        shot=run_shot(emulator,firmware,output/case,duration=p.time+1400,flash=flash,
                      keys=','.join(f'{at}:{key}' for at,key in p.edges),
                      usb=sorted([(at,guide(1)) for at,*_ in checks] +
                                 [(at+50,sysex(77,(0,))) for at,*_ in checks]))
        sequence, counts = [], []
        with (output/(case+'.tsv')).open('w') as f:
            report=csv.writer(f,delimiter='\t',lineterminator='\n')
            report.writerow(('ms','check','lesson_step','native_flags','chain_length','live_section','song_entries'))
            for at,label,step,playing,length in checks:
                actual=state_at(shot,at)
                live,=shot.replies(77,at+50,at+140)
                assert (actual.mode,actual.lesson,actual.step,actual.view)==(LOCAL,25,step,STEP if step else DONE), (
                    case,at,label,actual,step,live,shot.log)
                # SLOOP LIVE reports transport (bit 0), song mode (2), arrangement playback
                # (3) and song recorder (6). This lesson never arms the recorder.
                assert live[1]&77==playing, (case,at,label,live[1],playing)
                if length is not None:
                    assert live[7]==length, (case,at,label,live[7],length)
                counts.append(live[16])
                if label=='listen' and (not sequence or sequence[-1]!=live[5]):
                    sequence.append(live[5])
                report.writerow((at,label,step,live[1],live[7],live[5],live[16]))
        # The arranger's saved entry count never increased, regardless of the live chain.
        assert len(set(counts))==1, (case,counts)
        # The three sections played live must also leave the lesson setup's
        # six-entry song unchanged on disk, including every section and length.
        original=[tuple(entry) for entry in json.loads((FIT/'songs/house-one.json').read_text())['order']]
        assert entries(flash)==original and counts[0]==len(original), (case,entries(flash),counts[0])
        if case=='listen':
            assert any(sequence[i:i+4]==[1,2,3,1] for i in range(len(sequence)-3)), sequence
        print(f'{case}: reached Done, native chain verified, saved entry count stayed {counts[0]}.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','walk','output'):
        parser.add_argument(name,type=Path)
    verify(**vars(parser.parse_args()))

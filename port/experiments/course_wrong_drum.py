#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check a wrong lane, its on-screen recovery and a corrected hit in Sixteen boxes."""
import argparse
import csv
from pathlib import Path

from course_walk import FIT, Panel, guide, lesson_source, plan, scratch_flash
from usb_emulator import run_shot, sysex, u21


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','output'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    args.output.mkdir(parents=True)
    flash=args.output/'flash.bin'
    scratch_flash(args.seed,args.pack,2,flash)
    phrases,steps=lesson_source(FIT/'lessons/02-sixteen-boxes.md')
    schedule=plan(2,phrases,steps,True,{})
    start=next(t+70 for t,step,kind,_ in schedule.checks if step==8 and kind=='gesture')
    prefix=[(t,edge) for t,edge in schedule.edges if t<start]
    panel=Panel(start)
    reads=[]
    def sample(label):
        reads.append((label,panel.time))
        panel.time+=200
    sample('kick selected, empty')
    panel.play('tap black 2, tap box 1',phrases)
    sample('snare written, wrong lane')
    panel.play('tap black 1',phrases)
    sample('kick selected, still missing')
    panel.play('tap box 1',phrases)
    sample('kick written, next step')
    usb=[]
    for label,t in reads:
        revision=schedule.revisions[start-70]+(label=='kick written, next step')
        usb += [(t,guide(1)),(t+35,guide(16,u21(revision))),(t+70,sysex(33,(0,)))]
    shot=run_shot(args.emulator,args.firmware,args.output/'machine',duration=panel.time+300,
                  keys=','.join(f'{t}:{k}' for t,k in prefix+panel.edges),usb=usb,flash=flash)
    rows=[]
    for (label,t),(step,notice,pattern) in zip(reads,((8,0,0),(8,1,4),(8,0,4),(9,0,5))):
        state,=shot.replies(78,t,t+25)
        phase,=shot.replies(78,t+35,t+65)
        drum,=shot.replies(33,t+70,t+110)
        mask=int.from_bytes(drum[1:3],'little')
        assert state[:6]==bytes((1,0,1,2,step,3)),(label,state)
        assert phase[:2]==bytes((16,0)) and phase[-1]==notice,(label,phase)
        assert mask==pattern,(label,drum)
        rows.append((label,t,step,phase[-1],mask))
    with (args.output/'wrong-drum.tsv').open('w') as output:
        writer=csv.writer(output,delimiter='\t',lineterminator='\n')
        writer.writerow(('case','ms','lesson_step','guide_notice','box_1_lane_mask'))
        writer.writerows(rows)
    print('Step 8 waited for KICK, the wrong-lane notice cleared on KICK, and writing KICK advanced to step 9.')


if __name__=='__main__':main()

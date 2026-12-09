#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Replay a completed lesson walk without any USB and compare its entire completion LCD."""
import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re

from PIL import Image
from course_walk import scratch_flash, verify_seed_firmware
from five_step_emulator import SCREEN
from usb_emulator import run_shot


def replay(args, number):
    prefix = args.walk / f'lesson-{number:02}'
    for source in sorted(prefix.glob('run-*'), reverse=True):
        with (source/'states.tsv').open() as stream:
            end = list(csv.DictReader(stream,delimiter='\t'))[-1]
        if (end['mode'],end['lesson'],end['step'],end['view'])==('1',str(number),'0','4'):
            break
    else:
        raise ValueError(f'Missing completed on-device walkthrough for lesson {number}')
    folder = args.output/f'lesson-{number:02}'
    folder.mkdir(parents=True)
    flash = folder/'flash.bin'
    scratch_flash(args.seed,args.pack,number,flash)
    with (source/'panel.tsv').open() as stream:
        keys = ','.join(row['ms']+':'+row['panel'] for row in csv.DictReader(stream,delimiter='\t'))
    log = (source/'machine/emulator.log').read_text()
    duration = int(re.search(r'work/panel.ppm at (\d+) ms',log)[1])
    shot = run_shot(args.emulator,args.firmware,folder/'machine',duration=duration,
                    flash=flash,keys=keys,cable=False)
    assert not shot.messages,shot.log
    with Image.open(shot.panel) as actual, Image.open(source/'machine/work/panel.ppm') as checked:
        assert actual.crop(SCREEN).tobytes()==checked.crop(SCREEN).tobytes(),(number,shot.log)
    print(f'Lesson {number:02}: identical completion LCD with USB disconnected.',flush=True)
    return number,duration


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','walk','output'): p.add_argument(name,type=Path)
    p.add_argument('--lessons',type=int,nargs='+',default=list(range(1,31)))
    p.add_argument('--jobs',type=int,default=3)
    args=p.parse_args()
    verify_seed_firmware(args.firmware, args.seed)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results=list(pool.map(lambda n:replay(args,n),args.lessons))
    with (args.output/'results.tsv').open('w') as output:
        print('lesson\temulated_ms\tUSB connected\tcompletion LCD equals observed run',file=output)
        for n,ms in results: print(n,ms,'no','yes',sep='\t',file=output)

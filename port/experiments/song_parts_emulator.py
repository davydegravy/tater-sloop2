#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare lesson 24's part names with the native arranger clock and capture both quiz feedback paths."""
import argparse
import csv
from pathlib import Path
import tempfile

from PIL import Image

from course_late_probe import completed
from course_walk import scratch_flash
from five_step_emulator import save_screen
from hello_scene_check import host_renderer, rgb565
from tater_course4 import parse_course
from usb_emulator import run_shot, sysex


def edges(run):
    with (run / 'panel.tsv').open() as f:
        return [(int(row['ms']), row['panel']) for row in csv.DictReader(f, delimiter='\t')]


def replay(args, directory, run, stop, reads=()):
    directory.mkdir()
    flash = directory/'flash.bin'
    scratch_flash(args.seed, args.pack, 24, flash)
    keys = ','.join(f'{t}:{k}' for t,k in edges(run) if t<stop)
    return run_shot(args.emulator, args.firmware, directory/'machine', flash=flash,
                    keys=keys, usb=reads, duration=stop)


def check(args):
    args.output.mkdir(parents=True)
    correct, states = completed(args.correct, 24)
    wrong, _ = completed(args.wrong, 24)
    sections = 'ABCCDC'
    prompts = {5:(1,'A'), 6:(5,'B'), 7:(9,'C'), 8:(17,'D'), 9:(21,'C'),
               13:(1,'A'), 15:(6,'B'), 17:(10,'C'), 19:(18,'D'), 21:(22,'C')}
    times = {}
    for step in prompts:
        first = next(int(row['ms']) for row in states if row['step']==str(step))
        # The next poll can miss the exact changeover by a display frame. Sampling
        # 360 ms into the part lets the native transport and guide LCD both settle.
        times[step] = first+360
    reads = [(at,sysex(77,(0,))) for at in times.values()]
    clock = replay(args, args.output/'clock', correct, max(times.values())+420, reads)
    with (args.output/'parts.tsv').open('w') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(('lesson_step','emulated_ms','entry','absolute_bar','section','playing'))
        for step, (bar,want) in prompts.items():
            at=times[step]
            status, = clock.replies(77, at, at+140)
            assert status[1] & 9 == 9 and status[16]==6 and status[18]==4, (step,status)
            entry, native_bar = status[15], status[17]
            absolute_bar = 4*entry+native_bar+1
            assert (absolute_bar,sections[entry])==(bar,want), (step,bar,absolute_bar,entry,status)
            w.writerow((step,at,entry+1,absolute_bar,sections[entry],1))

    programs,_ = parse_course(args.pack.read_bytes())
    question = programs[23][12]
    with tempfile.TemporaryDirectory() as d:
        render = host_renderer(Path(d))
        for run,label,field,button in ((correct,'correct','RIGHTTXT','OCTDN'),(wrong,'wrong','WRONGTXT','OCTUP')):
            with (run/'phases.tsv').open() as f:
                ready = next(int(r['ms']) for r in csv.DictReader(f,delimiter='\t')
                             if r['step']=='13' and r['phase']=='4')
            press = next(t for t,k in edges(run) if t>ready and k==button)
            shot = replay(args,args.output/label,run,press+700)
            out = args.output/(label+'.png')
            save_screen(shot,out)
            scene, = question.all(field)
            with Image.open(out) as im:
                assert rgb565(im)==render(scene,encoder=0), (label,out)
    print('Five part strips and five questions matched the native section and absolute bar. '
          'Correct and wrong replies matched the expected LCD pixels.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','correct','wrong','output'):
        p.add_argument(name,type=Path)
    check(p.parse_args())

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Read the fitted course's NOTE, STEP and LEVEL frames from fm1-live's actual LCD."""
import argparse
from pathlib import Path
import shutil
import tempfile

from PIL import Image
from course_walk import FIT, lesson_source, plan, scratch_flash
from five_step_emulator import guide, save_screen, state_at
from hello_scene_check import host_renderer, rgb565
from note_dial_emulator import note_display, prefs
from tater_course4 import parse_course
from tater_scene import FIRST_DIAL, RECT, TOP_STRIP
from usb_emulator import run_shot


def frames(scene):
    at = 2 if scene[0] == TOP_STRIP else 1
    while at < len(scene):
        tag = scene[at]
        if tag >= FIRST_DIAL:
            x, y, w, h = scene[at+1:at+5]
            yield tag-FIRST_DIAL, (x,y,x+w,y+h)
        at += 5 if tag >= RECT else 3+(tag&63)


def check(args, render, course, lesson, advance=True):
    path = next((FIT/'lessons').glob(f'{lesson:02}-*.md'))
    phrases, steps = lesson_source(path)
    schedule = plan(lesson, phrases, steps, True, {}, overrides={})
    check_time = next(t for t,s,kind,_ in schedule.checks if s==10 and kind=='gesture')
    start = check_time+70
    edges = [(t,k) for t,k in schedule.edges if t<start]
    base = args.output/f'{lesson}-{int(advance)}'
    base.mkdir(parents=True)
    flash = base/'resume.bin'
    scratch_flash(args.seed,args.pack,lesson,flash)
    if lesson==8:
        prefs(args.emulator,args.firmware,flash,base/'preference',advance)
        # A note written at 1 leaves the cursor at 1 or 2, depending on STEP ADVANCE.
        first = 2 if advance else 1
        left = 255*(3-first)//(4-first)
        over = -(255*((4-first)-1)//(4-first))
        samples = [
            ('before',None,first,(0,),10),
            ('approach','e2:+1',first+1,(255//(4-first),),10),
        ]
        if not advance:
            samples.append(('closer','e2:+1',3,(left,),10))
        samples.extend([('on target','e2:+1',4,(255,),10),
                        ('past target','e2:+1',5,(over,),10),
                        ('return','e2:-1',4,(255,),10),
                        ('write','A3',None,(),11)])
    else:
        samples = [('before',None,None,(0,0),10),
                   ('approach','e3:+2',None,(170,0),10),
                   ('on target','e3:+1',None,(255,0),10),
                   ('past target','e3:+1',None,(-170,0),10),
                   ('wrong box level','e5:+1',None,(-170,0),10),
                   ('return','e3:-1',None,(255,0),10),
                   ('normal','e5:+1',None,(255,127),10),
                   ('hard','e5:+1',None,(),11)]
    t = start
    scene = course[lesson-1][9].all('TEXT')[0]
    rects = list(frames(scene))
    assert len(rects)==(1 if lesson==8 else 2)
    for label, edge, note, fills, step in samples:
        if edge:
            edges.append((t,edge))
            if not edge.startswith('e'):
                edges.append((t+100,edge+'^'))
        at = t+280
        folder = base/label.replace(' ','-')
        folder.mkdir()
        copy = folder/'flash.bin'
        shutil.copyfile(flash,copy)
        keys = ','.join(f'{ms}:{key}' for ms,key in edges)
        shot = run_shot(args.emulator,args.firmware,folder/'machine',duration=at+160,
                        flash=copy,keys=keys,usb=[(at,guide(1))])
        assert (state_at(shot,at).lesson,state_at(shot,at).step)==(lesson,step), (label,shot.log)
        screen = folder/'lcd.png'
        save_screen(shot,screen)
        with Image.open(screen) as lcd:
            if note is not None: assert note_display(lcd)==note,(label,note,note_display(lcd),screen)
            for (enc,rect),fill in zip(rects,fills):
                expected = Image.frombytes('RGB',(240,240),render(scene,encoder=enc,fill=fill),'raw','BGR;16')
                assert rgb565(lcd.crop(rect))==rgb565(expected.crop(rect)),(label,enc,fill,screen)
        t += 650
    print(f'Lesson {lesson} passed {len(samples)} panel checks; STEP ADVANCE {advance}',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','output'): parser.add_argument(name,type=Path)
    parser.add_argument('--lesson',type=int,choices=(8,28),nargs='+',default=[8,28])
    args=parser.parse_args()
    course,_=parse_course(args.pack.read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        render=host_renderer(Path(tmp))
        for number in args.lesson:
            for advance in ((False,True) if number==8 else (True,)):
                check(args,render,course,number,advance)

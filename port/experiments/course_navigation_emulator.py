#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the C4 lesson chooser, physical exits, final boundary and persistent selection in fm1-live."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import shutil

from PIL import Image, ImageChops

from course_walk import FIT, Panel, lesson_source, plan
from five_step_emulator import guide, state_at, save_screen
from hello_scene_check import rgb565
from usb_emulator import run_shot, u21

CLOSED, TITLE, STEP, DONE, CHOOSER, OVERVIEW, OPENING, LAST_LESSON = 0,1,3,4,6,7,8,9


class Walk:
    def __init__(self):
        self.panel=Panel(2350)
        self.checks=[]
        self.host=[]

    def check(self,label,lesson,step,view,mode=1):
        self.checks.append((self.panel.time,label,mode,lesson,step,view))
        self.panel.time+=120

    def turn(self,knob,direction,clicks):
        for _ in range(clicks):
            self.panel.edge(f'e{knob}:{direction}1',125)

    def both(self):
        self.panel.edge('OCTDN',5)
        self.panel.edge('OCTUP',1800)
        self.panel.edge('OCTUP^',50)
        self.panel.edge('OCTDN^',430)

    def start(self):
        self.panel.tap('OCTUP')
        self.panel.time+=350

    def open_list(self):
        self.start()
        self.panel.tap('OCTDN')
        self.panel.time+=350

    def run(self,emulator,firmware,flash,out,name,rows,screen=False):
        panel=self.panel
        shot=run_shot(emulator,firmware,out/name,flash=flash,duration=panel.time+190,
                      keys=','.join(f'{t}:{key}' for t,key in panel.edges),
                      usb=[*self.host,*[(row[0],guide(1)) for row in self.checks]],timed_lcd=True)
        for ms,label,mode,lesson,step,view in self.checks:
            # Saving the working loop can hold the emulated USB reply for a flash erase.
            # Checks are spaced by at least 120 ms, so the replies remain unambiguous.
            got=state_at(shot,ms,timeout=100)
            actual=(got.mode,got.lesson,got.step,got.view)
            assert actual==(mode,lesson,step,view),(name,label,actual,(mode,lesson,step,view),shot.log)
            rows.append((name,label,ms,*actual))
        if screen:
            save_screen(shot,out/(name+'.png'))
        return shot


def check_completion_pixels(path):
    # Teachie Beachie's assets/shots/lesson-30.png, in the panel's RGB565 format.
    # Every original pixel is preserved outside the additional fitted title.
    with Image.open(path) as image:
        lcd=image.convert('RGB')
    paper=lcd.getpixel((0,0))
    caption=(0,138,240,178)
    ink=lcd.crop(caption)
    assert ImageChops.difference(ink,Image.new('RGB',ink.size,paper)).getbbox(), 'missing lesson title'
    lcd.paste(paper,caption)
    assert sha256(rgb565(lcd)).hexdigest()=='a9b11843ce5295f175459832ee27a19132c6ecd013775056f84dbc1143aa4832',path


def host_bounds(emulator,firmware,seed,out,rows,last_step):
    # PRESENT_STORED indexes the installed directory; revision and both indices
    # must be accepted together before either the lesson or screen can change.
    connect=guide(8,b'\1sloop-2.8.5\0')
    baseline=run_shot(emulator,firmware,out/'host-handshake',duration=2900,flash=seed,
                      usb=[(2180,connect),(2600,guide(1))])
    state=state_at(baseline,2600)
    assert (state.mode,state.lesson,state.step,state.view)==(2,0,0,TITLE)
    rev=state.revision
    requests=[(2180,connect)]
    cases=[('zero lesson',0,1,rev),('past last lesson',31,1,rev),('largest wire lesson',127,1,rev),
           ('zero step',30,0,rev),('past final step',30,last_step+1,rev),('largest wire step',1,127,rev),
           ('stale revision',30,last_step,rev-1),('last valid card',30,last_step,rev)]
    for i,(_,lesson,step,wanted_revision) in enumerate(cases):
        ms=2600+i*220
        requests.extend(((ms,guide(11,(*u21(wanted_revision),lesson,step))),(ms+80,guide(1))))
    run=run_shot(emulator,firmware,out/'host-bounds',duration=4600,flash=seed,usb=requests)
    for i,(name,lesson,step,_) in enumerate(cases):
        ms=2600+i*220
        valid=i==len(cases)-1
        run.expect_reply(78,(11,0 if valid else 1),ms,ms+60)
        got=state_at(run,ms+80)
        assert (got.mode,got.lesson,got.step,got.view)==((2,30,last_step,STEP) if valid else (2,0,0,TITLE)),name
        assert (got.revision!=rev)==valid,name
        rows.append(('host-bounds',name,ms,got.mode,got.lesson,got.step,got.view))


def host_completion(emulator,firmware,seed,out,rows):
    # The computer leads a stored lesson through its last card, posts DONE,
    # then leaves the learner to replay or open the next lesson on the FM-1.
    _,steps=lesson_source(next((FIT/'lessons').glob('02-*.md')))
    connect=guide(8,b'\1sloop-2.8.5\0')
    base=run_shot(emulator,firmware,out/'host-done-handshake',duration=2900,flash=seed,
                  usb=[(2180,connect),(2600,guide(1))])
    revision=state_at(base,2600).revision
    for choice,after in [('OCTDN',(1,2,2,STEP)),('OCTUP',(1,3,0,OPENING))]:
        run=run_shot(emulator,firmware,out/('host-done-'+choice),duration=7200,flash=seed,
                     usb=[(2180,connect),(2700,guide(11,(*u21(revision),2,len(steps)))),
                          (3300,guide(6,(*u21(revision+1),2,0))),
                          (4000,guide(1)),(7000,guide(1))],keys=f'4600:{choice},4700:{choice}^')
        for ms,wanted in [(4000,(2,2,0,DONE)),(7000,after)]:
            state=state_at(run,ms)
            actual=state.mode,state.lesson,state.step,state.view
            assert actual==wanted,(choice,ms,actual,wanted,run.log)
            rows.append(('host-done',choice,ms,*actual))

    # Finish the final stored lesson under host control. Its local farewell
    # has no active controls; both octave taps are consumed until it closes.
    _,steps=lesson_source(next((FIT/'lessons').glob('30-*.md')))
    requests=[(2180,connect),(2700,guide(11,(*u21(revision),30,len(steps)))),
              (3300,guide(6,(*u21(revision+1),30,0))),(4000,guide(1)),(5400,guide(1))]
    keys='4600:OCTUP,4700:OCTUP^,5100:OCTDN,5200:OCTDN^'
    run=run_shot(emulator,firmware,out/'host-last-farewell',duration=5650,flash=seed,
                 usb=requests,keys=keys,timed_lcd=True)
    for ms,wanted in [(4000,(2,30,0,DONE)),(5400,(1,30,0,LAST_LESSON))]:
        got=state_at(run,ms)
        assert (got.mode,got.lesson,got.step,got.view)==wanted,(ms,got,wanted,run.log)
        rows.append(('host-last-farewell','Next',ms,*wanted))
    path=out/'last-farewell.png'
    save_screen(run,path)
    with Image.open(path) as image:
        # Original three-line course message, including its empty button area.
        assert sha256(rgb565(image)).hexdigest()=='182add49423f12904380c8d11552aeb2466406fb2c6afc415999c8f600546cff',path


def verify(emulator,firmware,seed,out):
    out.mkdir(parents=True)
    rows=[]
    def flash(name):
        path=out/(name+'.bin')
        shutil.copyfile(seed,path)
        return path

    # Check start at the first lesson, with a real left detent against the lower limit.
    w=Walk()
    w.check('power on',0,0,TITLE,0)
    w.run(emulator,firmware,flash('screen-title'),out,'title',rows,True)
    w.start()
    w.check('course overview',1,0,OVERVIEW)
    w.run(emulator,firmware,flash('overview'),out,'overview',rows,True)
    w.start()
    w.check('lesson opening',1,0,OPENING)
    w.panel.tap('OCTDN')
    w.turn(0,'-',1)
    w.check('SELECT left at first lesson',1,0,CHOOSER)
    w.start()
    w.panel.time+=1100
    w.check('begin first lesson',1,2,STEP)
    w.run(emulator,firmware,flash('first'),out,'first',rows)

    middle=flash('middle')
    w=Walk()
    w.open_list()
    w.turn(0,'+',14)
    w.check('14 SELECT detents',15,0,CHOOSER)
    w.start()
    w.panel.time+=1450
    w.check('begin middle lesson',15,2,STEP)
    w.panel.tap('HOME')
    w.check('HOME keeps current lesson',15,2,STEP)
    w.both()
    w.check('hold both octave buttons for lesson opening',15,0,OPENING)
    w.run(emulator,firmware,middle,out,'middle-exit',rows,True)

    # Reuse only the flash the instrument wrote while opening lesson 15.
    w=Walk()
    w.check('power cycle',0,0,TITLE,0)
    w.start()
    w.check('overview restored lesson',15,0,OVERVIEW)
    w.panel.tap('OCTDN')
    w.check('remembered selection',15,0,CHOOSER)
    w.panel.tap('OCTDN')
    w.check('Home from list',0,0,TITLE,0)
    w.panel.tap('OCTDN')
    w.check('Just play from title',0,0,CLOSED,0)
    w.run(emulator,firmware,middle,out,'remembered',rows)

    # Previously optional explanations are now visible to every learner.
    w=Walk()
    w.open_list()
    w.turn(0,'+',1)
    w.turn(2,'+',1)
    w.check('selected lesson',2,0,CHOOSER)
    w.start()
    w.panel.time+=1400
    w.check('first explanation',2,2,STEP)
    w.panel.tap('OCTUP')
    w.check('second explanation',2,3,STEP)
    w.panel.tap('OCTUP')
    w.check('track instruction',2,4,STEP)
    w.run(emulator,firmware,flash('explanations'),out,'explanations',rows)

    # Select lesson 30 using 30 individual clockwise clicks (one against the
    # upper stop). Replay the real authored capstone; only read-only guide
    # queries report which screen the keyboard reached.
    w=Walk()
    w.open_list()
    w.turn(0,'+',30)
    w.check('SELECT right at last lesson',30,0,CHOOSER)
    w.run(emulator,firmware,flash('screen-last'),out,'last-selected',rows,True)
    w.start()
    w.panel.time+=1050
    w.check('choose whether to keep the current song',30,1,STEP)
    phrases,steps=lesson_source(next((FIT/'lessons').glob('30-*.md')))
    intro=plan(30,phrases,steps,True,{},overrides={(30,3):'right'})
    free=next(t for t,n,kind,_ in intro.checks if n==9 and kind=='gesture')
    first=next(t for t,n,kind,_ in intro.checks if n==1 and kind=='answer')
    shift=w.panel.time-first
    w.panel.edges.extend((t+shift,key) for t,key in intro.edges if first<=t<free)
    w.panel.time=free+shift+400
    w.check('free composition',30,9,STEP)
    w.panel.play('press SEQ, tap A3, press HOME, hold SAVE, tap box 6 6',phrases)
    w.panel.play('press SAVE',phrases)
    w.panel.tap('OCTUP')
    w.panel.time+=350
    w.check('acknowledge finished composition',30,10,STEP)
    w.panel.tap('OCTUP')  # B was already saved. No second save or section overwrite.
    w.panel.time+=350
    w.check('judge the already saved song',30,11,STEP)
    w.panel.tap('OCTUP')
    w.panel.time+=750
    w.check('listen',30,13,STEP)
    w.panel.tap('OCTUP')
    w.panel.time+=750
    assert steps[-2]['Card'].startswith('_Cheat sheet') and steps[-1]['Card'].endswith('The FM-1 is yours now.')
    w.check('song export cheat sheet',30,len(steps)-1,STEP)
    w.panel.tap('OCTUP')
    w.check('the FM-1 is yours now',30,len(steps),STEP)
    w.panel.tap('OCTUP')
    w.check('lesson 30 complete',30,0,DONE)
    w.run(emulator,firmware,flash('screen-last-complete'),out,'last-complete',rows,True)
    check_completion_pixels(out/'last-complete.png')
    # Replay the same path once with the left answer. Record the right answer
    # independently so one exit cannot supply state to the other.
    from copy import deepcopy
    leave=deepcopy(w)
    leave.panel.tap('OCTDN')
    leave.panel.time+=1100
    leave.check('Replay waits before changing the song',30,1,STEP)
    leave.run(emulator,firmware,flash('replay'),out,'replay',rows)
    w.panel.tap('OCTUP')
    w.check('final lesson farewell',30,0,LAST_LESSON)
    w.panel.tap('OCTUP')
    w.panel.time+=1350
    w.check('farewell stays on screen',30,0,LAST_LESSON)
    w.panel.time+=950
    w.check('farewell returns to title',0,0,TITLE,0)
    w.start()
    w.check('overview remembers last lesson',30,0,OVERVIEW)
    last=flash('last')
    w.run(emulator,firmware,last,out,'last-continue',rows)
    w=Walk()
    w.open_list()
    w.check('last lesson after power cycle',30,0,CHOOSER)
    w.run(emulator,firmware,last,out,'last-reboot',rows)

    w=Walk()
    w.panel.tap('OCTDN')
    w.check('Just play from title',0,0,CLOSED,0)
    w.run(emulator,firmware,flash('title-exit'),out,'title-exit',rows)
    host_bounds(emulator,firmware,flash('host-seed'),out,rows,len(steps))
    host_completion(emulator,firmware,flash('host-done-seed'),out,rows)
    with (out/'navigation.tsv').open('w') as fp:
        table=csv.writer(fp,delimiter='\t',lineterminator='\n')
        table.writerow(('run','check','ms','mode','lesson','step','view'))
        table.writerows(rows)
    print(f'{len(rows)} chooser, reboot and host boundary assertions passed.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','seed','output'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    verify(a.emulator.resolve(),a.firmware.resolve(),a.seed.resolve(),a.output.resolve())

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Walk three full lessons over fm1-live's virtual USB, checking the public client and a real song backup."""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from PIL import Image

from five_step_emulator import DONE, HOST, LOCAL, STEP, WELCOME, save_screen
from course_scene_check import bounds
from course_walk import scratch_flash
from hello_host_emulator import GUIDE, STATE, Request, run
from hello_scene_check import host_renderer, rgb565
from hello_song_emulator import disk_song
from host_backup_emulator import Session, requests_for_reads
from tater_course4 import parse_course
from tater_hello_host import begin_hello
from tater_host import claim, from_u21, present, state, u21
from tater_song import BK_LIST, SECTIONS, list_objects
from usb_emulator import run_shot, sysex


DO, CHOICE, WAIT, HELP, READY, PUNCH_DEMO = 3, 4, 5, 8, 9, 10
WRONG_LANE, STUCK, MOVE_ON = 1, 3, 6
# The first number is a delay from presentation, never a wall-clock wait.
@dataclass(frozen=True)
class Check:
    delay: int
    phase: int
    label: str = ''
    notice: int | None = None


def tap(key, ms=500, hold=115):
    return [(ms, key),(ms+hold, key+'^')]


def effect(key):
    return tap('FX',420,800)+tap(key,690,410)


def next_card():
    return tap('OCTUP'), [Check(350,CHOICE),Check(930,READY)]


def lesson2(step):
    if step in (2,3,7,12,13,17,18):
        return next_card()
    if step in (1,14):
        return [],[Check(2200,READY)]
    if step == 4:
        return [(480,'e1:+1'),(840,'e1:+1'),(1270,'e1:+1')], [
            Check(1150,DO,'track 3'),Check(1640,READY,'track 4')]
    if step == 5:
        return tap('G3',440)+tap('F3',870),[Check(750,DO,'wrong audition key'),Check(1300,READY)]
    if step == 6:
        return tap('SEQ'),[Check(330,DO),Check(1150,READY)]
    if step == 8:
        return tap('G#3',400)+tap('F3',800)+tap('F#3',1330)+tap('F3',1780), [
            Check(1120,DO,'snare in box 1',WRONG_LANE),Check(1610,DO,'kick selected, no kick yet',0),
            Check(2240,READY,'kick and snare in box 1')]
    if step == 9:
        return tap('PLAY'),[Check(1120,WAIT,'transport started'),Check(6000,READY,'two bars elapsed')]
    if step == 10:
        return tap('C4',480)+tap('G4',805)+tap('D5',1350),[
            Check(1160,DO,'fourth kick missing'),Check(1750,READY,'four kicks')]
    if step == 11:
        return [],[Check(400,WAIT),Check(1650,READY)]
    if step == 15:
        return [],[Check(800,WAIT),Check(11500,READY,'four bars elapsed')]
    if step == 16:
        return tap('PLAY'),[Check(1050,READY)]
    raise ValueError(step)


def lesson18(step, named=False):
    if step in (2,5,11,13,16):
        return next_card()
    if step == 1: return [],[Check(2200,READY)]
    if step in (3,15): return tap('PLAY'),[Check(1000,READY)]
    if named and step == 6:
        # Do not release LOOP16. The next card must see the held key without
        # treating it as a new trigger or as the different LOW effect.
        return [(400,'FX'),(690,'A3')],[Check(600,DO),Check(1500,READY)]
    if named and step == 7:
        actions=[(400,'A3^'),(550,'FX^')]+tap('FX',800,2000)+tap('E4',1160,270)+tap('G4',1890,450)
        return actions,[Check(300,DO,'previous effect held'),Check(1570,DO,'fresh wrong effect'),
                        Check(2450,READY,'fresh LOW effect')]
    if step in (4,6,7,8,9):
        key={4:'E4',6:'A3',7:'G4',8:'F5',9:'D4'}[step]
        return effect(key),[Check(620,DO,'FX alone'),Check(1500,READY,'actual punch')]
    if step == 10:
        # No Do move. Let the authored hint appear, choose Keep trying, enter
        # help a second time, then explicitly choose Show me to leave it.
        checks=[
            Check(1000,DO),Check(26100,DO,'authored hint'),Check(71300,HELP,'stuck',STUCK),
            Check(72800,DO,'retry',0),Check(143200,HELP,'second help',STUCK)]
        if named: checks.append(Check(144420,PUNCH_DEMO,'CRUSH playing',0))
        return tap('OCTDN',72000)+tap('OCTUP',144000), checks+[Check(145200,READY,'show me')]
    if step == 12:
        return tap('FX',400,850)+tap('HOME',750),[Check(600,DO),Check(1760,READY)]
    if step == 14: return tap('FX'),[Check(1100,READY)]
    raise ValueError(step)


def lesson28(step):
    if step in (2,6,7,9,16,20): return next_card()
    if step in (1,15): return [],[Check(2200,READY)]
    if step in (3,19): return tap('PLAY'),[Check(1100,READY)]
    if step == 4:
        return [(500+i*320,'e2:+9') for i in range(10)], [Check(350,DO),Check(4600,READY)]
    if step in (5,14): return [],[Check(1600,READY)]
    if step == 8: return tap('SEQ'),[Check(1100,READY)]
    if step == 10:
        return [(400,'e3:+3'),(900,'e3:+1'),(1370,'e5:+2'),(2000,'e3:-1'),(2440,'e5:+2')], [
            Check(730,DO,'box 4 soft'),Check(1710,DO,'louder elsewhere'),Check(2240,DO,'box 4 still soft'),
            Check(2830,READY,'hat 4 hard')]
    if step in (11,12,13):
        return [(470,'e3:+4'),(1050,'e5:+2')],[Check(850,DO,'selected, still soft'),Check(1440,READY,f'hat {4*(step-9)} hard')]
    if step in (17,18):
        return tap('OCTDN' if step==17 else 'OCTUP',440,710)+tap('A3',730),[
            Check(655,DO),Check(1440,READY)]
    raise ValueError(step)


def backup_requests(objects):
    return [(1,b''),(BK_LIST,b''),*(r for obj in (1,0,*SECTIONS)
                                    for r in requests_for_reads(obj,objects[obj][0]))]


def verify(emulator, firmware, pack, seed, output, number):
    output.mkdir(parents=True)
    image=pack.read_bytes()
    all_lessons,_=parse_course(image)
    expected=range(1,len(all_lessons[number-1])+1)
    flash=output/'probe.bin'
    shutil.copyfile(seed,flash)
    session=Session(emulator,firmware,flash,output)
    listed,_,claimed=session.send('discovery',[(BK_LIST,b''),(GUIDE,claim('sloop-2.8.5')),(GUIDE,STATE)])
    mode,_,_,view,rev,_=state(claimed)
    assert (mode,view)==(HOST,WELCOME)
    captures=[]
    req=[Request(t,GUIDE,v) for t,v in ((2050,b'\0'),(2120,b'\x0a'),(2190,claim('sloop-2.8.5')),(2260,STATE))]
    now=2350
    for cmd,data in backup_requests(list_objects(lambda *_:listed)):
        req.append(Request(now,cmd,data)); now+=90
    panels=[]
    scenario={2:lesson2,18:lesson18,28:lesson28}[number]
    for step in expected:
        req.append(Request(now,GUIDE,STATE)); now+=70
        start=now
        req.append(Request(start,GUIDE,bytes([11])+u21(rev)+bytes((number,step))))
        req.append(Request(start+80,GUIDE,STATE))
        rev=rev%0x1fffff+1
        if number == 18:
            named=all_lessons[17][3].all('UNTIL')[0][1] == 42
            actions,checks=lesson18(step,named)
        else:
            actions,checks=scenario(step)
        panels.extend((start+d,key) for d,key in actions)
        for check in checks:
            at=start+check.delay
            req.append(Request(at,GUIDE,bytes([16])+u21(rev)))
            captures.append((step,at,rev,check))
        now=at+150
    req.append(Request(now,GUIDE,STATE)); now+=70
    req.append(Request(now,GUIDE,present(rev,number,0)))
    end=now+450
    extra=[(end-100,sysex(GUIDE,STATE))]
    # Independent stock SysEx 33 inspects actual per-lane hits and levels.
    probes=[]
    for step,at,_,check in captures:
        if number==2 and step==8 and check.label in ('snare in box 1','kick and snare in box 1'):
            probes.append((at+25,0,check.label))
        if number==28 and 10<=step<=13 and check.label:
            probes.append((at+25,4*(step-9)-1,check.label))
    extra.extend((at,sysex(33,(box,))) for at,box,_ in probes)
    punches=[(at+30,12 if check.phase==PUNCH_DEMO else 0)
             for step,at,_,check in captures if number==18 and step==10
             and check.label in ('CRUSH playing','show me')]
    extra.extend((at,sysex(77,(0,))) for at,_ in punches)
    shot=run(emulator,firmware,seed,output/'walk',req,sorted(panels),end,extra=extra)
    rows=[]
    for i,r in enumerate(req):
        stop=req[i+1].ms if i+1<len(req) else end-120
        replies=shot.replies(r.cmd,r.ms,stop)
        assert len(replies)==1,(number,r.ms,r.data,replies,shot.log)
        rows.append((r.cmd,r.data,replies[0],r.ms))
    transcript=iter(rows)
    def exchange(cmd,data):
        wanted,body,reply,ms=next(transcript)
        assert (cmd,data)==(wanted,body),(number,ms,data,body)
        return reply
    client=begin_hello(lambda d:exchange(GUIDE,d),exchange,image,output/'backups',number)
    original,order=disk_song(seed)
    saved=json.loads(client.backup.read_text())
    assert original=={o['id']:base64.b64decode(o['data']) for o in saved['objects']}
    assert order==base64.b64decode(saved['order'])
    with (output/'checks.tsv').open('w') as f:
        print('step\temulated_ms\tphase\tnotice\tobservation',file=f)
        for step,at,revision,check in captures:
            reply,=shot.replies(GUIDE,at,at+45)
            assert (reply[:2],len(reply))==(bytes((16,0)),11),(step,at,reply,shot.log)
            armed,phase,dest,echo,action,notice=reply[5:11]
            print(step,at,phase,notice,check.label,sep='\t',file=f,flush=True)
            assert (from_u21(reply[2:5]),armed,phase)==(revision,1,check.phase),(number,step,check,reply,shot.log)
            assert check.notice is None or notice==check.notice,(number,step,check,reply,shot.log)
            assert client.step==step
            done=client.poll()
            assert (client.step!=step)==(phase==READY) and done==(phase==READY and step==expected[-1])
    assert next(transcript,None) is None
    for at,effect in punches:
        data,=shot.replies(77,at,at+40)
        assert data[1] & 1 and data[13]==effect,(at,effect,data,shot.log)
    for at,box,label in probes:
        data,=shot.replies(33,at,at+45)
        assert data[0]==box
        if number==2:
            assert data[1] & 5 == (4 if label=='snare in box 1' else 5),(label,data)
        if number==28:
            # ED_DRUM_STEP: 16 on bits in 3 MIDI bytes, 32 level bits in 5.
            level_bits=sum(v << (7*i) for i,v in enumerate(data[4:9]))
            assert data[1] & (1<<4),(box,data)
            assert (level_bits >> 8) & 3 == (3 if label.endswith(' hard') else 2),(box,label,data)
    final,=shot.replies(GUIDE,end-100,end)
    assert state(final)[:4]==(HOST,number,0,DONE)
    save_screen(shot,output/'complete.png')
    print(f'Lesson {number}, {len(expected)} steps, {len(captures)} phase checks, matching song backup.',flush=True)


def local_punch_demo(emulator,firmware,pack,seed,output):
    """Ask the local player to show the first punch. Only inspect over USB."""
    output.mkdir(parents=True)
    flash=output/'flash.bin'
    scratch_flash(seed,pack,18,flash)
    panels=(tap('OCTUP',2100)+tap('OCTUP',2600)+tap('OCTUP',3350)+tap('OCTUP',5600)+tap('PLAY',6900)
            +tap('OCTUP',80000)+tap('OCTUP',81800)+tap('OCTUP',131000))
    observations=[(5400,2,0),(6700,3,0),(7400,4,0),(79000,4,0),
                  (80400,4,7),(81200,5,0),(130000,6,0),(131250,6,3)]
    scripted=','.join(f'{ms}:{key}' for ms,key in panels)
    # Stop a separate deterministic run while the authored hint is visible.
    hint_flash=output/'hint-flash.bin'
    shutil.copyfile(flash,hint_flash)
    hint_shot=run_shot(emulator,firmware,output/'hint',duration=38000,flash=hint_flash,
                       keys=','.join(f'{ms}:{key}' for ms,key in panels if ms<38000))
    screen=output/'hint.png'
    save_screen(hint_shot,screen)
    lessons,_=parse_course(pack.read_bytes())
    scene,=lessons[17][3].all('HINT')
    region=bounds(scene)
    assert region[3]-region[1]<240
    with TemporaryDirectory() as tmp, Image.open(screen) as image:
        raw=host_renderer(Path(tmp))(scene,encoder=0)
        reference=Image.frombytes('RGB',(240,240),raw,'raw','BGR;16')
        assert rgb565(image.crop(region))==rgb565(reference.crop(region)),screen
    usb=[(at,sysex(GUIDE,STATE)) for at,_,_ in observations]
    usb.extend((at+40,sysex(77,(0,))) for at,_,_ in observations)
    # Taking over from a different guide mode tears down the local player
    # before the 650 ms deadline. The request must already be released then.
    usb.extend([(131360,sysex(GUIDE,claim('sloop-2.8.5'))),(131430,sysex(GUIDE,STATE)),(131490,sysex(77,(0,)))])
    shot=run_shot(emulator,firmware,output/'walk',duration=131650,flash=flash,usb=usb,
                  keys=scripted)
    with (output/'checks.tsv').open('w') as out:
        print('time_ms\tstep\tnative_punch_plus_one',file=out)
        for at,step,punch in observations:
            reply,=shot.replies(GUIDE,at,at+40)
            live,=shot.replies(77,at+40,at+85)
            assert state(reply)[:4]==(LOCAL,18,step,STEP),(at,state(reply),shot.log)
            assert live[13]==punch and (step<4 or live[1]&1),(at,punch,live,shot.log)
            print(at,step,live[13],sep='\t',file=out)
        welcome,=shot.replies(GUIDE,131430,131485)
        stopped,=shot.replies(77,131490,131550)
        assert state(welcome)[:4]==(HOST,0,0,WELCOME) and stopped[13]==0,(welcome,stopped,shot.log)
        print(131490,'host welcome',stopped[13],sep='\t',file=out)
    print('Lesson 18 local Show me released STOP on time and LOOP16 when the guide closed.',flush=True)


def host_help_fallback(emulator,firmware,output):
    """A mixed clause must never stop playback as a partial repair."""
    output.mkdir(parents=True)
    from hello_emulator import seeded
    from house_one import encode_song
    from tater_course4 import course_image
    fixture=Path(__file__).resolve().parents[1]/'fixtures/01-help-fallback.md'
    pack=output/'help.tater'
    pack.write_bytes(course_image([fixture],encode_song()))
    flash=seeded(emulator,firmware,pack,output/'seed')
    session=Session(emulator,firmware,flash,output)
    _,claimed=session.send('discovery',[(GUIDE,claim('sloop-2.8.5')),(GUIDE,STATE)])
    mode,_,_,view,rev,_=state(claimed)
    assert (mode,view)==(HOST,WELCOME)
    # With no recorded order, repairing STOP alone would silently interrupt the
    # learner. The second step asks only for STOP, which Show me can perform.
    checkpoints=[(4800,rev+1,DO,0,1),(75200,rev+1,HELP,MOVE_ON,1),
                 (76700,rev+1,READY,0,1),(124500,rev+2,HELP,STUCK,1),
                 (126000,rev+2,READY,0,0)]
    usb=[(2100,sysex(GUIDE,claim('sloop-2.8.5'))),
         (3200,sysex(GUIDE,bytes([11])+u21(rev)+bytes([1,1]))),
         (77100,sysex(GUIDE,bytes([11])+u21(rev+1)+bytes([1,2])))]
    for at,revision,_,_,_ in checkpoints:
        usb.extend(((at,sysex(GUIDE,bytes([16])+u21(revision))),(at+60,sysex(77,(0,)))))
    panels=tap('PLAY',2600)+tap('OCTUP',75800)+tap('OCTUP',125000)
    shot=run_shot(emulator,firmware,output/'walk',duration=126260,flash=flash,usb=usb,
                  keys=','.join(f'{ms}:{key}' for ms,key in panels))
    with (output/'checks.tsv').open('w') as out:
        print('time_ms\tphase\tnotice\ttransport_playing',file=out)
        for at,revision,phase,notice,playing in checkpoints:
            reply,=shot.replies(GUIDE,at,at+55)
            live,=shot.replies(77,at+60,at+130)
            assert reply[:5]==bytes([16,0])+u21(revision) and reply[5:7]==bytes([1,phase])
            assert reply[10]==notice and live[1]&1==playing,(at,reply,live,shot.log)
            print(at,phase,notice,playing,sep='\t',file=out)
    print('Compound Move on left the song playing. The supported Show me stopped it.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','output'): parser.add_argument(name,type=Path)
    parser.add_argument('--lessons',nargs='+',type=int,choices=(2,18,28),default=(2,18,28))
    parser.add_argument('--local-punch',action='store_true',help='also check local timed Show me and progression')
    parser.add_argument('--help-fallback',action='store_true',help='exercise Move on and native Show me with live transport')
    a=parser.parse_args()
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs=[pool.submit(verify,a.emulator,a.firmware,a.pack,a.seed,a.output/str(n),n) for n in a.lessons]
        if a.local_punch: jobs.append(pool.submit(local_punch_demo,a.emulator,a.firmware,a.pack,a.seed,a.output/'local-18'))
        if a.help_fallback: jobs.append(pool.submit(host_help_fallback,a.emulator,a.firmware,a.output/'help-fallback'))
        for job in jobs: job.result()

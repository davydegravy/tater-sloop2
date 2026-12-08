#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run lesson 2 with the public computer client and inspect real FM-1 pixels, keys and USB replies."""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw
from five_step_emulator import DONE, HOST, STEP, WELCOME, save_screen, state_at
from hello_host_emulator import GUIDE, STATE, Request, run
from hello_song_emulator import disk_song
from host_backup_emulator import Session, requests_for_reads
from note_dial_emulator import note_display, pitch_display, pitches_at, write_step
from tater_course2 import parse_course
from tater_hello_host import begin_hello, dial_observation
from tater_host import claim, present, state, u21
from tater_scene import FIRST_DIAL, RECT, TOP_STRIP
from tater_song import BK_LIST, SECTIONS, list_objects
from usb_emulator import sysex


@dataclass
class Poll:
    step: int
    at: int
    label: str
    observed: tuple | None
    advance: bool


def challenge(step, auto):
    """(delay, panel input) and (delay, label, expected observed state) for each gate."""
    if step == 1:
        return [], [(2200, 'setup', None)]
    if step == 2:
        return [(700,'SEQ')], [(400,'tracks',(0,127,0)), (1050,'notes',(1,1,0))]
    if step == 3:
        return [(700,'A3')], [(360,'empty-box1',(1,1,0)), (1050,'wrote-box1',(1,1+auto,1))]
    if step == 4:
        # A3 writes MIDI 33 at SLOOP's initial bass octave. Test a real write in
        # the wrong column, then turn left until the active note can be entered.
        actions = [] if auto else [(1350,'e2:+1')]
        actions += [(1700,'e2:+1'),(3000,'e2:+1'),(4400,'e2:+1'),(5800,'A3')]
        if auto:
            actions.append((6670,'e2:-1'))
        actions += [(7050,'e2:-1'),(8500,'A3')]
        return actions, [
            (370,'start',(1,1+auto,1)), (2180,'approach',(1,3,1)),
            (3400,'target-empty',(1,4,1)), (4810,'overshoot',(1,5,1)),
            (6200,'wrote-box5',(1,5+auto,17)), (7500,'return',(1,4,17)),
            (9120,'wrote-box4',(1,4+auto,25)),
        ]
    actions = [(480,'e2:-1')] if auto else []
    actions += [(930,'e2:-1'),(1600,'e2:-1')]
    return actions, [(290,'numeric-start',(1,4+auto,25)), (1260,'numeric-near',(1,3,25)),
                     (1970,'numeric-empty-box2',(1,2,25))]


def timeline(rev, inventory, auto):
    requests = [Request(t, GUIDE, data) for t,data in
                ((2080,b'\0'),(2140,b'\x0a'),(2200,claim('sloop-2.8.5')),(2270,STATE))]
    now = 2340
    stock = [(1,b''),(BK_LIST,b'')]
    for obj in (1,0,*SECTIONS):
        stock.extend(requests_for_reads(obj, inventory[obj][0]))
    for cmd,data in stock:
        requests.append(Request(now,cmd,data))
        now += 90
    now += 120
    starts, panels, polls = {}, [], []
    for step in range(1,6):
        start = now+60
        starts[step] = start
        requests.extend([Request(now,GUIDE,STATE),
                         Request(start,GUIDE,b'\x0b'+u21(rev)+bytes((2,step))),
                         Request(start+75,GUIDE,STATE)])
        rev = (rev+1) & 0x1fffff or 1
        cursor = now
        actions, checks = challenge(step,auto)
        for delay, action in actions:
            panels.append((start+delay,action))
            if not action.startswith('e'):
                panels.append((start+delay+100,action+'^'))
        for i,(delay,label,observed) in enumerate(checks):
            at = start+delay
            requests.extend([Request(at,GUIDE,b'',cursor), Request(at+45,GUIDE,b'\x0c'+u21(rev))])
            if observed is not None:
                requests.append(Request(at+90,GUIDE,b'\x0f'+u21(rev)))
            cursor = at
            polls.append(Poll(step,at,label,observed,i==len(checks)-1))
        now = at+170
    requests.extend((Request(now,GUIDE,STATE), Request(now+60,GUIDE,present(rev,2,0))))
    return requests, panels, polls, starts, now+200


def frame_bounds(scene):
    pos = 2 if scene[0] == TOP_STRIP else 1
    while pos < len(scene):
        tag = scene[pos]
        if tag >= FIRST_DIAL:
            return tuple(scene[pos+1:pos+5])
        pos += 5 if tag >= RECT else 3 + (tag & 63)
    raise ValueError('missing knob frame')


def capture_feedback(emulator, firmware, seed, output, evidence, arm, scene, schedule):
    requests, panels, cursors, start = schedule
    # Each plateau lasts >1 second. Sample both pulse phases of the active guide lamp
    # and read the inked columns between the left and right borders.
    samples = [('start',100,55),('approach',1830,55),('target-empty',3130,55),
               ('target-dark',3130,375),('overshoot',4530,55),('return',7180,55)]
    x,y,w,_ = frame_bounds(scene)
    def capture(sample):
        label,offset,phase = sample
        first = start+offset
        ms = first+(phase-first)%500
        shot = run(emulator,firmware,seed,output/('screen-'+label),requests,panels,ms,cursors)
        png = output/(label+'.png')
        save_screen(shot,png)
        with Image.open(png) as screen:
            # One scanline above the text. The rounded corner pixels are antialiased.
            pixels = tuple(screen.getpixel((i,y+2)) for i in range(x+1,x+w-1))
            paper, ink = screen.getpixel((x-1,y+3)), screen.getpixel((x,y+3))
            assert paper != ink
            def distance(a,b):
                return sum(abs(left-right) for left,right in zip(a,b))
            columns = tuple(distance(pixel,ink)<distance(pixel,paper) for pixel in pixels)
            other_keys = {i for i,duty in shot.leds.items() if i>=14 and i!=18 and duty}
            assert not other_keys, (arm,label,other_keys)
            return label, columns, note_display(screen), shot.leds.get(18,0), screen.copy()
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(capture,samples))
    rows = []
    sheet = Image.new('RGB',(3*240,2*(240+20)),(245,245,245))
    captions = ImageDraw.Draw(sheet)
    for i,(label,flags,digit,light,screen) in enumerate(results):
        count = sum(flags)
        expected_digit = {'start':1+(arm=='on'),'approach':3,'target-empty':4,'target-dark':4,
                          'overshoot':5,'return':4}[label]
        assert digit==expected_digit, (arm,label,digit,expected_digit)
        if label == 'start':
            assert count==0
        elif label == 'approach':
            assert 0<count<len(flags) and flags==tuple(j<count for j in range(len(flags))), (label,flags)
        elif label == 'overshoot':
            assert 0<count<len(flags) and flags==tuple(j>=len(flags)-count for j in range(len(flags))), (label,flags)
        else:
            assert all(flags), (arm,label,count,len(flags))
        bright = label in ('target-empty','return')
        assert (light>=0.075 if bright else light==0), (arm,label,light)
        col,row = i%3*240, i//3*260
        sheet.paste(screen,(col,row+20))
        captions.text((col+4,row+3),f'{label}   NOTE {digit}',fill=(15,15,15))
        filled = [index+1 for index,active in enumerate(flags) if active]
        rows.append((label,digit,count,len(flags),min(filled,default=''),max(filled,default=''),round(light,3)))
    sheet.save(evidence/f'host-{arm}-frames.png')
    with (evidence/f'host-{arm}-frames.tsv').open('w') as f:
        print('capture\tstock_NOTE\tfilled_columns\tinterior_columns\tfirst_inked_column\tlast_inked_column\tKEY3_LED_duty',file=f)
        for row in rows:
            print(*row,sep='\t',file=f)


def replay_client(shot, requests, cursors, end, image, backup_dir):
    rows = []
    for i,r in enumerate(requests):
        stop = requests[i+1].ms if i+1<len(requests) else end
        reply = shot.replies(r.cmd,r.ms,stop)
        assert len(reply)==1,(r,reply,shot.log)
        rows.append((r.cmd,r.wire(cursors)[5:-1],reply[0],r.ms))
    replay = iter(rows)
    def exchange(cmd,data):
        actual,payload,reply,ms = next(replay)
        assert (cmd,data)==(actual,payload),(ms,(cmd,data),(actual,payload))
        return reply
    client = begin_hello(lambda data:exchange(GUIDE,data),exchange,image,backup_dir,number=2)
    return client, replay, rows


def chord_probe(emulator, firmware, seed, output, evidence, arm, image, scene, schedule):
    requests,panels,cursors,starts,polls = schedule
    start = starts[4]
    approach = next(p.at for p in polls if p.label=='approach')
    before = [r for r in requests if r.ms<=approach+90]
    revision = before[-1].data[1:]
    assert len(revision)==3 and before[-1].data[0]==15
    chord = (start+420,write_step(3,(60,64)))
    first_end = start+2370
    first = run(emulator,firmware,seed,output/'chord-C4',before,panels,first_end,cursors,
                [chord,(first_end-60,sysex(30,(0,2)))])
    first_reply = first.replies(GUIDE,approach,approach+40)[0]
    assert first_reply[:2] == bytes([13,0])
    second_poll = start+2680
    after = before+[Request(second_poll,GUIDE,b'\x0d'+first_reply[2:5]),
                    Request(second_poll+45,GUIDE,b'\x0c'+revision),
                    Request(second_poll+90,GUIDE,b'\x0f'+revision)]
    second_end = start+2910
    turned = sorted([*panels,(start+2500,'e2:+1')])
    second = run(emulator,firmware,seed,output/'chord-E4',after,turned,second_end,cursors,
                 [chord,(second_end-60,sysex(30,(0,2)))])
    client,replay,_ = replay_client(second,after,cursors,second_end,image,output/'chord-backup')
    for poll in polls:
        assert client.step==poll.step
        client.poll()
        if poll.at==approach:
            break
    assert client.step==4
    assert not client.poll() and client.step==4 and next(replay,None) is None
    strips = []
    with (evidence/f'host-{arm}-chord.tsv').open('w') as f:
        print('physical_detents_within_box\tstock_NOTE\tstock_PITCH\tguide_reply_hex\tstock_box3_pitches\tcomputer_step',file=f)
        for detents,(shot,time,end,pitch) in enumerate(((first,approach,first_end,'C4'),
                                                       (second,second_poll,second_end,'E4'))):
            png = output/f'chord-{pitch}.png'
            save_screen(shot,png)
            with Image.open(png) as lcd:
                assert (note_display(lcd),pitch_display(lcd))==(3,pitch), (arm,pitch,png)
                strips.append(lcd.crop((0,0,240,scene[1])).tobytes())
            raw = shot.replies(GUIDE,time+90,time+130)[0]
            assert dial_observation(raw,client.revision)==(1,3,5)
            assert pitches_at(shot,end-60,3)==(60,64)
            assert shot.leds.get(18,0)==0
            print(detents,3,pitch,raw.hex(),'60,64',client.step,sep='\t',file=f)
    assert strips[0]==strips[1], 'Turning between pitches of box 3 changed the teaching strip'
    print(f'{arm}: turning between C4/E4 left NOTE 3, the entire teaching strip, the hold at step 4 and KEY3 lamp unchanged.')


def verify(emulator, firmware, pack, seed, output, evidence, arm, chord_only=False):
    output.mkdir(parents=True)
    evidence.mkdir(parents=True,exist_ok=True)
    image = pack.read_bytes()
    lessons,_ = parse_course(image)
    assert [len(lesson) for lesson in lessons]==[23,5]
    flash = output/'probe.bin'
    shutil.copyfile(seed,flash)
    session = Session(emulator,firmware,flash,output)
    listed,_,current = session.send('probe',[(BK_LIST,b''),(GUIDE,claim('sloop-2.8.5')),(GUIDE,STATE)])
    mode,_,_,view,rev,_ = state(current)
    assert (mode,view)==(HOST,WELCOME)
    requests,panels,polls,starts,end = timeline(rev,list_objects(lambda *_:listed),arm=='on')
    scout = run(emulator,firmware,seed,output/'cursors',requests,panels,end)
    cursors = {r.cursor_source:state_at(scout,r.cursor_source).cursor for r in requests if r.cursor_source>=0}
    if chord_only:
        chord_probe(emulator,firmware,seed,output,evidence,arm,image,lessons[1][3][1],
                    (requests,panels,cursors,starts,polls))
        return
    boxes = (1,2,4,5)
    stock_times = [(end+60+i*70,box) for i,box in enumerate(boxes)]
    extra = [(end,sysex(GUIDE,STATE))] + [(t,sysex(30,(0,box-1))) for t,box in stock_times]
    shot = run(emulator,firmware,seed,output/'session',requests,panels,end+490,cursors,extra)
    assert state_at(shot,end).view==DONE
    for step,start in starts.items():
        actual = state_at(shot,start+75)
        assert (actual.mode,actual.lesson,actual.step,actual.view)==(HOST,2,step,STEP), actual
    pitches = {box:pitches_at(shot,t,box) for t,box in stock_times}
    assert pitches=={1:(33,),2:(),4:(33,),5:(33,)}, pitches
    with (evidence/f'host-{arm}-stock.tsv').open('w') as f:
        print('emulator_ms\tstock_editor_cmd\tbass_box\tattack_notes_MIDI\treply_hex',file=f)
        for t,box in stock_times:
            reply = shot.replies(30,t,t+15)[0]
            print(t,30,box,','.join(map(str,pitches[box])),reply.hex(),sep='\t',file=f)

    client,replay,rows = replay_client(shot,requests,cursors,end,image,output/'backups')
    saved = json.loads(client.backup.read_text())
    objects,order = disk_song(seed)
    assert {o['id']:base64.b64decode(o['data']) for o in saved['objects']}==objects
    assert base64.b64decode(saved['order'])==order
    with (evidence/f'host-{arm}-gates.tsv').open('w') as f:
        print('step\temulator_ms\tcheckpoint\tNOTES_page\tNOTE\toccupied_boxes_mask\tcomputer_advanced',file=f)
        for p in polls:
            assert client.step==p.step,(p,client.step)
            if p.observed is not None:
                reply = shot.replies(GUIDE,p.at+90,p.at+125)[0]
                actual = dial_observation(reply,client.revision)
                assert actual==p.observed,(p,actual)
            done = client.poll()
            expected = ((p.step+1)%6 if p.advance else p.step)
            assert client.step==expected and done==(expected==0),(p,client.step,done)
            print(p.step,p.at,p.label,*(p.observed or ('','','')),int(p.advance),sep='\t',file=f)
    assert next(replay,None) is None
    # Command 78 carries the public interface exercised by the host; keep stock
    # backup chunks out of the published transcript, since they contain a user song.
    with (evidence/f'host-{arm}-guide.tsv').open('w') as f:
        print('emulator_ms\tcommand78_request_hex\tcommand78_reply_hex',file=f)
        for cmd,packet,reply,ms in rows:
            if cmd==GUIDE:
                print(ms,packet.hex(),reply.hex(),sep='\t',file=f)
    capture_feedback(emulator,firmware,seed,output,evidence,arm,lessons[1][3][1],
                     (requests,panels,cursors,starts[4]))
    print(f'{arm}: {len(rows)} requests matched; stock bass boxes {pitches}; course SHA256 {hashlib.sha256(image).hexdigest()}')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','seed','output','evidence'):
        p.add_argument(name,type=Path)
    p.add_argument('arm',choices=('on','off'))
    p.add_argument('--chord-only',action='store_true',help='run the two-pitch detent probe in its own fresh emulator')
    verify(**vars(p.parse_args()))

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Walk a contributor's example through the local and computer-led players on virtual flash."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image

from credits_check import FIX, ROOT
from five_step_emulator import guide, save_screen, state_at
from hello_emulator import seeded
from hello_scene_check import host_renderer, rgb565
from tater_course4 import parse_course
from tater_hello_host import HelloLesson
from tater_host import claim, present, u21
from usb_emulator import run_shot, sysex


def verify(emulator, firmware, output):
    output.mkdir(parents=True)
    pack = output/'example.tater'
    subprocess.run([sys.executable,'-B',ROOT/'port/pack_course.py','--credits',FIX/'example.credits.json',
                    pack,FIX/'01-example.md'], check=True)
    seed = seeded(emulator,firmware,pack,output/'seed')
    image = pack.read_bytes()
    program, = parse_course(image)[0]
    render = host_renderer(output)

    def run(name,duration,usb,keys):
        flash = output/(name+'.bin')
        shutil.copyfile(seed,flash)
        return run_shot(emulator,firmware,output/name,flash=flash,duration=duration,
                        keys=keys,usb=usb,timed_lcd=True)

    def compare(shot,name,at,step):
        path = output/(name+'.png')
        save_screen(shot,path)
        state = state_at(shot,at)
        assert (state.view,state.lesson,state.step) == (3,1,step), (name,state)
        with Image.open(path) as im:
            assert rgb565(im) == render(program[step-1].all('TEXT')[0]), name

    # Each tap goes through the simulated FM-1 panel. The first authored choice
    # jumps to itself, and a fresh physical key press is still needed afterward.
    keys = [(2400,'OCTUP'), (3070,'OCTUP'), (3740,'OCTUP'), (4410,'OCTDN'),
            (5080,'OCTUP'), (5750,'F3'), (6420,'OCTUP'), (7090,'OCTUP'), (7760,'OCTUP')]
    def local(name,duration,stops,extra=()):
        actions = [(t,k) for t,k in [*keys,*extra] if t < duration]
        edges = ','.join(f'{t}:{k},{t+100}:{k}^' for t,k in actions)
        shot = run(name,duration,[(t,guide(1)) for t,_ in stops],edges)
        for t, expected in stops:
            state = state_at(shot,t)
            assert (state.mode,state.lesson,state.step,state.view) == expected, (name,t,state,expected)
        return shot
    stops = [(2780,(1,1,0,7)), (3450,(1,1,0,8)), (4120,(1,1,1,3)),
             (4790,(1,1,1,3)), (5460,(1,1,2,3)), (6130,(1,1,3,3)), (6800,(1,1,4,3))]
    compare(local('local-author',6910,stops),'local-author',6800,4)
    stops.append((7470,(1,1,5,3)))
    compare(local('local-video',7580,stops),'local-video',7470,5)
    stops.append((8140,(1,1,0,4)))
    local('local-replay',8930,stops+[(8810,(1,1,1,3))],[(8430,'OCTDN')])
    local('local-farewell',8930,stops+[(8810,(1,1,0,9))],[(8430,'OCTUP')])

    # Run the actual computer-led client against the FM-1's timestamped replies.
    # The runner uses a pre-recorded USB and key schedule; replay asserts every
    # request byte and destination, including the last physical OCT+ on credits.
    connect = claim('sloop-2.8.5')
    baseline = run('handshake',2950,[(2200,sysex(78,connect)),(2650,guide(1))],'')
    rev = state_at(baseline,2650).revision
    schedule, edges, points = [], [], {}
    def req(t,p):
        schedule.append((t,bytes(p)))
    def state(t):
        req(t,b'\1')
    for t,p in ((2000,b'\0'), (2100,b'\12'), (2200,connect)):
        req(t,p)
    state(2500)
    t = 2650
    def show(t,n,revision):
        state(t)
        if n > len(program):
            req(t+80,present(revision,1,0))
            return
        req(t+80,bytes([11])+u21(revision)+bytes((1,n)))
        state(t+180)
    show(t,1,rev)
    for key,step in [('OCTDN',1),('OCTUP',2),('F3',3),('OCTUP',4),('OCTUP',5),('OCTUP',6)]:
        rev += 1
        t += 910
        edges.append((t-460,key))
        req(t,bytes([16])+u21(rev))
        show(t+100,step,rev)
        if step in (4,5):
            points[step] = t+280
    def host(name,end,extra=()):
        messages = [(ms,sysex(78,p)) for ms,p in schedule if ms < end]
        keys = ','.join(f'{ms}:{k},{ms+100}:{k}^' for ms,k in edges if ms < end)
        return run(name,end,[*messages,*extra],keys)
    for step, at in points.items():
        title = 'host-author' if step==4 else 'host-video'
        # Do not include the next button-down in the screen capture.
        compare(host(title,at+160),title,at,step)
    end = t+600
    shot = host('host-finish',end,[(end-100,guide(1))])
    state = state_at(shot,end-100)
    assert (state.mode,state.view,state.step) == (2,4,0), state
    # Stock flash writes can delay a USB reply. Read until the next request.
    packets = iter(zip(schedule, [ms for ms,_ in schedule[1:]]+[end-100]))
    def exchange(p):
        (ms, expected), following = next(packets)
        assert bytes(p) == expected, (ms,p,expected)
        reply, = shot.replies(78,ms,following)
        return reply
    host_course = HelloLesson(exchange,image,before_setup=lambda: None)
    for target in [1,2,3,4,5,0]:
        assert host_course.poll() == (target==0) and host_course.step==target
    assert next(packets,None) is None
    print('Local and computer-led credit screens matched the renderer at every pixel. '
          'The branch, cheat sheet, replay, completion and course farewell remained reachable.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('emulator','firmware','output'):
        parser.add_argument(arg,type=Path)
    verify(**vars(parser.parse_args()))

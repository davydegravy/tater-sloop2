#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Read the individual LED scan duties on a virtual FM-1 with the installed lesson pack."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil

from course_walk import FIT, lesson_source, plan, scratch_flash, verify_seed_firmware
from five_step_emulator import guide, state_at
from host_backup_emulator import Session, requests_for_reads
from tater_song import BK_LIST, list_objects, read_object, write_object
from usb_emulator import run_shot

# SLOOP scans 14 function buttons (0–13) and 27 piano keys (14–40).
# At the runner's three-decimal resolution, native HIGH reads 0.002.
BUTTONS, KEYS = set(range(14)), set(range(14,41))
HIGH = 0.002


def saved_lights(session, level, keys):
    listing, = session.send('get-list', [(BK_LIST,b'')])
    desc = list_objects(lambda *_: listing)[1]
    reads = list(requests_for_reads(1, desc[0]))
    replies = session.send('get-settings', [(BK_LIST,b''), *reads])[1:]
    raw = bytearray(read_object(lambda c,a: dict(zip(reads,replies))[(c,a)], 1, desc))
    assert len(raw) == 88
    raw[-4] = level | keys << 4  # persist_t.lights, last little-endian word.
    reqs = []
    def collect(c,a):
        reqs.append((c,a))
        return a[:2] + b'\0'
    write_object(collect, 1, raw)
    replies = session.send('set-settings', reqs, settle=1000)
    write_object(lambda c,a: dict(zip(reqs,replies))[(c,a)], 1, raw)


def verify(emulator, firmware, pack, seed, out):
    verify_seed_firmware(firmware, seed)
    out.mkdir(parents=True)
    schedule = plan(1, *lesson_source(FIT/'lessons/01-hello.md'), True, {})
    def snapshot(label, ms, edges=(), flash=None):
        if flash is not None:
            scratch = out/(label+'.bin')
            shutil.copyfile(flash, scratch)
            flash = scratch
        shot = run_shot(emulator,firmware,out/label,duration=ms,flash=flash,
                        keys=','.join(f'{t}:{edge}' for t,edge in edges if t<ms),
                        usb=[(ms-100,guide(1))],timed_lcd=True)
        return state_at(shot,ms-100), shot.leds

    exit_keys = [(2200,'OCTDN'), (2300,'OCTDN^')]
    def check_setting(label,level,keys):
        flash = out/(label+'.bin')
        scratch_flash(seed,pack,1,flash)
        saved_lights(Session(emulator,firmware,flash,out/label), level, keys)
        title, leds = snapshot(label+'-title', 5300, flash=flash)
        assert title.view == 1 and all(leds[k]==HIGH for k in BUTTONS), (label,title,leds)
        assert (leds.keys() & KEYS) == (KEYS if keys else set()), (label,leds)
        if keys: assert all(leds[k]==HIGH for k in KEYS), (label,leds)
        plain, leds = snapshot(label+'-just-play', 5300, exit_keys, flash)
        assert plain.view == 0, (label,plain)
        # HOME stays a native foreground indicator. Other buttons are at the
        # actual selected setting after a restart and dismissal of TATER.
        assert leds.get(8,0)>0.07, (label,leds)
        assert (leds.keys() & BUTTONS) == (BUTTONS if level else {8}), (label,leds)
        # LOW can round to either 0.000 or 0.001 in this 40 ms window.
        expected = [{0}, {0,0.001}, {0.001}, {HIGH}][level]
        assert all(leds.get(k,0) in expected for k in BUTTONS-{8}), (label,leds)
        assert (leds.keys() & KEYS) == (KEYS if keys else set()), (label,leds)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(check_setting,*s) for s in
                [('off',0,0),('low',1,0),('high',3,0),('mid-all-keys',2,3)]]
        for job in jobs: job.result()

    # Read a cold power-up after 60 seconds without opening the lesson chooser.
    title, leds = snapshot('idle-title',60300)
    assert title.view==1 and set(leds)==BUTTONS and all(v==HIGH for v in leds.values()), leds
    plain, leds = snapshot('fresh-just-play',5300,exit_keys)
    assert plain.view==0 and BUTTONS <= leds.keys() and all(leds[k]>=HIGH for k in BUTTONS), leds

    # Leave the button or key unpressed long enough to capture both phases of the same prompt.
    base = out/'lesson-1.bin'
    scratch_flash(seed,pack,1,base)
    def prompt(step,target,strip):
        t = next(t for t,n,_,_ in schedule.checks if n==step)
        edges = [(ms,k) for ms,k in schedule.edges if ms<t]
        start = (t//500+2)*500
        samples = []
        for delta in (59,300):
            st,ls = snapshot(f'step-{step}-{delta}',start+delta,edges,base)
            assert (st.lesson,st.step,st.view)==(1,step,3), (step,st)
            assert all(ls.get(k,0)>=HIGH for k in BUTTONS), (step,ls)
            if not strip:
                assert all(ls[k]==HIGH for k in BUTTONS-{target}), (step,ls)
            samples.append(ls.get(target,0))
        assert samples[0]>0.05 and samples[1]==(HIGH if target in BUTTONS else 0), (step,samples)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(prompt,2,1,False), pool.submit(prompt,4,21,False),
                pool.submit(prompt,12,12,True)]
        for job in jobs: job.result()
    done, leds=snapshot('completed',(schedule.duration//500+1)*500+300,schedule.edges,base)
    assert (done.lesson,done.view)==(1,4) and all(leds[k]==HIGH for k in BUTTONS), (done,leds)
    print('All 14 labels at native HIGH on the idle title, cards, strip and completion. '
          'Button and note cues pulsed. Just play used HIGH on a fresh device and respected '
          'saved OFF, LOW, MID, HIGH and keyboard lighting.')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','course','seed','output'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    verify(args.emulator,args.firmware,args.course,args.seed,args.output)

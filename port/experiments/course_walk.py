#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Play authored lessons using the FM-1 emulator's physical panel and inspect the guide over USB.

The published fm1-live accepts its whole input schedule before boot. Keep a separate
flash image per replay, read the actual step before every action, and report the
first divergence, including the raw USB and panel trace. No course-control or
stock-editor writes are sent during a lesson. Inputs are on the virtual FM-1 only.
"""
import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
import struct
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

from five_step_emulator import DONE, LOCAL, STEP, guide
from hello_emulator import seeded
from stock_usb_emulator import SAMPLE_BASES, SAMPLE_DATA
from usb_emulator import FL_HEADER, run_shot, u21

FIT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(FIT / 'tools'), str(FIT / 'firmware/tools')]
from fm1pkg_make import FLASH_SIZE
from tater_host import state as guide_state

from sloop_course_words import keys_of, parse_do
from tater_author import Lesson

# fm1-live calls the key printed SEL "SCL". The remaining button labels and
# signed encoder IDs use the stock FM-1 matrix order.
PANEL_BUTTONS = 'OCTDN OCTUP FX SCL ENV LFO EDIT GLO HOME SAVE ARP SEQ PLAY REC'.split()
PIANO = 'F3 F#3 G3 G#3 A3 A#3 B3 C4 C#4 D4 D#4 E4 F4 F#4 G4 G#4 A4 A#4 B4 C5 C#5 D5 D#5 E5 F5 F#5 G5'.split()


def lesson_source(path):
    lesson = Lesson(path, keys_of)
    steps = []
    for step in lesson.steps:
        fields = {step.kind:step.text}
        for name,value in step.subs:
            fields.setdefault(name,value)
        steps.append(fields)
    return lesson.phrases,steps


def piano(words,phrases):
    return [PIANO[key] for key in keys_of(words,phrases)]


class Panel:
    def __init__(self, time):
        self.time, self.edges, self.held = time, [], []

    def edge(self, key, duration):
        self.edges.append((self.time, key))
        self.time += duration

    def tap(self,key,duration=100):
        self.edge(key,duration)
        self.edge(key+'^',230)

    def release(self):
        while self.held:
            self.edge(self.held.pop()+'^',150)

    def play(self, script, phrases):
        for op in parse_do(script.strip(' ,'), phrases):
            verb = op[0]
            if verb == 'letgo':
                self.release()
            elif verb == 'wait':
                self.time += round(1000*op[1])
            elif verb == 'press':
                self.tap(PANEL_BUTTONS[op[1]])
            elif verb in ('tap','long','any'):
                self.tap(PIANO[op[1] if op[1] is not None else 0], 950 if verb=='long' else 100)
            elif verb in ('hold','khold'):
                key = PANEL_BUTTONS[op[1]] if verb=='hold' else PIANO[op[1]]
                self.held.append(key)
                self.edge(key,450)
            elif verb == 'turn':
                direction = 1 if op[2]>0 else -1
                for _ in range(abs(op[2])):
                    self.edge(f'e{op[1]}:{direction:+}',145)
            elif verb not in ('answer','idle'):
                raise ValueError(f'Unrecognized panel gesture {op}')
        self.release()


@dataclass
class Schedule:
    edges: list
    checks: list
    duration: int
    revisions: dict


def delay(text, tempo, anchor, now, bars=24):
    bar = 240000/tempo
    if text == 'until song ends':
        return max(0, round(anchor + bars*bar - now))
    absolute = re.fullmatch(r'until bar (\d+)',text)
    if absolute:
        return max(0, round(anchor+(int(absolute[1])-1)*bar-now))
    m = re.fullmatch(r'([\d.]+) (second|bar|beat)s?',text)
    if not m:
        raise ValueError(f'Unknown wait {text!r}')
    return round(float(m[1])*{'second':1000,'bar':bar,'beat':bar/4}[m[2]])


def route(lesson, steps, overrides, reference=True):
    # Visit the manual hat entry and the capstone reference cards on the ordinary
    # run. Other choices can be exercised once and then return to the main path.
    choices = {(3,15): 'left', (30,1): 'left', (30,3): 'left'} if reference else {}
    choices.update(overrides or {})
    index, visits = 1, 0
    while index <= len(steps):
        visits += 1
        if visits > len(steps)*3:
            raise ValueError(f'Non-terminating choice route in lesson {lesson}')
        s = steps[index-1]
        side = None
        if 'OCT+' in s or 'OCT-' in s:
            choice = choices.pop((lesson,index), None)
            if not choice:
                choice = 'left' if s.get('Robot')=='answer left' or 'OCT+' not in s else 'right'
            side = 'OCT-' if choice == 'left' else 'OCT+'
            if side not in s:
                raise ValueError(f'Lesson {lesson}, step {index}: no {side} answer')
        yield index,s,side
        target = re.search(r'go to (\d+)',s[side],re.I) if side else None
        index = int(target[1]) if target else index+1


def plan(lesson, phrases, steps, chooser, corrections, overrides=None, *, music=None, wrong=None):
    panel = Panel(2400)
    panel.tap('OCTUP')
    if chooser:
        panel.time += 400
        panel.tap('OCTUP')  # Course overview to the remembered lesson's opening card.
        panel.time += 400
        panel.tap('OCTUP')  # Begin the lesson.
    tempo, song_start, cursor = (122 if music is None else 90), panel.time, 1
    bars = 24 if music is None else sum(music[0][5:5+2*music[0][0]:2])
    wrong = dict(wrong or {})
    checks = []
    revisions = {}
    revision = 3 if chooser else 1
    panel.time += 850
    seen = set()
    prefilled_hats = False
    for i,s,side in route(lesson,steps,overrides,music is None):
        revision += 1
        panel.time += corrections.get(i, 0)
        panel.time += 275
        if 'Setup' in s:
            if re.search(r'(^|; )play($|;)',s['Setup']):
                song_start=panel.time
            load = re.search(r'song (?:BACKING|HOUSE ONE) section ([A-D])', s['Setup'], re.I)
            if load and music is not None:
                raw = music[1]['ABCD'.index(load[1].upper())]
                tempo = struct.unpack_from('<h',raw,8)[0]
            panel.time += 1050 if load else 220
            continue
        if 'Play' in s:
            phrase=s['Play'].replace(',',' ').split()
            speed={'slow':500,'fast':75}.get(phrase[-1].lower(),380)
            if phrase[-1].lower() in ('slow','fast'):phrase.pop()
            panel.time += len(piano(' '.join(phrase),phrases))*speed+150
        action = s.get('Robot',s.get('Do',''))
        if music is None and lesson == 3 and i == 15:
            prefilled_hats = side == 'OCT+'
        if music is None and lesson == 3 and i == 16 and prefilled_hats:
            # The chosen Finish it effect already added these hats. Tapping
            # their keys again would remove them from the native drum track.
            action = ''
        if music is None and lesson == 7 and i == 4 and i in seen:
            action = 'tap box 7'
        seen.add(i)
        if 'Echo' in s:
            action = 'tap '+' '.join(piano(s['Echo'],phrases))
        if music is None and lesson == 8 and ('Dial' in s or 'KNOB 1 says' in s.get('Until','')):
            target=int((s.get('Dial') or s['Until']).split()[-1])
            k=(target-cursor+8)%16-8
            direction='right' if k>0 else 'left'
            action=(f'turn KNOB 1 {direction} {abs(k)}' if k else '')+(', '+s['Do'] if 'Dial' in s else '')
            cursor=target%16+1 if 'Dial' in s else target
        if (lesson,i) in wrong:
            probe = wrong.pop((lesson,i))
            if not action or side:
                raise ValueError(f'Choose a gesture step for the wrong action at {i}')
            checks.append((panel.time-70,i,'wrong',probe))
            if chooser:revisions[panel.time-70] = revision
            prior = len(panel.edges)
            panel.play(probe,phrases)
            if len(panel.edges) == prior:
                raise ValueError('Wrong action must operate a physical control')
            panel.time += 400  # the next poll must still be listening on this step
        if action and not action.startswith('answer') and action!='idle':
            checks.append((panel.time-70,i,'gesture',action))
            if chooser:revisions[panel.time-70] = revision
            panel.play(action,phrases)
        if side:
            checks.append((panel.time-55,i,'answer',side))
            if chooser:revisions[panel.time-55] = revision
            panel.tap('OCTUP' if side=='OCT+' else 'OCTDN')
        if s.get('Until')=='playing':song_start=panel.time-230
        if 'Wait' in s:
            panel.time+=delay(s['Wait'],tempo,song_start,panel.time,bars)+140
        if 'Reply' in s or 'Right' in s or 'Wrong' in s:panel.time+=1400
        if s.get('Until','').startswith('tempo '):
            tempo=122 if 'and' in s['Until'] else int(s['Until'].split()[-1])+(1 if 'above' in s['Until'] else -1)
    if any(n==lesson for n,_ in wrong):
        raise ValueError('Wrong action targets a step outside the tested route')
    return Schedule(panel.edges,checks,panel.time+1700,revisions)


def verify_seed_firmware(firmware, seed):
    # With --flash, fm1-live boots the application inside the flash file.
    # The SLOOP package embeds that entire firmware region as flash.bin.
    with seed.open('rb') as stream:
        application = stream.read(FLASH_SIZE)
    if len(application) != FLASH_SIZE or application not in firmware.read_bytes():
        raise ValueError(f'{seed} contains different firmware. Generate a fresh seed using {firmware}.')


def scratch_flash(seed,pack,lesson,destination):
    image=pack.read_bytes()
    data=bytearray(seed.read_bytes())
    base=next((addr for addr in SAMPLE_BASES if data[addr:addr+32]==image[:32]),None)
    if base is None:raise ValueError('Seed does not contain this exact course header')
    at=struct.unpack_from('<I',image,24)[0]
    off=base+SAMPLE_DATA
    if data[off:off+at]!=image[32:32+at]:raise ValueError('Seed contains a different course')
    # Set the documented resume record only on this disposable copy. START still
    # runs the setup. No lesson state or answer is preloaded.
    record=[x for x in range(256) if bin(x).count('1')==4][lesson-1]
    data[off+at:off+at+1024]=bytes([record])+b'\xff'*1023
    destination.write_bytes(data)


def run_pass(args,n,base,schedule,*,preview=False):
    base.mkdir(parents=True)
    flash = base/'flash.bin'
    scratch_flash(args.seed,args.pack,n,flash)
    inputs = {t for t, *_ in schedule.checks}
    phase_requests = {t+24: (step, schedule.revisions[t]) for t, step, *_ in schedule.checks
                      if t in schedule.revisions}
    # Reserve a USB frame window for each interaction check. Adjacent polls can
    # otherwise coalesce in the device's MIDI OUT endpoint on a busy frame.
    reserved = inputs | set(phase_requests)
    periodic = [t for t in range(2100,schedule.duration-80,180)
                if all(abs(t-at)>=24 for at in reserved)]
    ms = sorted(inputs | set(periodic))
    usb = [(t,guide(1)) for t in ms]
    usb.extend((t,guide(16,u21(rev))) for t,(_,rev) in phase_requests.items())
    scripted=','.join(f'{t}:{k}' for t,k in schedule.edges)
    shot=run_shot(args.emulator,args.firmware,base/'machine',duration=schedule.duration,
                  usb=usb,flash=flash,keys=scripted,record_usb_audio=preview)
    prefix=FL_HEADER+b'\x4e\x01\0'
    replies=[(t,guide_state(msg[len(FL_HEADER)+1:-1])) for t,msg in shot.messages if msg.startswith(prefix)]
    if len(replies)!=len(ms):
        raise ValueError(f'{shot.log}: {len(replies)} state replies for {len(ms)} polls')
    samples={}
    for expected,(arrived,state) in zip(ms,replies):
        if not expected<=arrived<expected+110:
            raise ValueError(f'{shot.log}: delayed state reply ({expected}, {arrived})')
        samples[expected]=state
    with (base/'states.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(('ms','mode','lesson','step','view','revision','events'))
        for t,s in samples.items():w.writerow((t,*s))
    phases = {}
    if phase_requests:
        op16 = FL_HEADER + bytes([78,16])
        messages = [(t,msg[len(op16):-1]) for t,msg in shot.messages if msg.startswith(op16)]
        with (base/'phases.tsv').open('w') as f:
            writer = csv.writer(f, delimiter='\t')
            writer.writerow(('ms','lesson','step','revision','listening','phase','next','echo','action','notice'))
            for time,(step,revision) in phase_requests.items():
                response = [data for at,data in messages if time <= at < time+22]
                if len(response)==1 and len(response[0])==10 and response[0][:4]==bytes([0,*u21(revision)]):
                    status = response[0][4:]
                    writer.writerow((time,n,step,revision,*status))
                    phases[time-24] = status
    with (base/'panel.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t');w.writerow(('ms','panel'))
        w.writerows(schedule.edges)
    return samples,phases


def walk(args,n,chooser):
    source=args.sources/f'{n:02}-*.md'
    matches=list(source.parent.glob(source.name))
    if len(matches)!=1:raise ValueError(f'Expected one lesson at {source}')
    phrases,steps=lesson_source(matches[0])
    if args.music is not None:
        steps.extend({'OCT+':'Next'} for _ in range(args.extra_cards[n-1]))
    fixes={}
    for attempt in range(1,args.passes+1):
        schedule=plan(n,phrases,steps,chooser,fixes,args.overrides,music=args.music,wrong=args.wrong)
        root=args.output/f'lesson-{n:02}'/f'run-{attempt}'
        samples,phases=run_pass(args,n,root,schedule,preview=args.preview)
        for t,step,kind,what in schedule.checks:
            state=samples[t]
            if state[:4]==(LOCAL,n,step,STEP):
                if chooser:
                    # OCT+ at a stuck prompt would skip a task. Record and verify
                    # the active phase at every button, key or knob action.
                    phase = phases.get(t)
                    allowed = {4} if kind=='answer' else {2,3,4}
                    if phase is None or not phase[0] or phase[1] not in allowed or phase[-1]==3:
                        raise ValueError(f'{root}: {what!r} for step {step} in phase {phase}, expected {allowed}')
                continue
            # In a stock auto-advance case the readout may already be correct.
            # No panel action was scheduled for those steps.
            if state[1]==n and state[2]<step and state[3]==STEP:
                reached=next((a for a,s in samples.items() if a>t and s[:4]==(LOCAL,n,step,STEP)),None)
                if reached is not None and attempt<args.passes:
                    extra=reached-t+360
                    fixes[step]=fixes.get(step,0)+extra
                    print(f'{n:02} replaying, step {step} reached {reached} ms after an early {kind} at {t}',flush=True)
                    break
            raise ValueError(f'{root}: at {t}ms, before {what!r} for step {step}, device reports {state[:4]}')
        else:
            final=list(samples.values())[-1]
            if final[:4]!=(LOCAL,n,0,DONE):
                raise ValueError(f'{root}: final state {final[:4]}, expected local lesson {n} DONE')
            observed=list(dict.fromkeys(s[2] for s in samples.values() if s[:2]==(LOCAL,n) and s[3]==STEP))
            if chooser and not args.overrides:
                missing = [index for index, step in enumerate(steps, 1)
                           if index not in observed and 'Setup' not in step]
                if missing:
                    raise ValueError(f'{root}: learner-facing steps absent from state polls: {missing}')
            if args.preview or args.check_sections:
                from author_review import review
                review(args, n, root, schedule, samples, observed)
            print(f'{n:02} {matches[0].name} DONE ({len(steps)} authored steps, {len(observed)} observed in polls)',flush=True)
            gestures = sum(kind=='gesture' for _, _, kind, _ in schedule.checks)
            answers = len(schedule.checks) - gestures
            events = (final[-1] - next(iter(samples.values()))[-1]) % (1<<21)
            return (n, matches[0].name, len(steps), len(observed), gestures, answers,
                    events, 'local', 'DONE')
    raise ValueError(f'Lesson {n} exhausted {args.passes} timing replays')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','pack','output'):parser.add_argument(name,type=Path)
    parser.add_argument('--sources',type=Path,default=FIT/'lessons')
    parser.add_argument('--seed',type=Path,help='a disposable emulator flash already installed by the stock sender')
    parser.add_argument('--lessons',type=int,nargs='+')
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--passes',type=int,default=3)
    parser.add_argument('--answer', action='append', default=[], metavar='LESSON:STEP:left|right',
                        help='choose this answer on the first visit to the step')
    parser.add_argument('--preview',action='store_true',help='capture screen images and virtual USB audio')
    parser.add_argument('--check-sections',action='store_true',help='require final A-D and order to match the packed score')
    parser.add_argument('--wrong',action='append',default=[],metavar='LESSON:STEP:GESTURE',
                        help='try an incorrect panel gesture and check the lesson still waits')
    args=parser.parse_args()
    probes = args.wrong
    args.wrong = {}
    for probe in probes:
        item = re.fullmatch(r'(\d+):(\d+):(.+)',probe)
        if not item or not item[3].strip(): parser.error('invalid wrong-action probe')
        target = (int(item[1]),int(item[2]))
        if target in args.wrong: parser.error('use one wrong action per step per run')
        args.wrong[target] = item[3]
    args.music = None
    args.overrides = {}
    for spec in args.answer:
        item = re.fullmatch(r'(\d+):(\d+):(left|right)',spec)
        if not item:parser.error(f'invalid --answer {spec!r}')
        args.overrides[(int(item[1]),int(item[2]))] = item[3]
    args.output=args.output.resolve()
    args.output.mkdir(parents=True,exist_ok=True)
    image=args.pack.read_bytes()
    if not args.seed:args.seed=seeded(args.emulator,args.firmware,args.pack,args.output/'seed')
    verify_seed_firmware(args.firmware, args.seed)
    if len(image)<44 or image[32:35]!=b'T2C':raise ValueError('Expected a TATER rich course file')
    lessons=args.lessons or list(range(1,image[38]+1))
    if any(n<1 or n>image[38] for n in lessons):raise ValueError('Lesson outside installed pack')
    if any(n not in lessons for n,i in args.wrong):parser.error('--wrong lesson not selected')
    custom = args.sources.resolve() != FIT/'lessons'
    if custom and image[4] == 4:
        parser.error('test individual source packs here, then verify the assembled collection separately')
    if image[35]==ord('4') and (not args.lessons or custom or args.check_sections):
        from house_one import decode_song, encode_song
        from tater_course4 import course_image, parse_course
        from tater_credits import read_credits
        from tater_credit_cards import credit_steps
        files = sorted(args.sources.glob('[0-9][0-9]-*.md'))
        _, resource = parse_course(image)
        sidecar = args.pack.with_suffix('.credits.json')
        credits = read_credits(sidecar,len(files)) if sidecar.exists() else []
        if not custom and resource != encode_song():
            raise ValueError('Unexpected reference score')
        if course_image(files,resource,credits=credits) != image:
            raise ValueError('Pack differs from authored steps or credits')
        if custom:
            args.music = decode_song(resource)
            args.extra_cards = [sum(1 for _ in credit_steps(credits,n,len(files))) for n in range(1,len(files)+1)]
    if args.check_sections and args.music is None: parser.error('--check-sections needs a custom C4 course')
    (args.output/'artifacts.txt').write_text('\n'.join(f'{sha256(p.read_bytes()).hexdigest()}  {p.name}'
                                                     for p in (args.firmware,args.pack,args.seed))+'\n')
    failures = []
    rows = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(walk,args,n,image[35]==ord('4')): n for n in lessons}
        for result in as_completed(futures):
            try:
                rows.append(result.result())
            except (ValueError,AssertionError,RuntimeError) as err:
                n = futures[result]
                print(f'{n:02} FAILED {err}',flush=True)
                failures.append(n)
    with (args.output/'summary.tsv').open('w') as output:
        writer = csv.writer(output,delimiter='\t',lineterminator='\n')
        writer.writerow(('lesson','source','authored_steps','distinct_steps_observed',
                         'verified_gesture_groups','verified_answers','observed_panel_events',
                         'mode','final_view'))
        writer.writerows(sorted(rows))
    if failures:raise SystemExit(1)


if __name__=='__main__':main()

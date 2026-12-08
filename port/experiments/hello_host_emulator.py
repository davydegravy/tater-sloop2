#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise the public computer-led Hello client against real, scheduled fm1-live USB replies."""
import argparse
import base64
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import shutil
import sys

from five_step_emulator import DONE, HOST, STEP, WELCOME, save_screen, state_at
from hello_emulator import RUN, assert_melody, validate_house
from hello_song_emulator import disk_song
from host_backup_emulator import Session, requests_for_reads
from usb_emulator import run_shot, sysex

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "port"), str(ROOT / "tools")]
from tater_course2 import parse_course
from tater_hello_host import begin_hello, timed_events
from tater_host import claim, from_u21, present, state, u21
from tater_sequence import ANY, AUTO, BARS, DELAY, ECHO, NEXT, PLAYING, SETUP, STOPPED
from tater_song import BK_LIST, SECTIONS, list_objects

GUIDE = 78
STATE = b"\x01"
KEYS = "F3 F#3 G3 G#3 A3 A#3 B3 C4 C#4 D4 D#4 E4 F4 F#4 G4 G#4 A4 A#4 B4 C5 C#5 D5 D#5 E5 F5 F#5 G5".split()


def challenge(b, step):
    """(ms from presentation, key, held milliseconds); early and final poll times."""
    kind = b[0] & 127
    demo = 10*b[2]*b[3]
    if kind == SETUP:
        return [], [2250]
    if kind == NEXT:
        return [(540, "OCTUP", 180)], [340, 605, 910]
    if kind in (PLAYING, STOPPED):
        return [(520, "PLAY", 100)], [330, 900]
    if kind == BARS:
        return [(1850, "PLAY", 110), (11000, "PLAY", 110)], [1250, 2800, 10200, 13200, 18400]
    if kind == DELAY:
        return [], [500, 1650]
    if kind == AUTO:
        return [], [int(demo/2), demo+500]
    if kind == ANY:
        return [(510, "F3", 110)], [350, 875]
    assert kind == ECHO
    notes = [KEYS[k] for k in b[5+b[3]:]]
    # On the long melody, hold the right first key across the end of the demonstration.
    # Neither that early down nor its later release should be counted towards the echo.
    actions = [(demo-150, notes[0], 430)] if step == 16 else []
    actions.append((demo+470, "F3", 100))
    first = demo+850
    actions.extend((first + 260*i, key, 95) for i, key in enumerate(notes))
    return actions, [demo+745] + ([first+260*(len(notes)-2)+170] if len(notes)>1 else []) + [first+260*(len(notes)-1)+240]


@dataclass
class Request:
    ms: int
    cmd: int
    data: bytes
    cursor_source: int = -1

    def wire(self, cursors=None):
        if self.cursor_source < 0:
            return sysex(self.cmd, self.data)
        return sysex(GUIDE, STATE if cursors is None else b"\x0d" + u21(cursors[self.cursor_source]))


def build_timeline(behaviors, claimed_rev, inventory):
    requests = []
    def add(ms, cmd, data, source=-1):
        requests.append(Request(ms, cmd, data, source))
    def guide(ms, data, source=-1):
        add(ms, GUIDE, data, source)

    for at, data in ((2080,b"\0"),(2140,b"\x0a"),(2200,claim("sloop-2.8.5")),(2270,STATE)):
        guide(at,data)
    now = 2340
    for cmd, data in [(1,b""), (BK_LIST,b""), *(r for obj in (1,0,*SECTIONS)
                                             for r in requests_for_reads(obj, inventory[obj][0]))]:
        add(now, cmd, data)
        now += 90
    now += 120
    # The computer takes a backup while the learner's existing song is playing.
    # The setup command must stop that playback and finish before the next card.
    panels, polls, scenes = [(1930, "PLAY"), (2030, "PLAY^")], [], []
    rev = claimed_rev
    for step, (behavior, _scene) in enumerate(behaviors, 1):
        cursor_from = now
        guide(now, STATE)
        start = now + 60
        guide(start, b"\x0b"+u21(rev)+bytes([1,step]))
        guide(start+75,STATE)
        rev = (rev+1) & 0x1fffff or 1
        actions, checks = challenge(behavior,step)
        for delay, key, held in actions:
            panels.extend(((start+delay,key),(start+delay+held,key+"^")))
        scenes.append((step, start))
        for idx, delay in enumerate(checks):
            at = start+delay
            guide(at,b"",cursor_from)
            cursor_from = at
            guide(at+45,b"\x0c"+u21(rev))
            polls.append((step, at, idx == len(checks)-1))
        now = at+130
    guide(now,STATE)
    guide(now+60,present(rev,1,0))
    return requests, panels, polls, scenes, now+180


def run(emulator, firmware, seed, path, requests, panels, duration, cursors=None, extra=()):
    path.mkdir(parents=True)
    flash = path / "flash.bin"
    shutil.copyfile(seed,flash)
    return run_shot(emulator, firmware, path, duration=duration, flash=flash,
                    usb=[(r.ms,r.wire(cursors)) for r in requests if r.ms<duration]+list(extra),
                    keys=",".join(f"{t}:{action}" for t,action in panels if t<duration))


def held_echo_proof(messages, starts, polls, directory):
    """The correct first key goes down during the demonstration and up after it."""
    demo_ms = 5 * 380
    first = next(t for step,t,_advance in polls if step == 16)
    packets = [m[5:-1] for t,m in messages if first <= t < first+40
               and m.startswith(b"\xf0\x7dFL\x4e\x0d")]
    assert len(packets) == 1
    _, entries = timed_events(packets[0])
    downs = [ms for _rev,key,delta,ms in entries if key == 30 and delta == 1]
    ups = [ms for _rev,key,delta,ms in entries if key == 30 and delta == -1]
    assert len(downs) == len(ups) == 1 and downs[0] < demo_ms <= ups[0], (downs, ups, demo_ms)
    # The score sounds first. The learner then plays A4 over the end of that demonstration.
    ons = [(t,m[1]) for t,m in messages if starts[16] <= t < starts[16]+demo_ms
           and m[0] & 240 == 144 and m[2]]
    assert [n for _t,n in ons] == [69,71,72,74,76,69], ons
    assert all(abs(b[0] - a[0] - 380) <= 35 for a,b in zip(ons[:4],ons[1:5]))
    (directory / "held-echo.tsv").write_text(
        f"first_key_midi\tdown_ms\tdemo_end_ms\tup_ms\n69\t{downs[0]}\t{demo_ms}\t{ups[0]}\n")


def verify(emulator, firmware, pack, seed, output, evidence, picture):
    output.mkdir(parents=True)
    evidence.mkdir(parents=True,exist_ok=True)
    image = pack.read_bytes()
    lessons, _ = parse_course(image)
    probe_flash = output/"probe.bin"
    shutil.copyfile(seed, probe_flash)
    probe = Session(emulator, firmware, probe_flash, output)
    inv, _, state_reply = probe.send("probe", [(BK_LIST,b""),(GUIDE,claim("sloop-2.8.5")),(GUIDE,STATE)])
    items = list_objects(lambda *args: inv)
    mode, _, _, view, revision, _ = state(state_reply)
    assert (mode,view)==(HOST,WELCOME)
    requests, panels, polls, scenes, end = build_timeline(lessons[0],revision,items)
    scout = run(emulator,firmware,seed,output/"cursors",requests,panels,end)
    cursors = {r.cursor_source:state_at(scout,r.cursor_source).cursor for r in requests if r.cursor_source>=0}
    extra = [(end-40, sysex(GUIDE, STATE))]
    shot = run(emulator,firmware,seed,output/"host",requests,panels,end+16000,cursors,extra)
    assert state_at(shot,end-40).view==DONE
    for step,t in scenes:
        current = state_at(shot,t+75)
        assert (current.mode,current.lesson,current.step,current.view)==(HOST,1,step,STEP),(shot.log,step,current)
    # Exact live requests and replies for the public begin_hello and poll APIs, including the saved song.
    rows=[]
    for i,r in enumerate(requests):
        replies=shot.replies(r.cmd,r.ms,requests[i+1].ms if i+1<len(requests) else end-42)
        assert len(replies)==1,(shot.log,r,replies)
        rows.append((r.cmd,r.wire(cursors)[5:-1],replies[0],r.ms))
    playback=iter(rows)
    def exchange(cmd,data):
        wanted,payload,actual,ms=next(playback)
        assert (cmd,data)==(wanted,payload),(ms,(cmd,data),(wanted,payload))
        return actual

    client=begin_hello(lambda data:exchange(GUIDE,data),exchange,image,output/"backups")
    assert client.step==1
    observations=[]
    for step,t,advance in polls:
        assert client.step==step,(client.step,step,t)
        done=client.poll()
        expected = (step+1 if step < len(lessons[0]) else 0) if advance else step
        assert client.step == expected, (step, t, expected, client.step)
        assert done==(advance and step==len(lessons[0]))
        obs=shot.replies(GUIDE,t+45,t+90)[0]
        assert obs[:2]==b"\x0c\0",(step,t,obs)
        observations.append((step,t,obs[5],from_u21(obs[6:9]),from_u21(obs[9:12]),int(advance)))
    assert next(playback,None) is None
    backed=json.loads(client.backup.read_text())
    original,order=disk_song(seed)
    assert {o["id"]:base64.b64decode(o["data"]) for o in backed["objects"]}==original
    assert base64.b64decode(backed["order"])==order
    validate_house(output/"host"/"flash.bin", seed, image)
    bars=[row for row in observations if row[0]==11]
    assert [row[2] for row in bars]==[1,0,0,1,1] and bars[1][3]==bars[2][3]
    assert bars[-2][3]<4096<=bars[-1][3] and bars[2][4]>9000
    starts=dict(scenes)
    held_echo_proof(shot.messages, starts, polls, evidence)
    assert any(1850 <= t < 2110 and msg == b"\xfa" for t,msg in shot.messages), shot.log
    assert any(starts[1] <= t < starts[2] and msg == b"\xfc" for t,msg in shot.messages), shot.log
    assert observations[0][2] == 0 and observations[0][-1] == 1, observations[0]
    assert_melody(shot,starts[14],starts[14]+1300,(69,72,76),380)
    for step in (18,21):
        assert_melody(shot,starts[step],starts[step]+1950,RUN,70)
    assert not any(0x80<=msg[0]<0xA0 for t,msg in shot.messages if starts[20]+440<=t<starts[20]+860)
    with (evidence/"host-observations.tsv").open("w") as f:
        print("step\temulator_ms\tplaying\tmusical_beats_q8\tprompt_ms\tcomputer_advanced",file=f)
        for row in observations: print(*row,sep="\t",file=f)
    save_screen(shot,evidence/"host-complete.png")
    if picture:
        for step in (3,14):
            at=starts[step]+(350 if step==3 else 1500)
            part=run(emulator,firmware,seed,output/f"picture-{step}",requests,panels,at,cursors)
            save_screen(part,evidence/f"host-step-{step}.png")
    print("Computer-led .sloopsong backup and all 23 real prompts passed, including a stopped four-bar timer.")
    print(f"{len(rows)} requests matched the real USB transcript. Course SHA-256 {hashlib.sha256(image).hexdigest()}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("emulator","firmware","pack","seed","output","evidence"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--pictures",action="store_true")
    args=parser.parse_args()
    verify(args.emulator,args.firmware,args.pack,args.seed,args.output,args.evidence,args.pictures)

# SPDX-License-Identifier: GPL-3.0-only
"""Review a successful course_walk using only disposable fm1-live state."""
import hashlib
import json
import wave

from five_step_emulator import LOCAL, STEP, save_screen, state_at, guide
from hello_song_emulator import disk_song
from usb_emulator import run_shot


def review(args, n, root, schedule, samples, observed):
    from course_walk import scratch_flash
    report = dict(lesson=n, observed=observed, result='emulator',
                  pack_sha256=hashlib.sha256(args.pack.read_bytes()).hexdigest(),
                  firmware_sha256=hashlib.sha256(args.firmware.read_bytes()).hexdigest(),
                  wrong_actions=[dict(step=i, gesture=g) for _,i,k,g in schedule.checks if k=='wrong'])
    if args.check_sections:
        projects, order = disk_song(root/'flash.bin')
        if order != args.music[0] or [projects[k] for k in range(2,6)] != args.music[1]:
            raise ValueError('Final sections/order differ from the pack. Check for intended setup edits.')
        report['saved_sections_and_order'] = 'byte-identical'
    if args.preview:
        # Capture the last stable state before each gesture. Use a fresh seed for
        # each replay; an earlier shot must never influence a later screenshot.
        times = {}
        for ms, state in samples.items():
            if state[:2] == (LOCAL,n) and state[3] == STEP:
                times[state[2]] = ms
        for ms, i, kind, _ in reversed(schedule.checks):
            if kind != 'wrong':
                times[i] = ms
        screens = []
        for step, ms in sorted(times.items()):
            d = root/f'shot-{step:03d}'
            d.mkdir()
            flash = d/'flash.bin'
            scratch_flash(args.seed,args.pack,n,flash)
            keys = ','.join(f'{t}:{k}' for t,k in schedule.edges if t < ms)
            shot = run_shot(args.emulator,args.firmware,d,duration=ms+120,
                            flash=flash,keys=keys,usb=[(ms,guide(1))])
            state = state_at(shot,ms,timeout=100)
            if (state.lesson,state.step,state.view) != (n,step,STEP):
                raise ValueError(f'Replay changed at step {step}. See {d}')
            path = root/f'step-{step:03d}.png'
            save_screen(shot,path)
            screens.append(path.name)
        report['screens'] = screens
        audio = (root/'machine/usb-audio.s16le').read_bytes()
        if not audio or len(audio)%4:
            raise ValueError('Missing stereo PCM in emulator preview')
        with wave.open(str(root/'preview.wav'),'wb') as out:
            out.setparams((2,2,44100,0,'NONE','not compressed'))
            out.writeframes(audio)
        report['preview'] = dict(frames=len(audio)//4, nonzero_pcm=any(audio),
                                 pcm_sha256=hashlib.sha256(audio).hexdigest())
    (root/'review.json').write_text(json.dumps(report,indent=2)+'\n')

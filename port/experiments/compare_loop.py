#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare the first uninterrupted backing in an emulator preview to direct loop playback."""
import argparse
from array import array
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import wave

from course_walk import verify_seed_firmware
from host_backup_emulator import Session
from house_one import import_song
from inspect_song import check_assets
from usb_emulator import run_shot


def excerpt(data, frames):
    samples = array('h', data)
    if sys.byteorder != 'little':
        samples.byteswap()
    offset = next((i//2 for i,v in enumerate(samples) if abs(v)>32),None)
    if offset is None or offset+frames > len(samples)//2:
        raise ValueError('Audio is silent or shorter than the requested comparison')
    clip = samples[2*offset:2*(offset+frames)]
    return offset, clip


def compare(actual, reference, duration, play):
    frames = round(44100*duration)
    if frames < 1:
        raise ValueError('Select a positive comparison duration')
    a, x = excerpt(actual,frames)
    b, y = excerpt(reference,frames)
    if abs(a-b)>4410 or abs(b/44.1-play)>650:
        raise ValueError('Unexpected onset. Compare manually if the groove starts with a rest or a cue.')
    xx = sum(v*v for v in x)
    yy = sum(v*v for v in y)
    return dict(seconds=duration, lesson_onset=a, direct_onset=b, equal=x==y,
                correlation=round(sum(i*j for i,j in zip(x,y))/math.sqrt(xx*yy),6),
                level_delta_db=round(10*math.log10(xx/yy),3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator','firmware','song','run','output'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--seconds', type=float,default=2)
    parser.add_argument('--seed',type=Path)
    args = parser.parse_args()
    review = json.loads((args.run/'review.json').read_text())
    if hashlib.sha256(args.firmware.read_bytes()).hexdigest()!=review['firmware_sha256']:
        parser.error('Preview used a different firmware')
    song = json.loads(args.song.read_text())
    _, selected = import_song(song,'loop')
    if check_assets(selected):
        parser.error('Loop depends on sounds outside its export')
    # Use the original native working project via the editor, independently
    # of the packer. No real device ports or private flash images are opened.
    song['objects'] = [o for o in song['objects'] if o['id']==0]
    song['order'] = None
    with (args.run/'panel.tsv').open() as f:
        events = [(int(ms),key) for ms,key in list(csv.reader(f,delimiter='\t'))[1:]]
    play = next((ms for ms,key in events if key=='PLAY'),None)
    if not play or any(play<ms<play+args.seconds*1000 and key!='PLAY^' for ms,key in events):
        parser.error('Choose an uninterrupted interval after the first PLAY')
    seed = args.seed or args.run.parents[1]/'seed/installed.bin'
    verify_seed_firmware(args.firmware,seed)
    args.output.mkdir(parents=True)
    flash = args.output/'virtual.bin'
    shutil.copyfile(seed,flash)
    session = Session(args.emulator,args.firmware,flash,args.output)
    _, requests = session.capture('before')
    session.restore('reference',song,requests)
    run_shot(args.emulator,args.firmware,args.output/'direct',duration=play+round(args.seconds*1000)+1200,
             flash=flash,record_usb_audio=True,keys=f'2400:OCTDN,2500:OCTDN^,{play}:PLAY,{play+100}:PLAY^')
    direct = (args.output/'direct/usb-audio.s16le').read_bytes()
    with wave.open(str(args.output/'direct.wav'),'wb') as out:
        out.setparams((2,2,44100,0,'NONE','not compressed'))
        out.writeframes(direct)
    actual = (args.run/'machine/usb-audio.s16le').read_bytes()
    if hashlib.sha256(actual).hexdigest()!=review['preview']['pcm_sha256']:
        parser.error('Preview audio has changed')
    report = compare(actual,direct,args.seconds,play)
    report.update(pack=review['pack_sha256'],project=hashlib.sha256(selected[0]).hexdigest())
    (args.output/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()

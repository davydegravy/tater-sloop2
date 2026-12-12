#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Offline regression for two independent scores, contributors and safe replacement."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'port')]
from house_one import SCORE,encode_song,editor_song,validate_song
from send_course import send_course
from tater_collection import read_bank
from tater_course4 import parse_course


def run(*args):
    subprocess.run([sys.executable,'-B',*args],check=True,cwd=ROOT)


def test(folder,host):
    score=json.loads(SCORE.read_text())
    manifest=[]
    songs=[]
    for name,tempo in [('One',100),('Two',134)]:
        source=folder/(name+'.md')
        source.write_text(f"""# Lesson 1: {name}
## Steps
1. **Setup:** song BACKING section A
2. **Card:** Listen.
   - **OCT+:** Done
""")
        score['tempo']=tempo
        resource=folder/(name+'.json')
        resource.write_text(json.dumps(score))
        song=encode_song(resource)
        songs.append(song)
        if name=='Two':
            export=editor_song(song)
            export['firmware']='FELUCCA SLOOP 2.8.5'
            resource=resource.with_suffix('.sloopsong')
            resource.write_text(json.dumps(export))
            assert encode_song(resource)==song
            export['objects'][0]['crc']^=1
            broken=folder/'bad.sloopsong'
            broken.write_text(json.dumps(export))
            try: encode_song(broken)
            except ValueError: pass
            else: raise AssertionError('imported a damaged editor export')
        output=folder/(name+'.tater')
        output.with_suffix('.credits.json').write_text(json.dumps({'credits':[{'name':'Artist '+name}]}))
        run('port/pack_course.py','--song',resource,output,source)
        manifest.append(dict(id=name.lower(),title='Course '+name,pack=output.name))
    path=folder/'index.json'
    path.write_text(json.dumps(manifest))
    output=folder/'mix.tater'
    run('port/collection.py',path,output)
    image=output.read_bytes()
    programs,bank=parse_course(image)
    rows=read_bank(bank,2,validate_song)
    assert len(programs)==2 and all(len(p)==3 for p in programs)
    assert rows==[('Artist One','Course One',songs[0]),('Artist Two','Course Two',songs[1])]
    assert image[4]==4 and songs[0]!=songs[1]
    calls=[]
    def old_device(msg):
        calls.append(msg[0])
        return {0:b'\0\0\x01sloop-2.8.5\0',14:bytes([14,0,4,0x40,0x41])}[msg[0]]
    try: send_course(image,old_device)
    except ValueError as e: assert 'latest' in str(e)
    else: raise AssertionError('old firmware accepted new resources')
    assert calls==[0,14]
    if host:
        subprocess.run([host,output,'collection'],check=True)
    print('PASS two authors, two independent arrangements, old firmware refused before erase')


if __name__=='__main__':
    with TemporaryDirectory() as folder:
        test(Path(folder),sys.argv[1] if len(sys.argv)>1 else None)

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
        if name=='Two':
            # An independent one-bar bass and drum groove. It shares the stock
            # voice template, with a different pattern, order, tempo and notes.
            score['order']=[['A',1]]
            score['sections']={key:dict(bars=1,clips={
                'Bass':[[38,0,.5,99],[45,1.5,.25,92],[41,2.75,.5,102]],
                'Drums':[[36,0,.25,95],[39,1,.25,98],[36,2.5,.25,95],[39,3,.25,98]],
                'Lead':[],'Chords':[]}) for key in 'ABCD'}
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
    # Reject missing music and an out-of-range bar without replacing a valid pack.
    invalid=folder/'missing-bar.md'
    invalid.write_text(source.read_text().replace('section A','section A, bar 2'))
    original=output.read_bytes()
    for options,message in [([], 'needs --song'), (['--song',resource], 'bar 2 is missing')]:
        result=subprocess.run([sys.executable,'-B','port/pack_course.py',*options,output,invalid],
                              cwd=ROOT,capture_output=True,text=True)
        assert result.returncode and message in result.stderr, result.stderr
        assert output.read_bytes()==original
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

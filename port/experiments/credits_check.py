#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise authoring, catalog handoff and device-readable optional credits."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'port')]
from house_one import encode_song
from tater_course4 import course_image, parse_course
from tater_credits import read_credits
from tater_scene import FRAME, RECT, validate_scene, width

FIX = ROOT/'port/fixtures/credits'


def verify(directory):
    src = FIX/'01-example.md'
    source_credits = FIX/'example.credits.json'
    output = directory/'lesson.tater'
    sidecar = output.with_suffix('.credits.json')
    def pack(*options):
        subprocess.run([sys.executable, '-B', ROOT/'port/pack_course.py', *options,output,src], check=True)
    pack()
    before = output.read_bytes()
    orig = parse_course(before)[0][0]
    assert not sidecar.exists()
    pack('--credits', source_credits)
    image = output.read_bytes()
    assert sidecar.read_bytes() == source_credits.read_bytes()
    credits = read_credits(sidecar, 1)
    assert credits == read_credits(source_credits, 1) and image[4] == before[4]
    pack()
    assert output.read_bytes() == image
    program = parse_course(image)[0][0]
    assert len(program) == len(orig)+2 and program[:len(orig)] == orig
    assert program[-2].all('RIGHT') == [b'Next\0'] and program[-1].all('RIGHT') == [b'Done\0']
    for step, words in zip(program[-2:], [('Lesson credits','Example artist','I make'),
                                          ('YouTube video','walkthrough','VIDEO_ID_01','installer.')]):
        assert step.kind == 1 and not step.flags
        scene, = step.all('TEXT')
        assert all(w.encode() in scene for w in words)
        assert len(step.fields) == 2
        validate_scene(scene)
    sidecar.unlink()
    pack()
    assert output.read_bytes() == before

    second = directory/'02-example.md'
    second.write_text('# Lesson 2: Second key\n\n## Steps\n\n1. **Card:** Finish.\n   - **OCT+:** Done\n')
    valid = {'credits':[{'name':'[Renée]','about':'Artist & drummer.','lessons':[1],
                         'channel':'https://www.youtube.com/@example-artist'},
                        {'name':'例','device_name':'Example Band', 'about':'作品',
                         'videos':[{'title':'例', 'url':'https://www.youtube.com/shorts/VIDEO_ID_01?si=xyz'}]}]}
    sidecar.write_text(json.dumps(valid))
    entries = read_credits(sidecar, 2)
    assert entries[1]['name']=='例' and entries[1]['videos'][0]['url']=='https://youtu.be/VIDEO_ID_01'
    chapters = parse_course(course_image([src, second], encode_song(), credits=entries))[0]
    assert [len(x) for x in chapters] == [len(orig)+2, 3]
    assert b'Course credits' in chapters[1][1].all('TEXT')[0]
    assert b'Example Band' in chapters[1][1].all('TEXT')[0]
    assert b'@example-artist' in chapters[0][-1].all('TEXT')[0]
    card = chapters[0][-2].all('TEXT')[0]
    assert b'[Renee]' in card
    # Literal brackets in a name never become control outlines. Every card has
    # one heading underline, one physical OCT+ frame and nothing around the text.
    at, shapes = 1, []
    while at < len(card):
        tag = card[at]
        if tag >= RECT:
            shapes.append(tag)
            at += 5
        else:
            at += 3 + (tag & 63)
    assert shapes == [RECT,FRAME]
    for changes in [{'name':''}, {'lessons':[3]}, {'lessons':[1,1]}, {'lessons':[True]},
                    {'name':'例'}, {'unexpected':1}, {'channel':'https://www.youtube.com.evil.test/@artist'},
                    {'channel':'https://evil.test@www.youtube.com/@artist'},
                    {'channel':'https://www.youtube.com/watch?v=VIDEO_ID_01'},
                    {'videos':[{'title':'Test','url':'https://youtu.be/bad'}]},
                    {'videos':[{'title':'Test','url':'javascript:alert(1)'}]}]:
        sidecar.write_text(json.dumps({'credits':[{'name':'Example', **changes}]}))
        try:
            read_credits(sidecar, 2)
        except ValueError:
            pass
        else:
            raise AssertionError(changes)
    # A branch that used to be invalid must never start targeting generated credits.
    bad = directory/'bad.md'
    bad.write_text(src.read_text().replace('go to 1','go to 4'))
    try:
        course_image([bad], encode_song(), credits=credits)
    except ValueError as error:
        assert 'jump outside lesson' in str(error)
    else:
        raise AssertionError('credits accepted an out-of-range authored branch')
    print('Author credits round-trip, authored branches, plain names, safe YouTube links and old packs passed.')


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        verify(Path(work))

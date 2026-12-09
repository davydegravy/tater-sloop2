#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check complete course decoding and mutation rejection in the independent native and sender readers."""
import argparse
from collections import Counter
import ctypes
from dataclasses import replace
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'port')]
from house_one import encode_song
from tater_course4 import (Compiler, FLAGS, SET, Step, TAG, compile_step, course_image,
                           opgrams, parse_content, parse_course, rec, source, validate_step)
from tater_course_scenes import course_scenes
from tater_course2 import HEADER
from tater_pack import FONT


def readers(directory):
    src = """
#include <stdint.h>
#include <string.h>
#include "player/course.h"
#include "player/scene.h"
#include "player/course4.h"
int content(const uint8_t *p,unsigned n) { return tc4_course_ok(p,n,0); }
int step(const uint8_t *p,unsigned n,unsigned count) { return tc4_step_ok(p,n,count,0); }
static int reject(unsigned tag,const uint8_t *p,unsigned n) { (void)tag; (void)p; (void)n; return 0; }
int fit_reject(const uint8_t *p,unsigned n,unsigned count) { return tc4_step_ok(p,n,count,reject); }
"""
    library=directory/'schema.so'
    subprocess.run(['cc','-std=c11','-O2','-shared','-fPIC','-I',str(ROOT),'-x','c','-','-o',str(library)],
                   input=src,text=True,check=True)
    api=ctypes.CDLL(str(library))
    for fn, widths in ((api.content,1),(api.step,2),(api.fit_reject,2)):
        fn.argtypes=[ctypes.c_char_p]+[ctypes.c_uint]*widths
        fn.restype=ctypes.c_int
    return api


def wire(step):
    body=bytes((step.kind,step.flags))+b''.join(struct.pack('<BH',t,len(v))+v for t,v in step.fields)
    return struct.pack('<H',2+len(body))+body


def py_ok(operation,*args):
    try:
        operation(*args)
        return True
    except ValueError:
        return False


def verify(directory,paths):
    api=readers(directory)
    image=course_image(paths,encode_song())
    lessons,song=parse_course(image)
    assert song==encode_song()
    at=HEADER.unpack_from(image)[5]
    content=image[32:32+at]
    def parity(data,ok):
        assert bool(api.content(data,len(data)))==py_ok(parse_content,data)==ok
    parity(content,True)
    for length in (0,7,10,71,struct.unpack_from('<H',content,4)[0]-1):
        parity(content[:length],False)
    for pos,val in ((3,ord('X')),(6,0),(7,1),(10,0xff),(11,0xff)):
        data=bytearray(content); data[pos]=val
        parity(bytes(data),False)
    total=0
    raw_fields=Counter()
    complete_fields=Counter()
    compiler=Compiler()
    for f,program in zip(paths,lessons):
        lesson=source.Lesson(str(f))
        assert len(lesson.steps)==len(program)
        for authored, step in zip(lesson.steps,program):
            total+=1
            assert step==compile_step(compiler,lesson,authored,course_scenes)
            assert 'beginners only' not in authored.tags, (f, authored.n)
            assert step.flags==sum(FLAGS[t] for t in authored.tags)
            raw_fields.update(k for k,_ in authored.subs)
            complete_fields.update(k for k,_ in step.fields)
            data=wire(step)
            assert api.step(data,len(data),len(program)),(f,authored.n)
    assert len(lessons) == 30
    for name,tag in [('Robot','ROBOT'),('Hint','HINT'),('OCT+','RIGHT'),('OCT-','LEFT'),('Right','RIGHTTXT'),('Wrong','WRONGTXT')]:
        assert raw_fields[name]==complete_fields[TAG[tag]],name

    def check(step,ok):
        data=wire(step)
        assert py_ok(validate_step,step,8)==bool(api.step(data,len(data),8))==ok,step

    empty=Step(0,0,((TAG['SETUP'],rec(SET['EMPTY'],0)),))
    check(empty,True)
    assert not api.fit_reject(wire(empty),len(wire(empty)),8)
    # A valid visual field lets us test every nested form independently of presentation.
    card=next(step for lesson in lessons for step in lesson if step.kind==1 and step.all('TEXT'))
    base=((TAG['TEXT'],card.all('TEXT')[0]),)
    def test(tag,v,ok=False):
        check(Step(1,0,base+((TAG[tag],v),)),ok)
    for tag,value in (
        ('SETUP',b''),('SETUP',b'\x02\xff\x00'),('SETUP',rec(SET['TRACK'],4)),
        ('SETUP',rec(SET['SONG'],20)),('SETUP',rec(SET['PATTERN'],4,6)),
        ('SETUP',rec(SET['ADD'],3,16,100,0,1,0)),('SETUP',rec(SET['ADD'],3,0,100,0,0,0)),
        ('SETUP',rec(SET['LINES'],2,4,0)),('SETUP',rec(SET['LINES'],1,4,4)),
        ('SETUP',rec(SET['SOUND'],0,b'NO END')),('SETUP',rec(SET['SONGLEN'],17)),
        ('UNTIL',rec(1)*9),('UNTIL',rec(25,b'X\0Y\0')),('UNTIL',rec(19,5,4,0,2,0,0)),
        ('UNTIL',rec(19,6,1,32,2,0,0)),('UNTIL',rec(36,2,0)),('UNTIL',rec(33,7,1)),
        ('UNTIL',rec(39,4,4,1,0)),('RIGHT',b'Go'),('RIGHT',b'Go\0\x02\x01\x08'),
        ('RIGHT',b'Go\0\x02\x04\x00'),('DO',bytes((3,27,0))),('ROBOT',bytes((9,0,0))),
        ('ECHO',b'\x1b'),('PLAY',b'\x01'),('WAIT',b'\x04\x01\x00'),
        ('PAGE',b'\xff'),('DIAL',b'\x02\x02'),('HINT',b'\xff'),('SILENT',b'\x00')):
        test(tag,value)
    test('UNTIL',rec(1)*8,True)
    test('RIGHT',b'Go\0\x02\x01\x07',True)
    check(replace(empty,flags=4),False)
    check(replace(empty,fields=empty.fields*2),False)
    print(f'{len(lessons)} lessons and {total} steps passed both readers. '
          f'{raw_fields["Hint"]} hints, {raw_fields["Robot"]} robot sequences, '
          f'{raw_fields["OCT+"]+raw_fields["OCT-"]} answers. '
          f'{len(image)-32}/81408 payload bytes, including the 1024-byte resume reserve.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lessons',nargs='*',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        verify(Path(temporary),args.lessons or sorted((ROOT/'lessons').glob('[0-9][0-9]-*.md')))

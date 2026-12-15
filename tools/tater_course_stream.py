# SPDX-License-Identifier: GPL-3.0-only
"""The portable C4 directory, bounded step fields, fonts and opaque fit resource.

Teachie Beachie introduced the course kinds and field names. Each fit supplies
the instruction validation and the resource after the two shared font faces.
"""
from dataclasses import dataclass
import struct
import zlib

from tater_course2 import HEADER, RESERVE
from tater_pack import validate_fonts
from tater_scene import default_font


FIELD = dict(TEXT=1, LEFT=2, RIGHT=3, DO=4, UNTIL=5, HINT=6, PLAY=7, ECHO=8,
             WAIT=9, SILENT=10, PAGE=11, FOLLOW=12, SETUP=13, RIGHTTXT=14,
             WRONGTXT=15, LIGHTS=16, ROBOT=17, DIAL=18)


def printable(data):
    return bool(data) and all(32<=x<=126 for x in data)


@dataclass(frozen=True)
class Step:
    kind: int
    flags: int
    fields: tuple

    def all(self, tag):
        return [data for ident,data in self.fields if ident==FIELD[tag]]


def write_transfer(lessons,resource,fit,*,header_version=1,font=None):
    """Pack (number,title,steps) lessons after their fit has validated each step."""
    if not 1<=len(lessons)<=63:
        raise ValueError('course needs 1–63 lessons')
    font=font or default_font()
    payload=bytearray(10+2*len(lessons))
    for index,(number,title,steps) in enumerate(lessons,1):
        title=font.encode(title)
        if number!=index or not 1<=len(steps)<=127 or not printable(title):
            raise ValueError('invalid lesson number, title or step count')
        if len(payload)>65535:
            raise ValueError('lesson directory exceeds 65535 bytes')
        struct.pack_into('<H',payload,10+2*(number-1),len(payload))
        payload.extend(bytes((number,len(steps)))+title+b'\0')
        for step in steps:
            body=bytes((step.kind,step.flags))+b''.join(struct.pack('<BH',tag,len(v))+v for tag,v in step.fields)
            payload.extend(struct.pack('<H',len(body)+2)+body)
    if len(payload)>65535:
        raise ValueError('lesson directory exceeds 65535 bytes')
    font=font.data
    struct.pack_into('<4sHBBH',payload,0,b'T2C4',len(payload),len(lessons),0,len(font))
    payload.extend(font+resource)
    at=len(payload)
    payload.extend(b'\xff'*RESERVE)
    fit=fit.encode('ascii')
    if not 1<=len(fit)<=11 or not printable(fit):
        raise ValueError('fit identity must contain 1–11 printable ASCII bytes')
    if header_version not in (1, 2, 3):
        raise ValueError('unknown course header version')
    return HEADER.pack(b'T2PK',header_version,fit,len(payload),zlib.crc32(payload),at,RESERVE)+payload


def read_transfer(image, validate_step, *, header_versions=(1,)):
    if len(image)<HEADER.size:
        raise ValueError('truncated course transfer')
    magic,version,fit,size,crc,at,reserve = HEADER.unpack_from(image)
    data = image[HEADER.size:]
    if (magic!=b'T2PK' or version not in header_versions or not fit.rstrip(b'\0') or len(data)!=size
            or at+RESERVE!=size or reserve!=RESERVE or data[at:]!=b'\xff'*RESERVE or zlib.crc32(data)!=crc):
        raise ValueError('invalid course header, checksum, or progress reserve')
    return read_content(data[:at],validate_step)


def read_content(content,validate_step,*,supports=None):
    if len(content)<12:
        raise ValueError('truncated course directory')
    magic,font,count,reserved,font_len = struct.unpack_from('<4sHBBH',content)
    first = 10+2*count
    if (magic!=b'T2C4' or not 1<=count<=63 or reserved or not first<=font<=len(content)-font_len):
        raise ValueError('invalid course directory')
    offsets = (*struct.unpack_from(f'<{count}H',content,10), font)
    if offsets[0]!=first:
        raise ValueError('invalid first lesson offset')
    lessons = []
    for number,(i,end) in enumerate(zip(offsets,offsets[1:]),1):
        if i+4>end or end>font or content[i]!=number:
            raise ValueError('invalid lesson bounds or number')
        n=content[i+1]
        title_end=content.find(b'\0',i+2,end)
        if not 1<=n<=127 or title_end<i+3 or not printable(content[i+2:title_end]):
            raise ValueError('invalid lesson name or step count')
        i=title_end+1
        steps=[]
        for _ in range(n):
            if i+4>end:
                raise ValueError('truncated step')
            size,kind,flags=struct.unpack_from('<HBB',content,i)
            stop = i+size
            if size<4 or stop>end:
                raise ValueError('invalid step bounds')
            i+=4
            fields=[]
            while i<stop:
                if i+3>stop:
                    raise ValueError('truncated step field')
                tag, size=struct.unpack_from('<BH',content,i)
                i+=3
                if size>stop-i:
                    raise ValueError('field extends past step')
                fields.append((tag,content[i:i+size]))
                i+=size
            step=Step(kind,flags,tuple(fields))
            validate_step(step,n,supports)
            steps.append(step)
        if i!=end:
            raise ValueError('trailing lesson data')
        lessons.append(steps)
    validate_fonts(content[font:font+font_len])
    return lessons,content[font+font_len:]

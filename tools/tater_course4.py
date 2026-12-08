# SPDX-License-Identifier: GPL-3.0-only
"""Encode TATER's complete course using the pinned Teachie Beachie instruction numbers."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import re
import struct
import sys
import zlib

from tater_course2 import HEADER, RESERVE
from tater_pack import FONT, validate_fonts
from tater_scene import validate_scene

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'reference/teachie-beachie-sloop3/tools'))
import mkcourse as source

TAG = dict(source.TAG, ROBOT=17, DIAL=18)
SET = dict(source.SET, SONGLEN=26, ENTRY=27)
CON = dict(source.CON, DIAL=33, LAYER=34, LIVE_SECTION=35, CHAIN=36, ENTRY=37, SONGMODE=38, DRUMLEVEL=39, FAVORITE=40, SECTION_SAVED=41)
PROP = dict(source.PROP, scale=10, chord=11, **{'arp mode':12, 'arp rate':13, 'arp octave':14})
PAGE = dict(source.L.PAGES)
PAGE.update({'DRUMS GRID':1, 'GRID':1, 'PRESETS':32, 'SECTION':44, 'FX':7, 'SEL':12, 'DLY':18,
             'LFO DEST':14, 'SAVE LAYER':45})
FLAGS = {'beginners only':1, 'connected only':2}
DISPLAYS = {'TEXT','HINT','RIGHTTXT','WRONGTXT'}


def rec(op, *args):
    data = bytes((op,)) + b''.join(a if isinstance(a,bytes) else bytes((a,)) for a in args)
    return bytes((len(data),)) + data


def part(letter):
    return 'ABCD'.index(letter.upper())


def masks(text):
    boxes = [int(s) for s in text.split()]
    if not boxes or not all(1 <= n <= 16 for n in boxes):
        raise ValueError('expected boxes 1–16')
    return sum(1 << b-1 for b in set(boxes)).to_bytes(2, 'little')


class Compiler(source.Pack):
    def clip(self, song, section, bar):
        if song.lower().replace(' ', '-') != 'house-one' or bar is not None and not 0 <= bar < 4:
            raise ValueError('expected HOUSE ONE and a bar from 1 to 4')
        return part(section) + (0 if bar is None else 4*(bar+1))

    def setup(self, text, song):
        output = bytearray()
        for raw in text.split(';'):
            clause = raw.strip().rstrip('.')
            words = clause.lower().split()
            if not words:
                continue
            if words[0] == 'page':
                data = rec(SET['PAGE'], PAGE[' '.join(words[1:]).upper()])
            elif words[0] == 'sections':
                data = b''.join(rec(SET['PATTERN'], part(s), part(s)) for s in words[1:])
            elif words[:2] == ['song','entries']:
                entries = [re.fullmatch(r'([a-d])(\d+)', pair) for pair in words[2:]]
                if not entries or not all(entries):
                    raise ValueError('expected song entries such as A4 B4')
                bars = {int(e[2]) for e in entries}
                if len(bars) != 1:
                    raise ValueError('the shared-bars LINES instruction needs one duration')
                data = rec(SET['LINES'], len(entries), bars.pop(), bytes(part(e[1]) for e in entries))
            elif words[:2] == ['song','length']:
                data = rec(SET['SONGLEN'], int(words[2]))
            elif words[:2] == ['song','entry']:
                data = rec(SET['ENTRY'], int(words[2])-1)
            elif words[:2] == ['song','mode']:
                data = rec(SET['SONGMODE'], {'on':1,'off':0}[words[2]])
            else:
                data = super().setup(clause, song)
            output.extend(data)
        return bytes(output)

    def wait(self, text):
        if text.lower() == "until song ends":
            return bytes((4, 0, 0))
        return super().wait(text)

    def until(self, text):
        return b''.join(self.condition(clause.strip().rstrip('.')) for clause in re.split(r'\band\b', text))

    def condition(self, clause):
        l = clause.lower()
        words = l.split()
        if words[1:] == ['is','favorite']:
            return rec(CON['FAVORITE'], source.TRACK[words[0]])
        if l.startswith('page is '):
            return rec(CON['PAGEIS'], PAGE[clause[8:].upper()])
        m = re.fullmatch(r'(knob [1-4]|algorithm|select|presets) says (\d+)', l)
        if m:
            return rec(CON['DIAL'], source.L.KNOB_NAMES[m[1].upper()], int(m[2]))
        m = re.fullmatch(r'(\S+) layer (locked|unlocked)', l)
        if m:
            return rec(CON['LAYER'], source.L.BTN_NAMES[m[1].upper()], int(m[2]=='locked'))
        if l.startswith('live section is '):
            return rec(CON['LIVE_SECTION'], part(words[-1]))
        if l=='section saved':
            return rec(CON['SECTION_SAVED'])
        if l.startswith('chain is '):
            seq = bytes(part(s) for s in words[2:]) if words[2:]!=['off'] else b''
            return rec(CON['CHAIN'], len(seq), seq)
        if l.startswith('song mode is '):
            return rec(CON['SONGMODE'], {'on':1,'off':0}[words[-1]])
        if l.startswith('song entry is '):
            return rec(CON['ENTRY'], int(words[-1])-1)
        m = re.fullmatch(r'song entry (\d+) (?:is section ([a-d])|has (\d+) bars?)', l)
        if m:
            return rec(CON['LINEPAT'] if m[2] else CON['LINEBARS'], int(m[1])-1, part(m[2]) if m[2] else int(m[3]))
        m = re.fullmatch(r'(recorded )?song has (\d+) entr(?:y|ies)( or more)?', l)
        if m:
            return rec(CON['NUM'], 18 if m[1] else source.NUM['LINES'],0,0,
                       source.CMP['at least' if m[3] else 'is'],source.i16(int(m[2])))
        m = re.fullmatch(r'(.+) is (normal|ghost|soft|hard) in box(?:es)? ([\d ]+)', l)
        if m:
            return rec(CON['DRUMLEVEL'], source.L.PADS.index(m[1].upper()),
                       ('normal','ghost','soft','hard').index(m[2]), masks(m[3]))
        m = re.fullmatch(r'(bass|lead|chords|drums) (scale|chord|arp mode|arp rate|arp octave) is (\d+)', l)
        if m:
            return rec(CON['NUM'],source.NUM['TRK'],source.TRACK[m[1]],PROP[m[2]],source.CMP['is'],source.i16(int(m[3])))
        return super().until(clause)


def moves(text, phrases):
    result = bytearray()
    if text.upper().startswith("TURN ") and text[5:].upper() in source.L.KNOB_NAMES:
        return bytes((source.DO["TURN"],source.L.KNOB_NAMES[text[5:].upper()],0))
    for op in source.L.parse_do(text, phrases):
        verb = op[0]
        if verb == 'wait':
            ticks = round(op[1]*100)
            if ticks <= 0 or ticks > 65535:
                raise ValueError('pause outside 0.01–655.35 seconds')
            result.extend(bytes((9,))+struct.pack('<H',ticks))
        elif verb == 'answer':
            result.extend((11, {'left':0,'right':1}[op[1]], 0))
        elif verb in ('idle','letgo'):
            result.extend((10 if verb=='idle' else 8, 0, 0))
        elif verb == 'turn':
            if not 0 < abs(op[2]) <= 127:
                raise ValueError('turn needs 1–127 detents')
            result.extend((source.DO['TURN'],op[1],op[2]&255))
        else:
            result.extend((source.DO[verb.upper()], 255 if op[1] is None else op[1], 0))
    return bytes(result)


def performance(text, phrases, *, timed):
    words = text.replace(',', ' ').split()
    speed = next((int(source.L.SPEED[w.lower()]*100) for w in words if w.lower() in source.L.SPEED),38)
    keys = bytes(source.L.keys_of(' '.join(w for w in words if w.lower() not in source.L.SPEED), phrases))
    return bytes((speed,))+keys if timed else keys


@dataclass(frozen=True)
class Step:
    kind: int
    flags: int
    fields: tuple

    def all(self, tag):
        return [data for ident,data in self.fields if ident==TAG[tag]]


def compile_step(compiler, lesson, step, render):
    # The pinned reader adds Teachie Beachie's direction glyph. The fitter's
    # scene compiler derives that glyph from the authored gestures itself.
    def plain(text):
        return re.sub(r' ([{}|])\]', ']', text)
    subs = [(k,plain(v)) for k,v in step.subs]
    scenes = render(step.kind, plain(step.text), subs)
    if set(scenes)-DISPLAYS:
        raise ValueError('unknown scene variant')
    unused = {k:list(v) for k,v in scenes.items()}
    fields = []
    def field(tag, data):
        fields.append((TAG[tag], bytes(data)))
    def display(tag):
        if tag not in unused or not unused[tag]:
            raise ValueError(f'missing compiled {tag} scene')
        field(tag,unused[tag].pop(0))

    kind = step.kind.lower()
    if kind == 'setup':
        field('SETUP',compiler.setup(step.text,'house-one'))
    elif kind == 'wait':
        field('WAIT',compiler.wait(step.text))
    elif kind in ('play','echo'):
        field(kind.upper(),performance(step.text,lesson.phrases,timed=kind=='play'))
    else:
        display('TEXT')
    for key, text in subs:
        if key in ('OCT-','OCT+'):
            label,_,effect = text.partition('→')
            field('LEFT' if key=='OCT-' else 'RIGHT', source.s0(label.strip())+compiler.effect(effect.strip(),'house-one'))
        elif key in ('Do','Robot'):
            field(key.upper(), moves(text,lesson.phrases))
        elif key == 'Until':
            field('UNTIL',compiler.until(text))
        elif key in ('Hint','Right','Wrong'):
            display({'Hint':'HINT','Right':'RIGHTTXT','Wrong':'WRONGTXT'}[key])
        elif key in ('Play','Echo','Follow','Lights'):
            field(key.upper(),performance(text,lesson.phrases,timed=key=='Play'))
        elif key == 'Wait':
            field('WAIT',compiler.wait(text))
        elif key == 'Keys' and text == 'silent':
            field('SILENT',b'')
        elif key == 'Page':
            field('PAGE',bytes((PAGE[text.upper()],)))
        elif key == 'Dial':
            m=re.fullmatch(r'(.+) says (\d+)',text,re.I)
            if not m:
                raise ValueError('dial needs an encoder and value')
            field('DIAL',bytes((source.L.KNOB_NAMES[m[1].upper()],int(m[2]))))
        else:
            raise ValueError(f'unknown authored field {key}: {text}')
    if any(unused.values()):
        raise ValueError('extra unconsumed scene')
    if step.tags-FLAGS.keys():
        raise ValueError(f'unsupported step tags {step.tags-FLAGS.keys()}')
    return Step(source.KIND[kind],sum(FLAGS[t] for t in step.tags),tuple(fields))


def course_image(paths, song, fit='sloop-2.8.5'):
    from tater_course_scenes import course_scenes
    compiler = Compiler()
    payload = bytearray(10+2*len(paths))
    if not 1 <= len(paths) <= 63:
        raise ValueError('course needs 1–63 lessons')
    for n,path in enumerate(paths,1):
        lesson = source.L.Lesson(str(path))
        if lesson.number!=n or not 1<=len(lesson.steps)<=127:
            raise ValueError(f'{path}: invalid number or step count')
        struct.pack_into('<H',payload,10+2*(n-1),len(payload))
        payload.extend(bytes((n,len(lesson.steps)))+source.s0(lesson.title))
        for s in lesson.steps:
            try:
                step = compile_step(compiler, lesson, s, course_scenes)
                validate_step(step,len(lesson.steps))
                body = bytes((step.kind,step.flags)) + b''.join(struct.pack('<BH',k,len(v))+v for k,v in step.fields)
                payload.extend(struct.pack('<H',len(body)+2)+body)
            except (ValueError, KeyError, IndexError, TypeError, AttributeError, struct.error, source.Cant, source.L.Bad) as error:
                raise ValueError(f'{path}, step {s.n}: {error}') from error
    font = FONT.read_bytes()
    struct.pack_into('<4sHBBH',payload,0,b'T2C4',len(payload),len(paths),0,len(font))
    payload.extend(font+song)
    at = len(payload)
    payload.extend(b'\xff'*RESERVE)
    if len(payload)>81408:
        raise ValueError(f'course exceeds a sample slot by {len(payload)-81408} bytes')
    image = HEADER.pack(b'T2PK',1,fit.encode('ascii'),len(payload),zlib.crc32(payload),at,RESERVE)+payload
    parse_course(image)
    return image


def parse_course(image):
    if len(image)<HEADER.size:
        raise ValueError('truncated course transfer')
    magic,version,fit,size,crc,at,reserve = HEADER.unpack_from(image)
    data = image[HEADER.size:]
    if (magic!=b'T2PK' or version!=1 or not fit.rstrip(b'\0') or len(data)!=size or size>81408
            or at+RESERVE!=size or reserve!=RESERVE or data[at:]!=b'\xff'*RESERVE or zlib.crc32(data)!=crc):
        raise ValueError('invalid course header, checksum, or progress reserve')
    return parse_content(data[:at])


def parse_content(content, *, supports=None):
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


def printable(data):
    return bool(data) and all(32<=x<=126 for x in data)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def opgrams(data):
    i=0
    while i<len(data):
        size=data[i]
        require(0<size<=len(data)-i-1, 'invalid nested instruction length')
        yield data[i+1:i+1+size]
        i+=size+1


# Shared with the native preflight, matching the opcode numbers above.
def _schemas():
    header=(ROOT/'player/course4_words.h').read_text()
    return {tag:re.findall(r'"([A-Za-z0-9]*)"', re.search(r'^#define TC4_'+key+'_ARGS (.+)$',header,re.M)[1])
            for tag,key in [(TAG['SETUP'],'SET'),(TAG['UNTIL'],'CON')]}
SCHEMAS = None


def validate_op(tag, record, supports):
    global SCHEMAS
    if SCHEMAS is None:
        SCHEMAS=_schemas()
    opcode,*_ = record
    schemas = SCHEMAS[tag]
    require(0<opcode<len(schemas),'unknown target instruction')
    shape=schemas[opcode]
    a=record[1:]
    i=0
    for token in shape:
        if token=='S':
            require(i<len(a) and a[-1]==0 and printable(a[i:-1]),'invalid instruction text')
            i=len(a)
        elif token=='L':
            require(i==0 and len(a)>=3 and a[0]==len(a)-2 and 1<=a[0]<=16 and 1<=a[1]<=64
                    and all(x<4 for x in a[2:]),'invalid song entries')
            i=len(a)
        elif token=='C':
            require(1<=len(a)<=17 and a[0]==len(a)-1 and all(x<4 for x in a[1:]),'invalid section chain')
            i=len(a)
        elif token=='N':
            require(len(a)==6 and a[0]<=18 and a[3]<=6,'invalid numerical condition')
            what,track,param=a[:3]
            if what in (5,6) or 7<=what<=13:
                require(track<4,'invalid track')
            else:
                require(track==0,'unexpected numerical track operand')
            limit=14 if what==5 else 41 if what==6 else 0
            require(param<=limit and not (what==6 and param==32),'invalid numerical parameter')
            i=len(a)
        elif token in 'MH':
            require(i+2<=len(a) and any(a[i:i+2]),'invalid two-byte operand')
            i+=2
        else:
            require(i<len(a),'truncated instruction arguments')
            x=a[i]
            limits={'t':3,'b':1,'e':6,'d':15,'k':13,'v':127,'s':3,'c':19,'m':15,
                    'p':11,'a':8,'j':2,'u':255,'l':15}
            if token=='P':
                ok=x<=35 or x in (44,45)
            elif token=='q':
                ok=x==255 or x<=(15 if a[0]==3 else 127)
            elif token=='n':
                ok=1<=x<=64
            elif token=='i':
                ok=1<=x<=16
            else:
                ok=x<=limits[token]
            require(ok,'instruction operand outside target domain')
            i+=1
    require(i==len(a),'unexpected instruction bytes')
    if tag==TAG['SETUP'] and opcode==SET['ADD']:
        require(a[1] != 255, 'a written note must be concrete')
    if supports is not None:
        require(supports(tag,record),'unsupported fit instruction')


def validate_step(step, count, supports=None):
    require(0<=step.kind<=9 and not step.flags & ~3,'invalid step kind or flags')
    seen=Counter()
    for tag,v in step.fields:
        seen[tag]+=1
        require(tag in TAG.values() and (tag==TAG['HINT'] or seen[tag]==1),'unknown or duplicate field')
        if tag in (1,6,14,15):
            require(bool(v),'missing scene')
            validate_scene(v,version=4)
        elif tag in (2,3):
            end=v.find(b'\0')
            require(end>0 and printable(v[:end]),'invalid answer label')
            for op in opgrams(v[end+1:]):
                if op[0]==1:
                    require(len(op)==2 and op[1]<count,'jump outside lesson')
                elif op[0] in (2,3):
                    require(len(op)==1,'invalid answer effect')
                elif op[0]==4:
                    require(len(op)>1,'missing setup effect')
                    for action in opgrams(op[1:]):
                        validate_op(TAG['SETUP'],action,supports)
                else:
                    raise ValueError('unknown answer effect')
        elif tag in (4,17):
            require(v and not len(v)%3,'invalid gesture list')
            for op,ident,amount in zip(v[::3],v[1::3],v[2::3]):
                if op==6: ok=ident<=6
                elif op==9: ok=bool(ident or amount)
                else:
                    ok=(amount==0 and (op in (1,2) and ident<14 or op in (3,4,5) and ident<27
                        or op==7 and (ident<27 or ident==255) or op in (8,10) and ident==0 or op==11 and ident<=1))
                require(ok,'invalid panel gesture')
        elif tag in (5,13):
            require(bool(v),'empty condition or setup')
            for op in opgrams(v):
                validate_op(tag,op,supports)
        elif tag in (7,8,12,16):
            keys = v[1:] if tag==7 else v
            require(keys and len(keys)<=255 and all(k<27 for k in keys) and (tag!=7 or v[0]),'invalid key phrase')
        elif tag==9:
            require(len(v)==3 and v[0]<=4,'invalid wait')
            amount=int.from_bytes(v[1:],'little')
            require((amount>0 if v[0]<3 else amount==0 if v[0]==4 else True),'invalid wait duration')
        elif tag==10:
            require(not v,'invalid silent field')
        elif tag==11:
            require(len(v)==1 and (v[0]<=35 or v[0] in (44,45)), 'invalid page')
        elif tag==18:
            require(len(v)==2 and v[0]<=6 and v[1]<=127,'invalid displayed dial')
    expected={0:13,7:9,8:7,9:8}.get(step.kind,1)
    require(expected in seen,'missing main step field')
    require(not (18 in seen and (5 not in seen or 11 not in seen)), 'a guarded dial requires a target and page')

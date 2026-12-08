# SPDX-License-Identifier: GPL-3.0-only
"""SLOOP course author vocabulary and its compact instruction operands.

Adapted from Teachie Beachie's tools/mkcourse.py and tutorial/tp/lesson.py,
in the SLOOP and Felucca FM-1 firmware lineage. The fit supplies four-track
song clips and native extensions in its complete-course compiler.
"""
import re
import struct

from tater_author import Lesson as AuthoredLesson
from tater_pack import BUTTONS, KNOBS

TRACK = dict(bass=0, lead=1, chords=2, drums=3)
BTN_NAMES = {name:i for i,name in enumerate(BUTTONS)}
KNOB_NAMES = {name:i for i,name in enumerate(KNOBS)}

WHITE = [k for k in range(27) if (53 + k) % 12 in (0, 2, 4, 5, 7, 9, 11)]
BLACK = [k for k in range(27) if k not in WHITE]
PADS = ["KICK", "KICK2", "SNARE", "CLAP", "HAT", "OPEN", "PEDAL", "RIM", "SNR 2", "TOM L", "TOM H", "CRASH", "RIDE", "SHAKE", "CONGA", "BELL"]
PAGES = dict(TRACKS=0, STEPS=1, OSC=2, FILTER=3, VOICE=4, ENV=5, **{"ENV 2": 6}, SENDS=7, KIT=8, GLOBAL=9, SONG=10, LFO=11, KEY=12, ARP=13,
             **{"LFO 2": 14}, MASTER=15, PLUS=16, **{"ARP 2": 17}, DELAY=18, **{"DRUM SOUND": 19, "KEY 2": 20}, MIDI=21, **{"MIDI 2": 22}, NOTES=23,
             **{"LFO 3": 24}, INSERT=25, **{"INSERT MIX": 26}, SLICER=27, YOURS=28, TEXTURE=29, **{"TEXTURE 2": 30, "SONG 2": 31}, SOUNDS=32, REVERB=33, REC=34,
             PATTERN=35, PROJECT=44)
VALUE = dict(ATK=8, DEC=9, SUS=10, REL=11, EFLT=12, EPIT=13, ESHP=14, TRIM=15, LRATE=16, LWAVE=17, LPHASE=18, LFADE=19, LPIT=20, LFLT=21, LSHP=22, LAMP=23,
             LSYNC=24, LTRIG=25, LPOL=26, ESYNC=27, VOICE=28, GLIDE=29, GLMODE=30, PRIO=31, DETUNE=33, FTYPE=34, DIST=35, INSERT=36, IA=37, IB=38, IC=39,
             IMIX=40, SLICER=41, **{"E%d" % i: i for i in range(8)})
INSERTS = ["OFF", "SOFT", "HARD", "FOLD", "FUZZ", "CRUSH", "PHASR", "FLANG", "CHOR"]
SPEED = dict(slow=0.5, fast=0.075)

KIND = dict(setup=0, card=1, big=2, strip=3, **{"strip top": 4, "strip corner": 5}, reply=6, wait=7, play=8, echo=9)

TAG = dict(TEXT=1, LEFT=2, RIGHT=3, DO=4, UNTIL=5, HINT=6, PLAY=7, ECHO=8, WAIT=9, SILENT=10, PAGE=11, FOLLOW=12, SETUP=13, RIGHTTXT=14, WRONGTXT=15, LIGHTS=16)

EFF = dict(GOTO=1, RIGHT=2, WRONG=3, SETUP=4)

DO = dict(PRESS=1, HOLD=2, TAP=3, LONG=4, KHOLD=5, TURN=6, ANY=7, LETGO=8)

SET = dict(NEW=1, SONG=2, PATTERN=3, EMPTY=4, STEPS=5, ADD=6, TRACK=7, TEMPO=8, SWING=9, PAGE=10, PLAY=11, STOP=12, MUTE=13, SOLO=14, UNMUTE=15,
           SOUND=16, LEVEL=17, PICK=18, KEY=19, FILLEMPTY=20, LINES=21, SONGMODE=22, MFILT=23, SEND=24, RECOFF=25)

CON = dict(PLAYING=1, STOPPED=2, RECORDING=3, NOTREC=4, ARMED=5, SONGPLAY=6, SONGREC=7, FILLON=8, PUNCHON=9, NOMUTE=10, NOSOLO=11, TRACKIS=12, PAGEIS=13,
           MUTED=14, SOLOED=15, HAS=16, HASNO=17, EMPTY=18, NUM=19, SOUNDCHG=20, SOUNDIS=21, INSERT=22, ONPAT=23, PATHAS=24, SAYS=25, SAYSONLY=26,
           PRESSED=27, TWICE=28, TURNED=29, LINEPAT=30, LINEBARS=31, PICKED=32)

NUM = dict(TEMPO=0, SWING=1, MFILT=2, DUST=3, DUCK=4, TRK=5, VALUE=6, NOTES=7, LONGEST=8, SOFTEST=9, LOUDEST=10, FILLS=11, HARD=12, SOFT=13, PATTERNS=14, TRACKS=15, LINES=16, PLAYED=17)

PROP = dict(level=0, pan=1, chorus=2, delay=3, reverb=4, filter=5, steps=6, swing=7, quant=8, gate=9)

CMP = {"above": 0, "below": 1, "is": 2, "is not": 3, "at least": 4, "at most": 5, "changed": 6}

WAIT = dict(second=0, bar=1, beat=2, until=3)

class Cant(Exception): pass

def s0(text): return text.encode("ascii") + b"\0"

def rec(num, *vals): body = bytes([num]) + b"".join(v if isinstance(v, bytes) else bytes([v & 255]) for v in vals); return bytes([len(body)]) + body

def mask(boxes):
    if any(b > 15 for b in boxes): raise Cant("a box past 16")
    m = sum(1 << b for b in set(boxes)); return bytes([m & 255, m >> 8])

def i16(v): return struct.pack("<h", int(round(v)))

class Bad(Exception): pass

def key_of(word):
    """a key by its note name (F3 .. G5); None if the word is no note"""
    m = re.fullmatch(r"([A-G])(#?)(\d)", word.upper())
    if not m: return None
    midi = 12 * (int(m.group(3)) + 1) + "C D EF G A B".index(m.group(1)) + (1 if m.group(2) else 0)
    if not 53 <= midi <= 79: raise Bad("%s is not one of the FM-1's keys (F3 to G5)" % word)
    return midi - 53

def midi_of(word):
    """a note of any octave by its name (A2, C#4): its MIDI number, or None"""
    m = re.fullmatch(r"([A-G])(#?)(-?\d)", word.upper())
    return 12 * (int(m.group(3)) + 1) + "C D EF G A B".index(m.group(1)) + (1 if m.group(2) else 0) if m else None

def keys_of(text, phrases=None):
    """the keys a few words name: note names, "box 1 5 9", "white key 3", "black 2" (the second black key from the left),
    "pad SNARE", or a phrase by its name"""
    out, mode = [], None
    for w in text.replace(",", " ").split():
        u = w.upper()
        if phrases and u in phrases: out += phrases[u]; continue
        if u == "BLACK": mode = "black"; continue
        if u in ("KEY", "KEYS") and mode == "black": continue
        if u in ("BOX", "BOXES", "KEY", "KEYS", "WHITE"): mode = "white"; continue
        if u == "PAD": mode = "pad"; continue
        if mode == "pad":
            if u == "SNR": continue
            if u not in PADS: raise Bad("no drum sound called %s" % w)
            out.append(WHITE[PADS.index(u)]); continue
        k = key_of(w)
        if k is not None: out.append(k); continue
        if u.isdigit() and mode == "white" and 1 <= int(u) <= 16: out.append(WHITE[int(u) - 1]); continue
        if u.isdigit() and mode == "black" and 1 <= int(u) <= 11: out.append(BLACK[int(u) - 1]); continue
        raise Bad("not a key: %s (in \"%s\")" % (w, text))
    return out

def parse_do(text, phrases=None):
    """"hold SEQ, tap box 1 5 9 13" -> [("hold", button), ("tap", key), ...]"""
    ops = []
    for clause in re.split(r",|\bthen\b", text):
        c = clause.strip()
        if not c: continue
        w = c.split(); verb, rest = w[0].lower(), " ".join(w[1:])
        def button(name):
            name = name.upper().replace("−", "-")
            if name not in BTN_NAMES: raise Bad("no button called %s (in \"%s\")" % (name, text))
            return BTN_NAMES[name]
        if verb == "press":
            times = 2 if rest.lower().endswith(" twice") else 1
            ops += [("press", button(rest[:-6] if times == 2 else rest))] * times
        elif verb == "hold" and rest.upper().replace("−", "-") in BTN_NAMES: ops.append(("hold", button(rest)))
        elif verb in ("tap", "play"):
            if rest.lower() in ("any key", "a key"): ops.append(("any", None))
            elif rest.lower().endswith(" or any key"): ops.append(("any", keys_of(rest[:-11], phrases)[0]))
            else: ops += [("tap", k) for k in keys_of(rest, phrases)]
        elif verb == "long": ops += [("long", k) for k in keys_of(rest, phrases)]            # a key held about a second
        elif verb == "hold": ops += [("khold", k) for k in keys_of(rest, phrases)]           # a key kept down, as a button is
        elif verb == "turn":
            m = re.match(r"(.+?)\s+(left|right)(?:\s+(\d+))?$", rest, re.I)
            if not m or m.group(1).upper() not in KNOB_NAMES: raise Bad("a turn is written \"turn KNOB 1 right\" or \"turn SELECT left 5\" (in \"%s\")" % text)
            ops.append(("turn", KNOB_NAMES[m.group(1).upper()], (1 if m.group(2).lower() == "right" else -1) * int(m.group(3) or 1)))
        elif verb == "let": ops.append(("letgo", None))
        elif verb == "idle": ops.append(("idle", None))
        elif verb == "wait": ops.append(("wait", float(w[1])))
        elif verb == "answer": ops.append(("answer", w[1].lower()))
        else: raise Bad("I don't know how to \"%s\" (in \"%s\")" % (c, text))
    return ops

def boxes(text): return [int(x) - 1 for x in re.findall(r"\d+", text)]

def parse_setup(text):
    """"song HOUSE ONE section A, 1 bar; drums empty; track drums; stop" -> [(what, ...)]"""
    out = []
    for clause in text.split(";"):
        c = clause.strip().rstrip("."); l = c.lower(); w = l.split()
        if not c: continue
        if w[0] == "song" and "section" in w:
            m = re.match(r"song (.+?),? section ([a-d])(?:,? (?:the )?(?:first|1) bar|,? bar (\d))?$", l)
            if not m: raise Bad("a song is written \"song HOUSE ONE section A\" (and \", 1 bar\" for its first bar only); found \"%s\"" % c)
            bar = int(m.group(3)) - 1 if m.group(3) else 0 if "bar" in l.split("section")[1] else None
            out.append(("song", m.group(1).replace(" ", "-"), m.group(2).upper(), bar))
        elif w[0] == "pattern" and "section" in w:
            m = re.match(r"pattern (\d):? (?:from )?section ([a-d])(?:,? (?:the )?(?:first|1) bar)?$", l)
            if not m: raise Bad("written \"pattern 2: section C\"; found \"%s\"" % c)
            out.append(("pattern", int(m.group(1)) - 1, m.group(2).upper(), 0 if "bar" in l else None))
        elif w[0] == "new" and w[1] == "project": out.append(("new",))
        elif w[0] == "patterns":                                                  # "patterns A B C D": pattern 1 from section A, 2 from B ...
            out += [("pattern", i, x.upper(), 0 if "bar" in l else None) for i, x in enumerate(x for x in w[1:] if x in "abcd")]
        elif l.startswith("song lines "): out.append(("lines", [(int(x) - 1) for x in w[2:] if x.isdigit()], int(re.search(r"(\d+) bars? each", l).group(1)) if "each" in l else 4))
        elif l in ("song mode on", "song mode off"): out.append(("songmode", w[2] == "on"))
        elif w[0] == "key": out.append(("key", w[1].upper(), w[2] if len(w) > 2 else "minor"))
        elif l == "fill empty tracks": out.append(("fill",))
        elif w[0] == "pick":
            what = c[5:].strip().upper()
            if what not in PADS: raise Bad("no drum sound called %s" % what)
            out.append(("pick", PADS.index(what)))
        elif l.startswith("master filter "): out.append(("mfilt", int(w[2])))
        elif w[0] in ("play", "stop"): out.append((w[0],))
        elif w[0] == "track" and w[1] in TRACK: out.append(("track", TRACK[w[1]]))
        elif w[0] == "tempo": out.append(("tempo", float(w[1])))
        elif w[0] == "swing": out.append(("swing", int(w[1])))
        elif w[0] == "page":
            name = c[5:].strip().upper()
            if name not in PAGES: raise Bad("no page called %s" % name)
            out.append(("page", name))
        elif w[0] in ("mute", "solo"): out.append((w[0], [TRACK[x] for x in w[1:]]))
        elif w[0] == "unmute": out.append(("unmute",))
        elif w[0] == "rec" and w[1] == "off": out.append(("rec off",))
        elif w[0] in TRACK:
            t = TRACK[w[0]]; rest = " ".join(w[1:])
            if rest == "empty": out.append(("empty", t))
            elif re.match(r"(\d+) boxes$", rest): out.append(("steps", t, int(w[1])))
            elif rest.startswith("sound "): out.append(("sound", t, c.split(None, 2)[2].upper()))
            elif rest.startswith("level "): out.append(("level", t, int(w[2])))
            elif re.match(r"(delay|reverb|chorus) \d+$", rest): out.append(("send", t, w[1], int(w[2])))
            elif rest.startswith("fill ") and " on " in rest:
                what, where = c.split(None, 2)[2].rsplit(" on ", 1); what = what.strip().upper()
                if what not in PADS: raise Bad("no drum sound called %s" % what)
                out.append(("add", t, PADS.index(what), boxes(where), 1))
            elif " on " in rest:
                what, where = c.split(None, 1)[1].rsplit(" on ", 1); what = what.strip().upper()
                if t == TRACK["drums"]:
                    if what not in PADS: raise Bad("no drum sound called %s" % what)
                    out.append(("add", t, PADS.index(what), boxes(where)))
                else:
                    m = re.fullmatch(r"([A-G]#?)(\d)", what)
                    if not m: raise Bad("a note is written like A2 or C#4; found \"%s\"" % what)
                    out.append(("add", t, 12 * (int(m.group(2)) + 1) + "C D EF G A B".index(m.group(1)[0]) + (1 if "#" in m.group(1) else 0), boxes(where)))
            else: raise Bad("I can't read the setup \"%s\"" % c)
        else: raise Bad("I can't read the setup \"%s\"" % c)
    return out

def Lesson(path):
    return AuthoredLesson(path, keys_of)


class Pack:
    def setup(self, text, song):
        out = b""
        for op in parse_setup(text):
            o = op[0]
            if o == "new": out += rec(SET["NEW"])
            elif o == "song": out += rec(SET["SONG"], self.clip(op[1], op[2], op[3]))
            elif o == "pattern": out += rec(SET["PATTERN"], op[1], self.clip(song, op[2], op[3]))
            elif o == "empty": out += rec(SET["EMPTY"], op[1])
            elif o == "steps": out += rec(SET["STEPS"], op[1], op[2])
            elif o == "add": out += rec(SET["ADD"], op[1], op[2], 112 if op[1] == TRACK["drums"] else 100, op[4] if len(op) > 4 else 0, mask(op[3]))
            elif o == "track": out += rec(SET["TRACK"], op[1])
            elif o == "tempo": out += rec(SET["TEMPO"], struct.pack("<H", int(round(op[1] * 10))))
            elif o == "swing": out += rec(SET["SWING"], op[1])
            elif o == "page": out += rec(SET["PAGE"], PAGES[op[1]])
            elif o in ("play", "stop"): out += rec(SET[o.upper()])
            elif o in ("mute", "solo"): out += rec(SET[o.upper()], sum(1 << t for t in op[1]))
            elif o == "unmute": out += rec(SET["UNMUTE"])
            elif o == "sound": out += rec(SET["SOUND"], op[1], s0(op[2]))
            elif o == "level": out += rec(SET["LEVEL"], op[1], round(op[2] * 127 / 100))
            elif o == "pick": out += rec(SET["PICK"], op[1])
            elif o == "key": out += rec(SET["KEY"], "C C#D D#E F F#G G#A A#B ".index(op[1].ljust(2)) // 2, 2 if op[2].startswith("min") else 1)
            elif o == "fill": out += rec(SET["FILLEMPTY"])
            elif o == "lines": out += rec(SET["LINES"], len(op[1]), op[2], bytes(op[1]))
            elif o == "songmode": out += rec(SET["SONGMODE"], int(op[1]))
            elif o == "mfilt": out += rec(SET["MFILT"], op[1])
            elif o == "send": out += rec(SET["SEND"], op[1], dict(chorus=0, delay=1, reverb=2)[op[2]], round(op[3] * 127 / 100))
            elif o == "rec off": out += rec(SET["RECOFF"])
            else: raise Cant("setup: %s" % (op,))
        return out

    def until(self, text):
        out = b""
        for clause in re.split(r"\band\b", text):
            c = clause.strip().rstrip("."); l = c.lower(); w = l.split()
            if not c: continue
            t = TRACK.get(w[0]); rest = " ".join(w[1:]) if t is not None else l
            def num(what, a, b, rest):
                m = re.match(r"(above|below|is not|is|at least|at most)\s+(-?[\d.]+)$", rest)
                if m: return rec(CON["NUM"], what, a, b, CMP[m.group(1)], i16(float(m.group(2)) * (10 if what in (NUM["LONGEST"],) else 1)))
                if rest in ("changed", "has changed"): return rec(CON["NUM"], what, a, b, CMP["changed"], i16(0))
                raise Cant("until: %s" % c)
            simple = {"playing": "PLAYING", "stopped": "STOPPED", "recording": "RECORDING", "not recording": "NOTREC", "rec ready": "ARMED", "song playing": "SONGPLAY",
                      "song recording": "SONGREC", "fill on": "FILLON", "punch on": "PUNCHON", "nothing muted": "NOMUTE", "nothing solo": "NOSOLO"}
            if l in simple: out += rec(CON[simple[l]])
            elif l.startswith("says only "): out += rec(CON["SAYSONLY"], s0(c[10:].strip().upper()))
            elif l.startswith("says "): out += rec(CON["SAYS"], s0(c[5:].strip().upper()))
            elif re.match(r"song line (\d+) is pattern (\d)$", l): out += rec(CON["LINEPAT"], int(w[2]) - 1, int(w[5]) - 1)
            elif re.match(r"song line (\d+) has (\d+) bars$", l): out += rec(CON["LINEBARS"], int(w[2]) - 1, int(w[4]))
            elif l.startswith("track is ") and w[2] in TRACK: out += rec(CON["TRACKIS"], TRACK[w[2]])
            elif l.startswith("page is "): out += rec(CON["PAGEIS"], PAGES[c[8:].strip().upper()])
            elif re.match(r"played (\d+) keys?$", l): out += rec(CON["NUM"], NUM["PLAYED"], 0, 0, CMP["at least"], i16(int(w[1])))
            elif w[0] == "pressed" and w[-1] == "twice": out += rec(CON["TWICE"], BTN_NAMES[" ".join(c.split()[1:-1]).upper()])
            elif w[0] == "pressed": out += rec(CON["PRESSED"], BTN_NAMES[c[8:].strip().upper()])
            elif w[0] == "turned": out += rec(CON["TURNED"], KNOB_NAMES[c[7:].strip().upper()])
            elif l.startswith("tempo "): out += num(NUM["TEMPO"], 0, 0, l[6:])
            elif l.startswith(("swing ", "dust ", "duck ")): out += num(NUM[w[0].upper()], 0, 0, " ".join(w[1:]))
            elif l.startswith("master filter "): out += num(NUM["MFILT"], 0, 0, " ".join(w[2:]))
            elif l.startswith("song has "): out += num(NUM["LINES"], 0, 0, re.sub(r"(\d+) lines? or more", r"at least \1", l[9:]))
            elif re.match(r"(\d+) (patterns|tracks) or more$", l): out += rec(CON["NUM"], NUM[w[1].upper()], 0, 0, CMP["at least"], i16(int(w[0])))
            elif t is None: raise Cant("until: %s" % c)
            elif rest in ("is muted", "is not muted"): out += rec(CON["MUTED"], t, int("not" not in rest))
            elif rest in ("is solo", "is not solo"): out += rec(CON["SOLOED"], t, int("not" not in rest))
            elif rest == "is empty": out += rec(CON["EMPTY"], t)
            elif t == TRACK["drums"] and rest.startswith("picked "): out += rec(CON["PICKED"], PADS.index(rest[7:].strip().upper()))   # the drum that boxes write
            elif re.match(r"has nothing on box", rest): out += rec(CON["HASNO"], t, 255, mask(boxes(rest)))
            elif re.match(r"has (\d+) notes? or more$", rest): out += rec(CON["NUM"], NUM["NOTES"], t, 0, CMP["at least"], i16(int(rest.split()[1])))
            elif re.match(r"has (\d+) notes? or fewer$", rest): out += rec(CON["NUM"], NUM["NOTES"], t, 0, CMP["at most"], i16(int(rest.split()[1])))
            elif re.match(r"has (\d+) (fill|hard|soft) notes? or more$", rest):
                out += rec(CON["NUM"], NUM[dict(fill="FILLS", hard="HARD", soft="SOFT")[rest.split()[2]]], t, 0, CMP["at least"], i16(int(rest.split()[1])))
            elif re.match(r"(longest|softest|loudest) note ", rest): out += num(NUM[w[1].upper()], t, 0, " ".join(w[3:]))
            elif rest.startswith("has no ") and " on box" in rest:
                what, where = rest[7:].split(" on box", 1); out += rec(CON["HASNO"], t, PADS.index(what.strip().upper()), mask(boxes(where)))
            elif rest.startswith("has no "):
                what = rest[7:].strip().upper(); out += rec(CON["HASNO"], t, PADS.index(what) if what in PADS else 255, mask(range(16)))
            elif rest.startswith("has ") and " on box" in rest:
                what, where = rest[4:].split(" on box", 1); what = what.strip().upper()
                note = PADS.index(what) if what in PADS else 255 if what in ("NOTES", "A NOTE", "NOTE") else midi_of(what)
                if note is None: raise Cant("until: %s" % c)
                out += rec(CON["HAS"], t, note, mask(boxes(where)))
            elif rest.startswith("sound is not "): out += rec(CON["SOUNDIS"], t, 1, s0(c.split(None, 4)[4].upper()))
            elif rest.startswith("sound is "): out += rec(CON["SOUNDIS"], t, 0, s0(c.split(None, 3)[3].upper()))
            elif rest in ("sound changed", "sound has changed"): out += rec(CON["SOUNDCHG"], t)
            elif re.match(r"on pattern (\d)$", rest): out += rec(CON["ONPAT"], t, int(rest[-1]) - 1)
            elif re.match(r"pattern (\d) has notes$", rest): out += rec(CON["PATHAS"], t, int(rest.split()[1]) - 1, 1)
            elif re.match(r"pattern (\d) is empty$", rest): out += rec(CON["PATHAS"], t, int(rest.split()[1]) - 1, 0)
            elif rest.startswith("insert is"): out += rec(CON["INSERT"], t, INSERTS.index(rest.split()[-1].upper()), int(" not " in rest))
            elif w[1] in PROP: out += num(NUM["TRK"], t, PROP[w[1]], " ".join(w[2:]))
            elif w[1] == "notes": out += num(NUM["NOTES"], t, 0, " ".join(w[2:]))
            elif w[1].upper() in VALUE: out += num(NUM["VALUE"], t, VALUE[w[1].upper()], " ".join(w[2:]))
            else: raise Cant("until: %s" % c)
        return out

    def wait(self, text):
        m = re.match(r"until bar (\d+)", text.lower())
        if m: return bytes([WAIT["until"]]) + struct.pack("<H", int(m.group(1)) - 1)
        m = re.match(r"([\d.]+)\s*(second|bar|beat)", text.lower())
        return bytes([WAIT[m.group(2)]]) + struct.pack("<H", int(round(float(m.group(1)) * 10)))

    def effect(self, text, song):
        out = b""
        for e in [x.strip() for x in text.split(";") if x.strip()]:
            m = re.match(r"go to (\d+)$", e)
            if m: out += rec(EFF["GOTO"], int(m.group(1)) - 1)
            elif e in ("right", "wrong"): out += rec(EFF[e.upper()])
            else: out += rec(EFF["SETUP"], self.setup(e[6:].strip() if e.startswith("setup:") else e, song))
        return out

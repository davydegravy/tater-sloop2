#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Pack the supported card and control steps from TATER's numbered Markdown lessons."""
import argparse
from pathlib import Path
import re
import struct
import zlib

BUTTONS = ("OCT-", "OCT+", "FX", "SEL", "ENV", "LFO", "EDIT", "GLO", "HOME", "SAVE", "ARP", "SEQ", "PLAY", "REC")
KNOBS = ("SELECT", "ALGORITHM", "KNOB 1", "KNOB 2", "KNOB 3", "KNOB 4", "PRESETS")
FONT = Path(__file__).parent / "assets/fonts/lessons-font.bin"


def make_step(lines, fields):
    flags, moves = 0, []
    if "OCT+" in fields:
        moves.append((1, 1, 1))
        flags = 1
    else:
        for action in fields["Do"].split(", "):
            if action.startswith(("press ", "hold ")):
                verb, name = action.split(" ", 1)
                moves.append((1 if verb == "press" else 2, BUTTONS.index(name), 1))
            elif action.startswith("turn "):
                name, direction, count = re.fullmatch(r"turn (.+) (left|right)(?: (\d+))?", action).groups()
                turns = int(count or 1)
                if not 1 <= turns <= 63:
                    raise ValueError("turn count must be between 1 and 63")
                moves.append((6, 41 + KNOBS.index(name), turns if direction == "right" else -turns))
            elif action.startswith("tap "):
                note = re.fullmatch(r"tap ([A-G])(#?)([3-5])", action)
                if not note:
                    raise ValueError(action)
                letter, sharp, octave = note.groups()
                key = (int(octave)+1)*12 + dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)[letter] + bool(sharp) - 53
                if not 0 <= key < 27:
                    raise ValueError(action)
                moves.append((3, 14+key, 1))
            else:
                raise ValueError(f"unsupported control action {action!r}")
        if "Keys" in fields:
            if fields["Keys"] != "silent" or any(op != 3 for op, _, _ in moves):
                raise ValueError("silent keys need a key step")
            flags = 1
    if not (len(moves) == 1 and moves[0][0] != 2 or [m[0] for m in moves] == [2,6]):
        raise ValueError("expected a press, a key, a turn, or a held button with a turn")
    text = "\n".join(lines.split(" / ")).encode("ascii") + b"\0"
    body = bytes([flags, len(moves)]) + b"".join(struct.pack("<BBb", *move) for move in moves) + text
    if len(body) > 220:
        raise ValueError("card exceeds 220 bytes")
    return bytes([len(body)]) + body


def read_lesson(path):
    title, *rest = path.read_text().splitlines()
    number, name = re.fullmatch(r"# Lesson (\d+): (.+)", title).groups()
    steps, fields = [], {}
    for line in rest[rest.index("## Steps")+1:]:
        if line.startswith("## "):
            break
        if not line.strip():
            continue
        step = re.fullmatch(r"(\d+)\. \*\*Card:\*\* (.+)", line)
        if step:
            if steps:
                steps[-1] = make_step(steps[-1], fields)
            if int(step[1]) != len(steps)+1:
                raise ValueError(f"step out of order in {path}")
            steps.append(step[2])
            fields = {}
        else:
            key, value = re.fullmatch(r"\s*- \*\*(Do|OCT\+|Keys):\*\* (.+)", line).groups()
            if key in fields:
                raise ValueError(f"duplicate {key}")
            fields[key] = value
    steps[-1] = make_step(steps[-1], fields)
    return int(number), name, steps


def pack(paths, fit):
    lessons = [read_lesson(p) for p in paths]
    if [n for n, _, _ in lessons] != list(range(1,len(lessons)+1)) or len(lessons) > 63:
        raise ValueError("lessons must be numbered consecutively from 1 to 63")
    data = bytearray(8 + 2*len(lessons))
    for i,(number, title, steps) in enumerate(lessons):
        struct.pack_into("<H",data,8+i*2,len(data))
        data.extend(bytes([number,len(steps)]) + title.encode("ascii") + b"\0" + b"".join(steps))
    if len(data) % 2:
        data.append(0)
    struct.pack_into("<4sHBB",data,0,b"T2C1",len(data),len(lessons),0)
    data.extend(FONT.read_bytes())
    progress = len(data)
    data.extend(b"\xff"*1024)
    if len(data) > 81408 or len(fit.encode("ascii")) != 11:
        raise ValueError("bad fit identity or course size")
    header = struct.pack("<4sB11sIIII",b"T2PK",1,fit.encode("ascii"),len(data),zlib.crc32(data),progress,1024)
    return header + data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit", required=True)
    parser.add_argument("output",type=Path)
    parser.add_argument("lessons",nargs="+",type=Path)
    args=parser.parse_args()
    args.output.write_bytes(pack(args.lessons,args.fit))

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
    if ("OCT+" in fields) == ("Do" in fields):
        raise ValueError("a step needs exactly one OCT+ choice or Do action")
    if "OCT+" in fields:
        if "Keys" in fields:
            raise ValueError("a choice cannot also be a silent key step")
        moves.append((1, 1, 1))
        flags = 1
    else:
        for action in fields["Do"].split(", "):
            if action.startswith(("press ", "hold ")):
                verb, name = action.split(" ", 1)
                moves.append((1 if verb == "press" else 2, BUTTONS.index(name), 1))
            elif action.startswith("turn "):
                turn = re.fullmatch(r"turn (.+) (left|right)(?: (\d+))?", action)
                if not turn:
                    raise ValueError(f"invalid turn {action!r}")
                name, direction, count = turn.groups()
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
    card_lines = lines.split(" / ")
    font = FONT.read_bytes()
    small = struct.unpack_from("<H", font, 4)[0]
    if len(card_lines) > 5:
        raise ValueError("a control card has room for five lines")
    for line in card_lines:
        if not line or any(not 32 <= ord(c) <= 126 for c in line):
            raise ValueError(f"invalid card text {line!r}")
        width = sum(font[small + 6 + (ord(c)-32)*8 + 4] for c in line)
        if width > 232:
            raise ValueError(f"card line is {width} pixels wide: {line!r}")
    text = "\n".join(card_lines).encode("ascii") + b"\0"
    body = bytes([flags, len(moves)]) + b"".join(struct.pack("<BBb", *move) for move in moves) + text
    if len(body) > 220:
        raise ValueError("card exceeds 220 bytes")
    return bytes([len(body)]) + body


def read_lesson(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    heading = re.fullmatch(r"# Lesson (\d+): (.+)", lines[0]) if lines else None
    if not heading or "## Steps" not in lines:
        raise ValueError(f"{path} needs a numbered lesson title and a Steps section")
    number, name = heading.groups()
    rest = lines[1:]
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
            field = re.fullmatch(r"\s*- \*\*(Do|OCT\+|Keys):\*\* (.+)", line)
            if not field or not steps:
                raise ValueError(f"unsupported step field in {path}: {line!r}")
            key, value = field.groups()
            if key in fields:
                raise ValueError(f"duplicate {key}")
            fields[key] = value
    if not 1 <= len(steps) <= 127:
        raise ValueError(f"{path} needs between 1 and 127 steps")
    steps[-1] = make_step(steps[-1], fields)
    return int(number), name, steps


def validate_step(record):
    if len(record) < 8 or len(record) > 221 or record[0] + 1 != len(record):
        raise ValueError("invalid card size")
    flags, count = record[1:3]
    if flags > 1 or count not in (1, 2):
        raise ValueError("invalid card flags or control count")
    text_at = 3 + 3 * count
    if text_at >= len(record) - 1 or record[-1] or any(b != 10 and not 32 <= b <= 126 for b in record[text_at:-1]):
        raise ValueError("invalid card text")
    actions = []
    for pos in range(3, text_at, 3):
        op, key, amount = struct.unpack_from("<BBb", record, pos)
        if op == 6:
            valid = 41 <= key <= 47 and 1 <= abs(amount) <= 63
        elif op == 3:
            valid = 14 <= key <= 40 and amount == 1
        else:
            valid = op in (1, 2) and key < 14 and amount == 1
        if not valid:
            raise ValueError("invalid card control")
        actions.append(op)
    if actions not in ([1], [3], [6], [2, 6]):
        raise ValueError("unsupported control combination")


def validate_content(content):
    """Check the directories, cards and font before a slot can be erased."""
    if len(content) < 10 or content[:4] != b"T2C1":
        raise ValueError("invalid course format")
    font_at, count, reserved = struct.unpack_from("<HBB", content, 4)
    first = 8 + 2 * count
    if not 1 <= count <= 63 or reserved or first > font_at or font_at + 8 > len(content):
        raise ValueError("invalid course directory")
    offsets = struct.unpack_from(f"<{count}H", content, 8) + (font_at,)
    if offsets[0] != first:
        raise ValueError("invalid first lesson offset")
    for number, (start, end) in enumerate(zip(offsets, offsets[1:]), 1):
        if not start + 3 < end <= font_at or content[start] != number:
            raise ValueError("invalid lesson bounds or number")
        steps = content[start + 1]
        title_end = content.find(b"\0", start + 2, end)
        if not 1 <= steps <= 127 or title_end <= start + 2 or any(
            not 32 <= byte <= 126 for byte in content[start + 2:title_end]
        ):
            raise ValueError("invalid lesson title or step count")
        at = title_end + 1
        for _ in range(steps):
            if at >= end or at + 1 + content[at] > end:
                raise ValueError("card runs beyond lesson")
            after = at + 1 + content[at]
            validate_step(content[at:after])
            at = after
        if at != end and not (number == count and content[at:end] == b"\0"):
            raise ValueError("unexpected bytes after last step")

    validate_fonts(content[font_at:])


def validate_fonts(font):
    if len(font) < 8:
        raise ValueError("incomplete font")
    magic, small, large = struct.unpack_from("<4sHH", font)
    if magic != b"TPF1" or small != 8 or not small <= large <= len(font):
        raise ValueError("invalid font directory")
    for face, depth in ((font[small:large], 3), (font[large:], 2)):
        table_end = 6 + 8 * 95
        if len(face) < table_end or face[0] != 95 or face[5] != depth:
            raise ValueError("invalid font face")
        for pos in range(6, table_end, 8):
            width, height = face[pos:pos + 2]
            offset = struct.unpack_from("<H", face, pos + 6)[0]
            if table_end + offset + (width * height * depth + 7) // 8 + 1 > len(face):
                raise ValueError("glyph runs beyond font")


def pack(paths, fit):
    lessons = [read_lesson(p) for p in paths]
    if not lessons or [n for n, _, _ in lessons] != list(range(1,len(lessons)+1)) or len(lessons) > 63:
        raise ValueError("lessons must be numbered consecutively from 1 to 63")
    data = bytearray(8 + 2*len(lessons))
    for i,(number, title, steps) in enumerate(lessons):
        struct.pack_into("<H",data,8+i*2,len(data))
        data.extend(bytes([number,len(steps)]) + title.encode("ascii") + b"\0" + b"".join(steps))
    if len(data) % 2:
        data.append(0)
    struct.pack_into("<4sHBB",data,0,b"T2C1",len(data),len(lessons),0)
    data.extend(FONT.read_bytes())
    validate_content(data)
    progress = len(data)
    data.extend(b"\xff"*1024)
    if not 1 <= len(fit.encode("ascii")) <= 11:
        raise ValueError("the fit identity must be between 1 and 11 ASCII bytes")
    header = struct.pack("<4sB11sIIII",b"T2PK",1,fit.encode("ascii"),len(data),zlib.crc32(data),progress,1024)
    return header + data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit", required=True)
    parser.add_argument("output",type=Path)
    parser.add_argument("lessons",nargs="+",type=Path)
    args=parser.parse_args()
    args.output.write_bytes(pack(args.lessons,args.fit))

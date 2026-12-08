# SPDX-License-Identifier: GPL-3.0-only
"""Lay out numbered TATER cards on the computer using the course's exact font.

The slot stores short glyph runs and rectangles. Sizes, wrapping, choice labels
and control names are resolved before the transfer. A strip's first byte is its
top LCD row; a full card starts at zero. An empty scene keeps the current view.
"""
from functools import lru_cache
from pathlib import Path
import re
import struct


FONT = Path(__file__).parent / "assets/fonts/lessons-font.bin"
BUTTONS = ("OCT-", "OCT+", "FX", "SEL", "ENV", "LFO", "EDIT", "GLO", "HOME",
           "SAVE", "ARP", "SEQ", "PLAY", "REC")
WHITE = [k for k in range(27) if (53 + k) % 12 in (0, 2, 4, 5, 7, 9, 11)]
BLACK = [k for k in range(27) if k not in WHITE]
RECT = 128
FRAME = 129
FIRST_CONTROL = 130


def read_authored_lesson(path):
    """Return the number, title, phrase definitions and raw fields of each step."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    title = re.fullmatch(r"# Lesson (\d+): (.+)", lines[0]) if lines else None
    if not title or "## Steps" not in lines:
        raise ValueError(f"{path} needs a lesson title and a Steps section")
    at = lines.index("## Steps")
    phrases = {}
    for line in lines[1:at]:
        phrase = re.fullmatch(r"- \*\*Phrase (\w+):\*\* (.+)", line)
        if phrase:
            if phrase[1] in phrases:
                raise ValueError(f"{path}: duplicate phrase {phrase[1]}")
            phrases[phrase[1]] = phrase[2]
    steps = []
    for line in lines[at + 1:]:
        if line.startswith("## "):
            break
        if not line.strip():
            continue
        step = re.fullmatch(r"(\d+)\. \*\*([^:*]+):\*\* (.+)", line)
        if step:
            if int(step[1]) != len(steps) + 1:
                raise ValueError(f"{path}: unexpected step {step[1]}")
            steps.append({step[2]: step[3]})
            continue
        field = re.fullmatch(r"\s+- \*\*([^:*]+):\*\* (.+)", line)
        if not field or not steps or field[1] in steps[-1]:
            raise ValueError(f"{path}: invalid step field {line!r}")
        steps[-1][field[1]] = field[2]
    if not 1 <= len(steps) <= 127:
        raise ValueError(f"{path}: expected between 1 and 127 steps")
    return int(title[1]), title[2], phrases, steps


@lru_cache(maxsize=2)
def metrics(large):
    data = FONT.read_bytes()
    at = struct.unpack_from("<H", data, 4 + 2 * large)[0]
    return data[at + 3], tuple(data[at + 10 + 8 * i] for i in range(95))


def width(text, large):
    advances = metrics(large)[1]
    if not all(" " <= c <= "~" for c in text):
        raise ValueError(f"unsupported glyph in {text!r}")
    return sum(advances[ord(c) - 32] for c in text)


def wrap(text, big):
    """Break at unframed spaces, using the same widths as the original lesson."""
    rows = []
    for paragraph in text.split("\n"):
        if not paragraph:
            rows.append("")
            continue
        large = big and not paragraph.startswith(("_", "^"))
        while paragraph:
            framed = False
            last_space = None
            cut = len(paragraph)
            for i, c in enumerate(paragraph):
                if c == "[":
                    framed = True
                elif c == "]":
                    framed = False
                elif c == " " and not framed:
                    last_space = i
                if last_space and width(paragraph[:i + 1], large) > 212:
                    cut = last_space
                    break
            rows.append(paragraph[:cut])
            paragraph = paragraph[cut + 1:]
    return rows


def control_tag(name):
    if name in BUTTONS:
        return FIRST_CONTROL + BUTTONS.index(name)
    key = re.fullmatch(r"(KEY |@)?([0-9]+)", name)
    if key:
        keys = BLACK if key[1] == "@" else WHITE
        index = int(key[2]) - 1
        if not 0 <= index < len(keys):
            raise ValueError(f"unknown key {name!r}")
        return FIRST_CONTROL + 14 + keys[index]
    return FRAME


def compile_scene(kind, words, left="", right=""):
    kind = kind.lower()
    if kind not in ("card", "strip", "reply", "big"):
        raise ValueError(f"unsupported scene {kind!r}")
    big = kind in ("big", "reply")
    words = re.sub(r"\[BLACK (\d+)\]", r"[@\1]", words)
    words = words.replace(" // ", "\n\n").replace(" / ", "\n")
    if "\n\n" in words and sum(bool(row) for row in wrap(words, False)) <= 4:
        words = words.replace("\n\n", "\n\n\n")
    rows = wrap(words, big)
    if len(rows) > 8:
        raise ValueError(f"card has {len(rows)} rows; maximum is eight")
    top = 240 - (12 + 23 * len(rows)) if kind == "strip" else 0
    scene = bytearray([top])

    def rectangle(tag, x, y, w, h):
        if not (0 < w <= 240 and 0 < h <= 240 and 0 <= x <= 240 - w and top <= y <= 240 - h):
            raise ValueError(f"shape outside screen in {words!r}")
        scene.extend((tag, x, y, w, h))

    def glyphs(x, y, text, large):
        if not text:
            return
        w = width(text, large)
        if not (0 <= x <= 240 - w and top <= y < 240 and len(text) <= 63):
            raise ValueError(f"text outside screen: {text!r}")
        scene.extend((len(text) + 64 * large, x + w // 2, y))
        scene.extend(text.encode("ascii"))

    def put_line(x, y, text, large, center=False, active_frames=True):
        underline = text.startswith("_")
        if text.startswith(("_", "^")):
            text = text[1:]
        if text.startswith("~"):
            center, x, text = True, 120, text[1:]
        parts = re.findall(r"\[[^\[\]]+\]|[^\[\]]+", text)
        if "".join(parts) != text:
            raise ValueError(f"unmatched brackets in {text!r}")
        measured = sum(width(p[1:-1], large) + 8 if p.startswith("[") else width(p, large) for p in parts)
        if center:
            x -= measured // 2
        start = x
        cap = metrics(large)[0]
        for p in parts:
            if p.startswith("["):
                name = p[1:-1]
                w = width(name, large) + 8
                glyphs(x + 4, y, name, large)
                # The frame follows its text, so held controls can invert the ink.
                rectangle(control_tag(name) if active_frames else FRAME, x, y - 4, w, cap + 8)
            else:
                w = width(p, large)
                glyphs(x, y, p, large)
            x += w
        if underline:
            rectangle(RECT, start, y + cap + 3, measured, 2)

    y = (240 - 30 - len(rows) * 36) // 2 + 6 if big else 18
    if top:
        y = top + 8
    for i, line in enumerate(rows):
        if not line:
            y += 8
            continue
        small_heading = big and line.startswith(("_", "^"))
        if small_heading and i and not rows[i - 1].startswith(("_", "^")):
            y += 6
        x = 120 if big else 10 if top else 12
        put_line(x, y, line, big and not small_heading, big)
        y += 28 if small_heading else 36 if big else 23
    if left or right:
        if top:
            raise ValueError("strips cannot contain bottom choices")
        if y > 191:
            raise ValueError(f"card overlaps its choices: {words!r}")
    for label, name, align_right in ((left, "OCT-", False), (right, "OCT+", True)):
        if label:
            label = label.partition("→")[0].strip()
            x = 220 - width(name, False) if align_right else 12
            put_line(x, 192, "[" + name + "]", False, active_frames=False)
            glyphs(228 - width(label, False) if align_right else 12, 216, label, False)
    validate_scene(scene)
    return bytes(scene)


def compile_step_scene(fields):
    if len(fields.keys() & {"Card", "Strip", "Big", "Reply"}) > 1:
        raise ValueError("a step may have only one display")
    for kind in ("Card", "Strip", "Big", "Reply"):
        if kind in fields:
            return compile_scene(kind, fields[kind], fields.get("OCT-", ""), fields.get("OCT+", ""))
    return b""


def validate_scene(scene):
    if not scene:
        return
    top = scene[0]
    if top >= 240 or len(scene) == 1:
        raise ValueError("invalid scene bounds")
    at = 1
    while at < len(scene):
        tag = scene[at]
        if tag < RECT:
            count = tag & 63
            end = at + 3 + count
            if not count or end > len(scene):
                raise ValueError("truncated glyph run")
            if scene[at + 1] >= 240 or not top <= scene[at + 2] < 240:
                raise ValueError("glyph run outside card")
            if any(not 32 <= c <= 126 for c in scene[at + 3:end]):
                raise ValueError("invalid glyph run")
        else:
            end = at + 5
            if tag >= FIRST_CONTROL + 41 or end > len(scene):
                raise ValueError("invalid rectangle")
            x, y, w, h = scene[at + 1:end]
            if not w or not h or x + w > 240 or not top <= y <= 240 - h:
                raise ValueError("rectangle outside card")
        at = end

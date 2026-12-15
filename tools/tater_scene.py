# SPDX-License-Identifier: GPL-3.0-only
"""Lay out numbered TATER cards on the computer using the course's exact font.

The slot stores short glyph runs and rectangles. Sizes, wrapping, choice labels
and control names are resolved before the transfer. Bottom strips store their
first row and top strips store marker 240 and their height. An empty scene
keeps the current view.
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
FIRST_DIAL = FIRST_CONTROL + 41
TOP_STRIP = 240
CORNER = 241
ENCODERS = ("SELECT", "ALGORITHM", "KNOB1", "KNOB2", "KNOB3", "KNOB4", "PRESETS")
KNOB_NAME = re.compile(r"\[(KNOB ?[1-4]|SELECT|ALGORITHM|PRESETS)\]")
WRAP_WORD = re.compile(r"(?:\[[^\[\]]+\]|[^\s\[\]])+")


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


class SceneFont:
    """The two packed faces and the character at each printable wire position."""

    def __init__(self, data, characters="".join(map(chr, range(32, 127)))):
        if len(characters) != 95 or len(set(characters)) != 95:
            raise ValueError("expected 95 distinct glyphs")
        self.data = data
        self.codes = {c: i for i, c in enumerate(characters, 32)}
        self.faces = [(data[at + 3], tuple(data[at + 10 + 8*i] for i in range(95)))
                      for at in struct.unpack_from("<HH", data, 4)]

    def encode(self, text):
        try:
            return bytes(self.codes[c] for c in text)
        except KeyError as error:
            raise ValueError(f"unsupported glyph {error} in {text!r}") from error


@lru_cache(maxsize=1)
def default_font():
    return SceneFont(FONT.read_bytes())


def metrics(large, font=None):
    return (font or default_font()).faces[large]


def width(text, large, font=None):
    font = font or default_font()
    advances = metrics(large, font)[1]
    return sum(advances[code - 32] for code in font.encode(text))


def line_width(text, large, font=None):
    """Measure drawn ink advances, including the padding inside control frames."""
    return sum(width(part[1:-1], large, font) + 8 if part.startswith("[") else width(part, large, font)
               for part in re.findall(r"\[[^\[\]]+\]|[^\[\]]+", text))


def wrap(text, big, limit=216, *, font=None):
    """Keep each framed control and its punctuation together at a line break."""
    rows = []
    for paragraph in text.split("\n"):
        if not paragraph:
            rows.append("")
            continue
        prefix = paragraph[0] if paragraph[0] in "_^~" else ""
        large = big and prefix not in ("_", "^")
        body = paragraph[len(prefix):]
        # Adjacent unframed letters or punctuation belong to the same word.
        tokens = WRAP_WORD.findall(body)
        if " ".join(tokens) != " ".join(body.split()):
            raise ValueError(f"unmatched brackets in {paragraph!r}")
        lines = []
        line = ""
        for token in tokens:
            if line_width(token, large, font) > limit:
                raise ValueError(f"word or control does not fit on one line: {token!r}")
            candidate = f"{line} {token}" if line else token
            if line and line_width(candidate, large, font) > limit:
                lines.append(line)
                line = token
            else:
                line = candidate
        lines.append(line)
        # An automatic wrap should not strand a short word or a key on its own.
        # Preserve all explicit breaks in the lesson source.
        if len(lines) > 1 and line_width(lines[-1], large, font) < limit // 3:
            previous = WRAP_WORD.findall(lines[-2])
            while len(previous) > 1:
                longer = previous[-1] + " " + lines[-1]
                shorter = " ".join(previous[:-1])
                old_gap = line_width(lines[-2], large, font) - line_width(lines[-1], large, font)
                new_gap = abs(line_width(shorter, large, font) - line_width(longer, large, font))
                if new_gap >= old_gap:
                    break
                lines[-2:] = [shorter, longer]
                previous.pop()
        continuation = "^" if prefix == "_" and big else prefix if prefix in ("^", "~") else ""
        rows.extend((prefix if i == 0 else continuation) + line for i, line in enumerate(lines))
    return rows


def control_tag(name):
    encoder = name.rstrip("{}|").replace(" ", "")
    if encoder in ENCODERS:
        return FIRST_DIAL + ENCODERS.index(encoder)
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


def compile_scene(kind, words, left="", right="", *, font=None):
    font = font or default_font()
    kind = kind.lower()
    if kind not in ("card", "strip", "strip top", "strip corner", "reply", "big"):
        raise ValueError(f"unsupported scene {kind!r}")
    big = kind in ("big", "reply")
    corner = kind == "strip corner"
    strip = kind in ("strip", "strip top", "strip corner")
    margin = 6 if corner else 10 if strip else 12
    line_limit = 240 - 2 * margin
    words = re.sub(r"\[BLACK (\d+)\]", r"[@\1]", words)
    words = words.replace(" // ", "\n\n").replace(" / ", "\n")
    if "\n\n" in words and sum(bool(row) for row in wrap(words, big, line_limit, font=font)) <= 4:
        words = words.replace("\n\n", "\n\n\n")
    rows = wrap(words, big, line_limit, font=font)
    if len(rows) > 8:
        raise ValueError(f"card has {len(rows)} rows; maximum is eight")
    height = (3 if corner else 12) + 23 * len(rows)
    top = 240 - height if kind == "strip" else 0
    bottom = height if kind == "strip top" or corner else 240
    scene = bytearray((CORNER, 0, height) if corner else
                      (TOP_STRIP, bottom) if kind == "strip top" else (top,))

    def rectangle(tag, x, y, w, h):
        if not (0 < w <= 240 and 0 < h <= 240 and 0 <= x <= 240 - w and top <= y <= bottom - h):
            raise ValueError(f"shape outside screen in {words!r}")
        scene.extend((tag, x, y, w, h))

    def glyphs(x, y, text, large):
        if not text:
            return
        w = width(text, large, font)
        if not (0 <= x <= 240 - w and top <= y < bottom and len(text) <= 63):
            raise ValueError(f"text outside screen: {text!r}")
        scene.extend((len(text) + 64 * large, x + w // 2, y))
        scene.extend(font.encode(text))

    def put_line(x, y, text, large, center=False, active_frames=True):
        underline = text.startswith("_")
        if text.startswith(("_", "^")):
            text = text[1:]
        if text.startswith("~"):
            center, x, text = True, 120, text[1:]
        parts = re.findall(r"\[[^\[\]]+\]|[^\[\]]+", text)
        if "".join(parts) != text:
            raise ValueError(f"unmatched brackets in {text!r}")
        measured = line_width(text, large, font)
        if center:
            x -= measured // 2
        start = x
        cap = metrics(large, font)[0]
        for p in parts:
            if p.startswith("["):
                name = p[1:-1]
                w = width(name, large, font) + 8
                glyphs(x + 4, y, name, large)
                # The frame follows its text, so held controls can invert the ink.
                rectangle(control_tag(name) if active_frames else FRAME, x, y - 4, w, cap + 8)
            else:
                w = width(p, large, font)
                glyphs(x, y, p, large)
            x += w
        if underline:
            rectangle(RECT, start, y + cap + 3, measured, 2)
        return x

    y = (240 - 30 - len(rows) * 36) // 2 + 6 if big else 18
    if strip:
        y = top + (6 if corner else 8)
    for i, line in enumerate(rows):
        if not line:
            y += 8
            continue
        small_heading = big and line.startswith(("_", "^"))
        if small_heading and i and not rows[i - 1].startswith(("_", "^")):
            y += 6
        x = 120 if big else margin
        right_edge = put_line(x, y, line, big and not small_heading, big)
        if corner:
            scene[1] = max(scene[1], right_edge + 6)
        y += 28 if small_heading else 36 if big else 23
    if left or right:
        if strip:
            raise ValueError("strips cannot contain bottom choices")
        if y > 191:
            raise ValueError(f"card overlaps its choices: {words!r}")
    for label, name, align_right in ((left, "OCT-", False), (right, "OCT+", True)):
        if label:
            label = label.partition("→")[0].strip()
            x = 220 - width(name, False, font) if align_right else 12
            put_line(x, 192, "[" + name + "]", False, active_frames=False)
            glyphs(228 - width(label, False, font) if align_right else 12, 216, label, False)
    validate_scene(scene, version=4 if corner else 3)
    return bytes(scene)


def _knob_icons(words, fields):
    """Add the same directional font glyph as the original lesson compiler."""
    moves = " ".join(fields.get(k, "") for k in ("Do", "Robot"))
    def framed(match):
        name = match[1]
        knob = name.replace(" ", "")
        word = "KNOB " + knob[-1] if knob.startswith("KNOB") else knob
        choices = set(re.findall(r"\bturn " + word.lower() + r" (right|left)\b", moves.lower()))
        icon = "}" if choices == {"right"} else "{" if choices == {"left"} else "|"
        return "[" + name + " " + icon + "]"
    return KNOB_NAME.sub(framed, words)


def compile_step_scene(fields):
    kinds = ("Card", "Strip", "Strip top", "Big", "Reply")
    if len(fields.keys() & set(kinds)) > 1:
        raise ValueError("a step may have only one display")
    for kind in kinds:
        if kind in fields:
            words = _knob_icons(fields[kind], fields)
            return compile_scene(kind, words, fields.get("OCT-", ""), fields.get("OCT+", ""))
    return b""


def validate_scene(scene, version=3):
    """Validate every run against the clip and return the minimum course format."""
    if not scene:
        return 2
    if len(scene) < 2 or scene[0] > CORNER:
        raise ValueError("invalid scene bounds")
    width_limit = 240
    if scene[0] == CORNER:
        if version < 4 or len(scene) < 4 or not 0 < scene[1] < 240 or not 0 < scene[2] < 240:
            raise ValueError("invalid corner strip")
        width_limit = scene[1]
        top, bottom, at, required = 0, scene[2], 3, 4
    elif scene[0] == TOP_STRIP:
        if version < 3 or len(scene) < 3 or not 0 < scene[1] < 240:
            raise ValueError("invalid top strip")
        top, bottom, at, required = 0, scene[1], 2, 3
    else:
        top, bottom, at, required = scene[0], 240, 1, 2
    while at < len(scene):
        tag = scene[at]
        if tag < RECT:
            count = tag & 63
            end = at + 3 + count
            if not count or end > len(scene):
                raise ValueError("truncated glyph run")
            if scene[at + 1] >= width_limit or not top <= scene[at + 2] < bottom:
                raise ValueError("glyph run outside card")
            if any(not 32 <= c <= 126 for c in scene[at + 3:end]):
                raise ValueError("invalid glyph run")
        else:
            end = at + 5
            if tag >= FIRST_DIAL:
                required = max(required, 3)
            if tag >= FIRST_DIAL + (7 if version >= 3 else 0) or end > len(scene):
                raise ValueError("invalid rectangle")
            x, y, w, h = scene[at + 1:end]
            if not w or not h or x + w > width_limit or not top <= y <= bottom - h:
                raise ValueError("rectangle outside card")
        at = end

    return required


def scene_version(scene):
    return validate_scene(scene, version=4)

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Render every scene from an actual course pack with its native C glyph and frame renderer."""
import argparse
from collections import Counter
from pathlib import Path
import re
import struct
import tempfile

from PIL import Image

from hello_scene_check import FIT, host_renderer, rgb565
from tater_author import Lesson
from tater_course4 import parse_course
from tater_course_scenes import course_scenes
from tater_scene import BUTTONS, CORNER, ENCODERS, FONT, FRAME, RECT, TOP_STRIP, control_tag, validate_scene, width, wrap


# Names such as FX also identify stock pages. Check physical actions without
# mistaking a page heading ("FX 1/7") for a reference to the FX button.
_NAMES = sorted((*BUTTONS, *ENCODERS, 'MASTER'), key=len, reverse=True)
BARE_ACTION = re.compile(r'(?i:\b(?:press|tap|turn|hold|release)\s+(?:the\s+)?)('
                         + '|'.join(re.escape(name) for name in _NAMES) + r')(?![\w+-])')


def bounds(scene):
    if scene[0] == CORNER:
        return (0, 0, scene[1], scene[2])
    if scene[0] == TOP_STRIP:
        return (0, 0, 240, scene[1])
    return (0, scene[0], 240, 240)


def check_geometry(scene, text, choices, font, where):
    """Check the ink before LCD clipping, and match each authored control to a drawn outline."""
    x0, y0, x1, y1 = bounds(scene)
    expected = re.findall(r'\[([^\[\]]+)\]', text)
    physical_action = BARE_ACTION.search(text.replace(' / ', ' '))
    assert not physical_action, (where, 'missing control outline', physical_action and physical_action[0])
    if scene[0] != 0:
        assert y1-y0 <= 81, (where, 'more than three strip rows')
    expected = [re.sub(r'^BLACK(?: (\d+))?$', lambda m: '@' + (m[1] or ''), name) for name in expected]
    at = 3 if scene[0] == CORNER else 2 if scene[0] == TOP_STRIP else 1
    framed = []
    last_run = None
    while at < len(scene):
        tag, x, y = scene[at:at+3]
        if tag < RECT:
            n, large = tag & 63, tag >> 6
            label = scene[at+3:at+3+n].decode('ascii')
            face, = struct.unpack_from('<H', font, 4 + large*2)
            advance = width(label, large)
            left = x - advance//2
            pen = left
            for char in label:
                glyph = face + 6 + (ord(char)-32)*8
                w, h, dx, dy, step = struct.unpack_from('<BBbbB', font, glyph)
                top = y + dy - font[face+4]
                if w and h:
                    assert x0 <= pen+dx <= x1-w and y0 <= top <= y1-h, (where, label, char)
                pen += step
            last_run = (label, (left-4, y-4, advance+8, font[face+3]+8))
            at += 3+n
        else:
            if tag >= FRAME:
                assert last_run and tuple(scene[at+1:at+5]) == last_run[1], (where, 'outline', last_run)
                label = last_run[0]
                control = label.removesuffix(' |').removesuffix(' }').removesuffix(' {')
                if control.replace(' ', '') in (*ENCODERS, 'MASTER'):
                    assert label != control, (where, 'missing knob icon', label)
                footer = len(framed) >= len(expected)
                assert tag == (FRAME if footer else control_tag(label)), (where, 'control', label)
                framed.append(control)
            last_run = None
            at += 5
    assert framed == expected + choices, (where, 'controls', expected + choices, framed)


def check(pack, original_sheet=None):
    lessons, _ = parse_course(pack.read_bytes())
    sources = [Lesson(path) for path in sorted((FIT/'lessons').glob('[0-9][0-9]-*.md'))]
    assert len(lessons) == len(sources) == 30
    font = FONT.read_bytes()
    # All the words and the framed black-key glyph fit on the stock strip.
    assert wrap('Pick the low tom: tap [@7].', False, 220) == ['Pick the low tom: tap [@7].']
    assert wrap('Hold [EDIT] and press [OCT-].', False, 220) == ['Hold [EDIT] and', 'press [OCT-].']
    corner, = course_scenes('Strip corner', '[SAVE] x2', [])['TEXT']
    assert corner[:3] == bytes((CORNER, 88, 26)), corner[:3]
    for bad in (corner[:1], corner[:2], corner[:3], bytes((CORNER, 0, 26)) + corner[3:],
                bytes((CORNER, 9, 26)) + corner[3:], bytes((CORNER, 88, 3)) + corner[3:]):
        try:
            validate_scene(bad, version=4)
        except ValueError:
            pass
        else:
            raise AssertionError('accepted malformed corner geometry')
    for old_version in (2, 3):
        try:
            validate_scene(corner, version=old_version)
        except ValueError:
            pass
        else:
            raise AssertionError('accepted a corner in a legacy course')

    counts = Counter()
    with tempfile.TemporaryDirectory() as tmp:
        render = host_renderer(Path(tmp))
        paper = Image.new('RGB', (240,240), (255,202,164))
        if original_sheet:
            sample = Image.frombytes('RGB', (240,240), render(corner, encoder=0), 'raw', 'BGR;16')
            x, y, w, h = bounds(corner)
            required = rgb565(sample.crop((x,y,w,h)))
            with Image.open(original_sheet) as ref:
                tiles = [(a,b) for b in range(10, ref.height-239, 250)
                         for a in range(10, ref.width-239, 250)]
                assert any(rgb565(ref.crop((a+x,b+y,a+w,b+h))) == required for a,b in tiles)
        for lesson_number, lesson in enumerate(lessons, 1):
            source = sources[lesson_number-1]
            assert source.number == lesson_number and len(source.steps) == len(lesson)
            for number, step in enumerate(lesson, 1):
                authored = source.steps[number-1]
                copy = {'TEXT': [authored.text], 'HINT': [], 'RIGHTTXT': [], 'WRONGTXT': []}
                for name, value in authored.subs:
                    if name in ('Hint', 'Right', 'Wrong'):
                        copy[{'Hint':'HINT','Right':'RIGHTTXT','Wrong':'WRONGTXT'}[name]].append(value)
                choices = [name for name in ('OCT-', 'OCT+') if name in dict(authored.subs)
                           and authored.kind.lower() in ('card', 'big')]
                for field in ('TEXT','HINT','RIGHTTXT','WRONGTXT'):
                    for index, scene in enumerate(step.all(field)):
                        check_geometry(scene, copy[field][index], choices if field == 'TEXT' else [],
                                       font, (lesson_number, number, field, index))
                        rect = bounds(scene)
                        # The C harness paints on full-width paper. Any ink outside
                        # the scene's real ownership would be clipped on the FM-1.
                        raw = render(scene, encoder=0)
                        lcd = Image.frombytes('RGB', (240,240), raw, 'raw', 'BGR;16')
                        assert rgb565(lcd) == raw
                        ink = lcd.crop(rect)
                        assert len(ink.getcolors(maxcolors=65536)) > 1, (lesson_number, number, field)
                        paper_copy = paper.copy()
                        paper_copy.paste(ink, rect)
                        assert paper_copy.tobytes() == lcd.tobytes(), (lesson_number, number, field)
                        counts[field] += 1
    print(f'{len(lessons)} lessons, {sum(map(len,lessons))} steps, {sum(counts.values())} native scenes. '
          f'{dict(counts)}. All ink inside its clip.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pack', type=Path)
    parser.add_argument('--original-final-sheet', type=Path,
                        help='optional original 30-the-final-test.png for a pixel comparison of the corner')
    a = parser.parse_args()
    check(a.pack, a.original_final_sheet)

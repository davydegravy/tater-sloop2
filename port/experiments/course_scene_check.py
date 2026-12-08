#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Render every scene from an actual course pack with its native C glyph and frame renderer."""
import argparse
from collections import Counter
from pathlib import Path
import tempfile

from PIL import Image

from hello_scene_check import FIT, host_renderer, rgb565
from tater_course4 import parse_course
from tater_course_scenes import course_scenes
from tater_scene import CORNER, TOP_STRIP, compile_step_scene, read_authored_lesson, validate_scene


def bounds(scene):
    if scene[0] == CORNER:
        return (0, 0, scene[1], scene[2])
    if scene[0] == TOP_STRIP:
        return (0, 0, 240, scene[1])
    return (0, scene[0], 240, 240)


def check(pack, original_sheet=None):
    lessons, _ = parse_course(pack.read_bytes())
    assert len(lessons) == 30 and sum(map(len, lessons)) == 540
    legacy_steps = read_authored_lesson(FIT / 'lessons/01-hello.md')[3]
    for fields, step in zip(legacy_steps, lessons[0]):
        assert step.all('TEXT') == ([compile_step_scene(fields)] if compile_step_scene(fields) else [])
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
            for number, step in enumerate(lesson, 1):
                for field in ('TEXT','HINT','RIGHTTXT','WRONGTXT'):
                    for scene in step.all(field):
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

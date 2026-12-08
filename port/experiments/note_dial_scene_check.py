#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare the fitted box-4 strip with the original art and check both directions of knob fill."""
import argparse
from pathlib import Path
import struct
import tempfile

from PIL import Image

from hello_scene_check import FIT, host_renderer, rgb565
from tater_scene import compile_step_scene, read_authored_lesson


# The ninth displayed screen in lesson 8 uses a 35-pixel top strip. Its KNOB1
# border spans x=10..95 and y=4..24, leaving 84 columns inside the ring.
STRIP = (0, 0, 240, 35)
FRAME = (10, 4, 96, 25)
KNOB1 = 2
PAPER, INK = 0xfe54, 0x9000
# Unfilled corner of the original interactive frame in
# tutorial/upgrade/framecheck, capture 4-knob2-1-of-3.ppm. The original
# redraws its whole rounded ring once the first column fills.
REINKED = (0xfe54, 0xa123, 0x9000, 0xa123, 0x98c2, 0xed70, 0x9000, 0xed70, 0xfe54)


def reference_strip(sheet):
    with Image.open(sheet) as image:
        assert image.size == (1510, 1010)
        x, y = 10 + 2*250, 10 + 250
        return rgb565(image.crop((x, y, x+240, y+35)))


def check_frames(draw, scene, resting):
    def painted(fill, encoder=KNOB1):
        return draw(scene, encoder=encoder, fill=fill)[:240*35*2]

    assert painted(0) == resting and painted(255, encoder=3) == resting
    full = painted(255)
    assert painted(-255) == full
    x0, y0, x1, y1 = FRAME
    inverted_glyph = False
    for i, ((off,), (on,)) in enumerate(zip(struct.iter_unpack('<H', resting),
                                            struct.iter_unpack('<H', full))):
        y, x = divmod(i, 240)
        if not (x0 <= x < x1 and y0 <= y < y1):
            assert on == off, (x, y)
        elif x0+3 <= x < x1-3 and y0+3 <= y < y1-3:
            assert on == PAPER + INK - off, (x, y)
            inverted_glyph |= off == INK and on == PAPER
    assert inverted_glyph
    # These include starting at NOTE 1 or NOTE 2 and drawing from either end,
    # the last value short of the goal, and a value too small for one pixel.
    for magnitude in (1, 85, 127, 170, 254):
        columns = (x1-x0-2)*magnitude//255
        for sign in (1, -1):
            first = x0+1 if sign>0 else x1-1-columns
            expected = bytearray(resting)
            for y in range(y0,y1):
                dy = min(y-y0, y1-1-y)
                if columns and dy < 3:
                    for dx in range(3):
                        for x in (x0+dx, x1-1-dx):
                            struct.pack_into('<H', expected, 2*(240*y+x), REINKED[3*dy+dx])
                at = 2*(240*y + first)
                expected[at:at+2*columns] = full[at:at+2*columns]
            assert painted(sign*magnitude) == expected, sign*magnitude
    return painted


def check_walk(draw, steps, directory, host=False):
    from note_dial_emulator import note_display

    paths = ('first-written', 'wrong-page', 'reentered', 'chord-first', 'chord-second',
             'left', 'full', *(f'hold-{letter}' for letter in 'abcdefg'), 'right',
             'farther', 'back-right', 'return')
    # Local lessons advance on the note down. STEP ADVANCE moves SLOOP's
    # cursor on the subsequent key release. The NOTE immediately before that
    # down is the frame's origin, even if the first captured frame shows the
    # later cursor. A computer-led step starts after the host sends its cue.
    scenes = ((steps[3], 4, 'box-one', paths), (steps[4], 2, 'return', ('written', 'numeric')))
    if host:
        scenes = ((steps[3], 4, 'start', ('start', 'approach', 'target-empty', 'target-dark',
                                          'overshoot', 'return')),)
    count = 0
    for fields, target, start, labels in scenes:
        scene = compile_step_scene(fields)
        if target == 4:
            assert scene[:2] == bytes((240, 35)), 'box 4 keeps its original top strip'
            top, bottom = 0, scene[1]
        else:
            top, bottom = scene[0], 240
            assert 60 <= top < bottom, 'the final strip must expose the native NOTE label and value'
        with Image.open(directory/(start + '.png')) as im:
            origin = note_display(im)
        assert origin is not None, f'{start}: cannot read the starting NOTE digit'
        for label in labels:
            with Image.open(directory/(label + '.png')) as im:
                assert im.size == (240, 240)
                fill = 0
                if label != 'wrong-page':
                    value = note_display(im)
                    assert value is not None, f'{label}: cannot read the actual NOTE digit'
                    distance = abs(origin-target)
                    assert distance, 'the test must approach the target from another value'
                    fill = max(0, distance-abs(value-target))*255//distance
                    if value > target:
                        fill = -fill
                if target == 2:
                    # SLOOP's NOTE label starts above the first digit. The previous
                    # top strip left the digit visible while obscuring that label.
                    with Image.open(FIT/'port/evidence/note-dial/stock-after.png') as stock:
                        header = (14, 24, 54, 41)
                        assert rgb565(im.crop(header)) == rgb565(stock.crop(header)), (directory, label)
                rendered = draw(scene, encoder=KNOB1, fill=fill)
                expected = rendered[top*240*2:bottom*240*2]
                assert rgb565(im.crop((0, top, 240, bottom))) == expected, (directory, label, fill)
                count += 1
    return count


def check_reference_progress(draw, worktree):
    fixture = worktree/'tutorial/upgrade/framecheck/01-the-frames.md'
    fields = read_authored_lesson(fixture)[3][3]
    scene = compile_step_scene(fields)
    rows = scene[1]
    for fill, name in ((0, '4-at-rest'), (85, '4-knob2-1-of-3'),
                       (170, '4-knob2-2-of-3'), (255, '4-knob2-3-of-3')):
        with Image.open(worktree/f'build/tw/framecheck/fm1/{name}.ppm') as im:
            assert draw(scene, encoder=3, fill=fill)[:rows*480] == rgb565(im.crop((0, 0, 240, rows))), name
    print('55,680 original KNOB2 progress-strip pixels matched across four reference frames.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path, help='original lesson 8 contact sheet')
    parser.add_argument('--framecheck', type=Path,
                        help='original SLOOP 3 worktree containing a completed tutorial/upgrade/framecheck.py run')
    parser.add_argument('--local', type=Path, action='append', default=[],
                        help='compare all box-4 and numeric-only LCDs from a local-on or local-off run')
    parser.add_argument('--host', type=Path, action='append', default=[],
                        help='compare six hosted box-4 captures from a host-on or host-off run')
    parser.add_argument('--sample', action='append', nargs=2, default=[],
                        metavar=('SIGNED_FILL', 'LCD_PNG'),
                        help='compare the full box-4 top strip on a 240×240 emulator LCD')
    args = parser.parse_args()
    steps = read_authored_lesson(FIT/'port/fixtures/02-note-dial.md')[3]
    scene = compile_step_scene(steps[3])
    with tempfile.TemporaryDirectory() as tmp:
        draw = host_renderer(Path(tmp))
        painted = check_frames(draw, scene, reference_strip(args.reference))
        if args.framecheck:
            check_reference_progress(draw, args.framecheck)
        captures = sum(check_walk(draw, steps, directory) for directory in args.local)
        captures += sum(check_walk(draw, steps, directory, host=True) for directory in args.host)
        for fill, path in args.sample:
            with Image.open(path) as image:
                assert image.size == (240, 240)
                assert rgb565(image.crop(STRIP)) == painted(int(fill)), path
    print(f'8,400 original strip pixels matched. Directional fills, label inversion and '
          f'{captures + len(args.sample)} emulator captures passed.')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Exercise a multi-creator pack on disposable emulated flash."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'port'), str(ROOT/'tools')]
from collections_check import test, run
from course_navigation_emulator import Walk, CHOOSER, STEP
from course_walk import verify_seed_firmware
from hello_emulator import seeded, disk_song
from house_one import decode_song, validate_song
from tater_collection import read_bank
from tater_course4 import parse_course


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('emulator', 'firmware', 'release', 'out'):
        parser.add_argument(name, type=lambda x: Path(x).resolve())
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True)
    test(out, None)
    manifest = out/'big.json'
    guests = json.loads((out/'index.json').read_text())
    manifest.write_text(json.dumps([
        dict(id='start', title='Make a song', pack=str(args.release)), *guests]))
    pack = out/'big.tater'
    run('port/collection.py', manifest, pack)
    lessons, bank = parse_course(pack.read_bytes())
    assert len(lessons) == 32 and bank[4] == 3
    assert lessons[:30] == parse_course(args.release.read_bytes())[0]
    resources = read_bank(bank, len(lessons), validate_song)
    flash = seeded(args.emulator, args.firmware, pack, out/'seed')
    verify_seed_firmware(args.firmware, flash)
    rows = []

    def play(walk, name):
        walk.run(args.emulator, args.firmware, flash, out, name, rows, True)

    w = Walk()
    w.open_list()
    w.check('start', 1, 0, CHOOSER)
    w.turn(2, '+', 1)
    w.check('next author', 31, 0, CHOOSER)
    w.turn(3, '+', 1)
    w.check('next course', 32, 0, CHOOSER)
    w.turn(0, '-', 1)
    w.check('previous lesson', 31, 0, CHOOSER)
    play(w, 'guests')

    previous = 1
    for lesson, direction in [(31, '+'), (32, '+'), (31, '-')]:
        w = Walk()
        w.open_list()
        w.check('saved choice', previous, 0, CHOOSER)
        w.turn(3, direction, 1)
        w.panel.tap('OCTUP')
        w.panel.time += 950
        w.check('after setup', lesson, 2, STEP)
        w.panel.tap('OCTUP')
        w.panel.time += 500
        w.check('credit', lesson, 3, STEP)
        play(w, f'credits-{previous}-{lesson}')
        saved, order = disk_song(flash)
        expected, sections = decode_song(resources[lesson-1][2])
        assert order == expected
        for slot, section in enumerate(sections, 2):
            assert saved[slot] == section, (lesson, slot)
        previous = lesson

    w = Walk()
    w.open_list()
    w.check('saved choice', 31, 0, CHOOSER)
    w.turn(2, '-', 1)
    w.check('back to course', 1, 0, CHOOSER)
    play(w, 'restart')
    print(f'PASS {len(lessons)} lessons, {pack.stat().st_size-32} slot bytes, '
          f'{len(rows)} navigation checks, three exact score loads')


if __name__ == '__main__':
    main()

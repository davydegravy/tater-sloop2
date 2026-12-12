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
from course_navigation_emulator import Walk, CHOOSER, STEP, TITLE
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

    # State queries return the real lesson number, never an index into a
    # filtered list. Only Begin may replace music or save a new selection.
    prior = disk_song(flash)

    def browse(tab):
        w = Walk()
        w.start()
        w.turn(0, '+', tab)
        return w

    def choose(w):
        w.panel.tap('OCTUP')
        w.panel.time += 160

    w = browse(2)
    w.check('menu', 1, 0, CHOOSER)
    play(w, 'menu')
    w = browse(2)
    choose(w)
    w.check('creators', 1, 0, CHOOSER)
    play(w, 'creators')
    w = browse(1)
    choose(w)
    w.check('courses', 1, 0, CHOOSER)
    play(w, 'courses')
    w = browse(2)
    choose(w)
    choose(w)
    w.check('first named creator', 31, 0, CHOOSER)
    w.turn(0, '+', 2)
    w.turn(2, '+', 1)
    w.turn(3, '+', 1)
    w.check('stay in the selected group', 31, 0, CHOOSER)
    play(w, 'artist')
    w = browse(2)
    choose(w)
    w.turn(0, '+', 2)
    choose(w)
    w.check('ungrouped lessons', 1, 0, CHOOSER)
    w.turn(0, '+', 1)
    w.check('second uncredited lesson', 2, 0, CHOOSER)
    w.panel.tap('OCTDN')
    w.turn(0, '-', 1)
    choose(w)
    w.check('remember creator cursor', 32, 0, CHOOSER)
    w.panel.tap('OCTDN')
    w.panel.tap('OCTDN')
    w.panel.tap('OCTDN')
    w.check('back home', 0, 0, TITLE, mode=0)
    play(w, 'return')
    w = browse(0)
    choose(w)
    w.check('all lessons', 1, 0, CHOOSER)
    w.turn(2, '+', 1)
    w.check('next author', 31, 0, CHOOSER)
    w.turn(3, '+', 1)
    w.check('next course', 32, 0, CHOOSER)
    w.turn(0, '-', 1)
    w.check('previous lesson', 31, 0, CHOOSER)
    play(w, 'guests')
    assert disk_song(flash) == prior, 'browsing changed music'

    previous = 1
    for lesson, tab, turns in [(31, 2, 0), (32, 1, 2), (31, 2, 0)]:
        w = browse(tab)
        w.check('saved choice', previous, 0, CHOOSER)
        choose(w)
        w.turn(0, '+', turns)
        choose(w)
        w.check('filtered choice', lesson, 0, CHOOSER)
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

    w = browse(0)
    choose(w)
    w.check('saved choice', 31, 0, CHOOSER)
    w.turn(2, '-', 1)
    w.check('back to course', 1, 0, CHOOSER)
    play(w, 'restart')
    print(f'PASS {len(lessons)} lessons, {pack.stat().st_size-32} slot bytes, '
          f'{len(rows)} navigation checks, three exact score loads')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Pack the complete, four-track course from its numbered lessons."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from house_one import encode_song, validate_song
from tater_course4 import course_image, parse_course


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('lessons',nargs='*',type=Path)
    args=parser.parse_args()
    full=not args.lessons
    paths=args.lessons or sorted((ROOT/'lessons').glob('[0-9][0-9]-*.md'))
    if full and [path.name[:2] for path in paths] != [f'{i:02d}' for i in range(1,31)]:
        raise ValueError('the full course must have one numbered source for each lesson from 1 to 30')
    song=encode_song()
    validate_song(song)
    image=course_image(paths,song)
    programs,restored=parse_course(image)
    count=sum(map(len,programs))
    assert restored==song
    args.output.write_bytes(image)
    print(f'{len(programs)} lessons, {count} steps, {len(image)-32} of 81408 slot bytes.')


if __name__=='__main__':
    main()

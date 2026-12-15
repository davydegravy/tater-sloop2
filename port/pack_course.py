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
from tater_credits import read_credits


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--french', action='store_true', help='pack the French course with its accented font')
    parser.add_argument('--credits', type=Path, help='optional contributor .credits.json file')
    parser.add_argument('output',type=Path)
    parser.add_argument('lessons',nargs='*',type=Path)
    args=parser.parse_args()
    full=not args.lessons
    folder = ROOT/'lessons'/'fr' if args.french else ROOT/'lessons'
    paths=args.lessons or sorted(folder.glob('[0-9][0-9]-*.md'))
    if full and [path.name[:2] for path in paths] != [f'{i:02d}' for i in range(1,31)]:
        raise ValueError('the full course must have one numbered source for each lesson from 1 to 30')
    song=encode_song()
    validate_song(song)
    sidecar = args.output.with_suffix('.credits.json')
    metadata = args.credits or (sidecar if sidecar.is_file() else None)
    if args.output.resolve() == sidecar.resolve() or (metadata and args.output.resolve() == metadata.resolve()):
        parser.error('use a separate .tater output path')
    credits = read_credits(metadata, len(paths)) if metadata else []
    font = None
    if args.french:
        from french_font import french_font
        font = french_font()
    image=course_image(paths,song,credits=credits,font=font)
    programs,restored=parse_course(image)
    count=sum(map(len,programs))
    assert restored==song
    if metadata and sidecar.resolve() != metadata.resolve():
        sidecar.write_bytes(metadata.read_bytes())
    args.output.write_bytes(image)
    print(f'{len(programs)} lessons, {count} steps, {len(image)-32} of 81408 slot bytes.')


if __name__=='__main__':
    main()

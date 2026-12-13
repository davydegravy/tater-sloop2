#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Pack the complete, four-track course from its numbered lessons."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from house_one import SOURCES, decode_song, encode_song
from tater_course4 import course_image, parse_course
from tater_credits import read_credits


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--song',type=Path,help='score JSON or SLOOP 2.8.5 .sloopsong export for this pack')
    parser.add_argument('--song-source', choices=SOURCES,
                        help='select native music explicitly (a single loop/section becomes A-D)')
    parser.add_argument('--credits', type=Path, help='optional contributor .credits.json file')
    parser.add_argument('output',type=Path)
    parser.add_argument('lessons',nargs='*',type=Path)
    args=parser.parse_args()
    full=not args.lessons
    paths=args.lessons or sorted((ROOT/'lessons').glob('[0-9][0-9]-*.md'))
    if full and [path.name[:2] for path in paths] != [f'{i:02d}' for i in range(1,31)]:
        raise ValueError('the full course must have one numbered source for each lesson from 1 to 30')
    if args.song_source and not args.song:
        parser.error('--song-source requires --song')
    if args.song and full:
        parser.error('pass your own numbered lesson sources with --song')
    if args.output.resolve() in [path.resolve() for path in [*paths,args.song] if path]:
        parser.error('use a separate output file')
    try:
        song=encode_song(args.song, args.song_source) if args.song else encode_song()
        _, sections=decode_song(song)
        if args.song and args.song.suffix.lower() == '.sloopsong':
            from inspect_song import check_assets
            issues = check_assets(sections)
            if issues:
                raise ValueError('missing resources: ' + ', '.join(issues))
            if args.song_source in ('loop', 'A', 'B', 'C', 'D'):
                print('Selected music fills A-D. Order is A for four bars.')
            elif args.song_source in ('arrangement','all'):
                print('Using saved music only. The working loop is excluded.')
                if args.song_source == 'arrangement':
                    print('Unused sections repeat the first section in the order.')
    except (ValueError, OSError, IndexError, TypeError, KeyError, AttributeError) as error:
        parser.error(f'invalid score: {error}')
    sidecar = args.output.with_suffix('.credits.json')
    metadata = args.credits or (sidecar if sidecar.is_file() else None)
    if args.output.resolve() == sidecar.resolve() or (metadata and args.output.resolve() == metadata.resolve()):
        parser.error('use a separate .tater output path')
    credits = read_credits(metadata, len(paths)) if metadata else []
    try:
        image=course_image(paths,song,credits=credits,backing=args.song is not None)
    except ValueError as error:
        parser.error(str(error))
    programs,restored=parse_course(image)
    count=sum(map(len,programs))
    assert restored==song
    if metadata and sidecar.resolve() != metadata.resolve():
        sidecar.write_bytes(metadata.read_bytes())
    args.output.write_bytes(image)
    print(f'{len(programs)} lessons, {count} steps, {len(image)-32} of 81408 slot bytes.')


if __name__=='__main__':
    main()

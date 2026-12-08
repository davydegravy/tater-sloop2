#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Pack lessons for the four-track SLOOP 2.8.5 song setup."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from house_one import encode_song, validate_song
from tater_course2 import course_image
FIT_WORDS = {
    "pages": {"NOTES": 1},
    "tracks": {"bass": 0},
    "dials": {"NOTES": {"KNOB 1": (1, 64)}},
    "setups": {
        "song HOUSE ONE section C; track lead": 0,
        "song HOUSE ONE section C, 1 bar; bass empty; mute lead chords; track bass; page TRACKS": 1,
    },
}


def pack_lesson(paths):
    song = encode_song()
    validate_song(song)
    image = course_image(paths,song,"sloop-2.8.5",words=FIT_WORDS)
    if len(image)-32 > 81408:
        raise ValueError("course exceeds a SLOOP 2.8.5 sample slot")
    return image


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("lessons",nargs="+",type=Path)
    args=parser.parse_args()
    args.output.write_bytes(pack_lesson(args.lessons))

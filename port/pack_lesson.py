#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Pack lessons for the four-track SLOOP 2.8.5 song setup."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from house_one import encode_song, validate_song
from tater_course2 import course_image
from tater_pack import KNOBS
from tater_sequence import PAGE, DIAL, DIAL_NOTES
FIT_WORDS = {
    "pages": {"NOTES": 1},
    "tracks": {"bass": 0},
    "dials": {"NOTES": {"KNOB 1": (1, 64)}},
    "setups": {
        "song HOUSE ONE section C; track lead": 0,
        "song HOUSE ONE section C, 1 bar; bass empty; mute lead chords; track bass; page TRACKS": 1,
    },
}


def validate_fit_behavior(behavior):
    """Check the fit's page, encoder, value range and part after reading the portable grammar."""
    if behavior[0] not in (PAGE, DIAL, DIAL_NOTES):
        return
    page_name = next((name for name, code in FIT_WORDS["pages"].items() if code == behavior[1]), None)
    if page_name is None:
        raise ValueError("course uses an unsupported SLOOP page")
    if behavior[0] == PAGE:
        return
    bounds = FIT_WORDS["dials"][page_name].get(KNOBS[behavior[5]])
    if bounds is None or not bounds[0] <= behavior[6] <= bounds[1]:
        raise ValueError("course uses an unsupported SLOOP dial or value")
    if behavior[0] == DIAL_NOTES and behavior[7] not in FIT_WORDS["tracks"].values():
        raise ValueError("course uses an unsupported SLOOP note-writing part")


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

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Pack lessons for the four-track SLOOP 2.8.5 song setup."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from house_one import encode_song, validate_song
from tater_course2 import course_image
from tater_scene import read_authored_lesson


def pack_lesson(paths):
    for path in paths:
        _, _, _, steps = read_authored_lesson(path)
        for step in steps:
            setup = step.get("Setup")
            if setup is not None and setup != "song HOUSE ONE section C; track lead":
                raise ValueError(f"unsupported SLOOP 2.8.5 setup: {setup}")
    song = encode_song()
    validate_song(song)
    image = course_image(paths,song,"sloop-2.8.5")
    if len(image)-32 > 81408:
        raise ValueError("course exceeds a SLOOP 2.8.5 sample slot")
    return image


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("lessons",nargs="+",type=Path)
    args=parser.parse_args()
    args.output.write_bytes(pack_lesson(args.lessons))

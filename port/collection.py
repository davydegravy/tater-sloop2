#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Collect independently compiled SLOOP C4 packs in manifest order."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from tater_collection import build_collection
from tater_course4 import parse_course
from house_one import validate_song


def load(image):
    if image[5:16] != b'sloop-2.8.5':
        raise ValueError('wrong firmware for this collection')
    _, resource = parse_course(image)
    if image[4] != 4:
        validate_song(resource)
    return image[32:-1024], validate_song, image[4]==4


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    if args.output.suffix != '.tater':
        parser.error('use a separate .tater output')
    try:
        build_collection(args.manifest, args.output, 'sloop-2.8.5', load, load,
                         ROOT/'port/installer/collection-sloop.mjs')
    except (OSError, ValueError) as error:
        parser.error(str(error))

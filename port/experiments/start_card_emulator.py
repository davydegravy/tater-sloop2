#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run the first fitted card against stock in fm1-emu. Results go in a new directory."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

from PIL import Image, ImageChops


def run_case(emulator, package, output, keys):
    output.mkdir()
    (output / "work").mkdir()
    with (output / "emulator.log").open("w") as log:
        subprocess.run([str(emulator), "--fwsc", str(package), "--ms", "4230",
                        "--keys", keys, "--snap", "2000,2630,3290,4050"],
                       cwd=output, stdout=log, stderr=subprocess.STDOUT, check=True)
    return {ms: Image.open(output / "work" / f"lcd_{ms}.bmp").convert("RGB")
            for ms in (2000, 2630, 3290, 4050)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("emulator", "stock", "fitted", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    play = "3500-3570:PLAY"
    # In fm1-emu a bare number addresses a matrix key. The default SLOOP
    # calibration maps 0 to printed [OCT-] and 1 to printed [OCT+].
    cases = {"stock": (args.stock, play),
             "just-play": (args.fitted, "2800-2970:0," + play),
             "no-course": (args.fitted, "2200-2280:1,2800-2970:0," + play)}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {name: pool.submit(run_case, args.emulator.resolve(), package.resolve(),
                                  output / name, keys) for name, (package, keys) in cases.items()}
        screens = {name: job.result() for name, job in jobs.items()}

    stock, direct, empty = (screens[name] for name in cases)
    for ms, title in ((2000, "start-card"), (2630, "empty-course"),
                      (3290, "just-play-tracks"), (4050, "playing")):
        empty[ms].save(output / f"{title}.png")
    assert stock[3290].size == (240, 240)
    # Some BMP writers expand RGB565 by shifting and some replicate bits.
    # Compare the native color values and both button frames on the real LCD.
    def rgb565(screen, point):
        r, g, b = screen.getpixel(point)
        return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3

    paper, ink = 0xfe54, 0x9000
    for ms in (2000, 2630):
        assert rgb565(empty[ms], (0, 0)) == paper
        assert rgb565(empty[ms], (8, 184)) == ink
    assert rgb565(empty[2000], (124, 184)) == ink
    assert rgb565(empty[2630], (124, 184)) == paper
    assert ImageChops.difference(stock[3290], stock[4050]).getbbox(), "Stock [PLAY] did not change the screen"
    assert ImageChops.difference(stock[2000], empty[2000]).getbbox(), "Missing startup card"
    assert ImageChops.difference(empty[2000], empty[2630]).getbbox(), "Missing empty-course reply"
    assert not ImageChops.difference(direct[2000], direct[2630]).getbbox(), "Startup card changed without input"
    for tested in (direct, empty):
        for ms in (3290, 4050):
            box = ImageChops.difference(tested[ms], stock[ms]).getbbox()
            assert box is None, f"Fitted and stock screens differ at {ms} ms within {box}"
    print("Direct and empty-course exits matched stock on TRACKS and after [PLAY], at every pixel.")


if __name__ == "__main__":
    main()

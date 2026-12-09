#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run the first fitted card against stock in fm1-emu. Results go in a new directory."""

import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import os
from pathlib import Path
import subprocess
import wave

from PIL import Image, ImageChops


def run_emulator(emulator, package, output, keys, duration, capture, timed_lcd=False):
    output.mkdir()
    (output / "work").mkdir()
    with (output / "emulator.log").open("w") as log:
        subprocess.run([str(emulator), "--fwsc", str(package), "--ms", str(duration),
                        "--keys", keys, *capture],
                       cwd=output, stdout=log, stderr=subprocess.STDOUT, check=True,
                       env={**os.environ, "FM1_LCD_TIMED": "1"} if timed_lcd else None)


def run_case(emulator, package, output, keys):
    run_emulator(emulator, package, output, keys, 4230, ["--snap", "2000,2630,3290,4050"])
    return {ms: Image.open(output / "work" / f"lcd_{ms}.bmp").convert("RGB")
            for ms in (2000, 2630, 3290, 4050)}


def octave_recording(emulator, package, output, dismiss):
    keys = ("2100-2280:OCTDN," if dismiss else "") + "2650-3210:C4,3420-3540:OCTDN,3700-4220:C4"
    run_emulator(emulator, package, output, keys, 4430, ["--wav", "notes.wav"])
    with wave.open(str(output / "notes.wav"), "rb") as wav:
        assert wav.getsampwidth() == 2
        frames = wav.readframes(wav.getnframes())
        rate, channels = wav.getframerate(), wav.getnchannels()
    # Stock's 808 Boom changes pitch during its attack. Measure both notes at
    # the same point in their decay, counting rising crossings.
    channel = array("h")
    channel.frombytes(frames)
    first_channel = channel[::channels]
    def rising_edges(start):
        part = first_channel[round(start * rate):round((start + 0.3) * rate)]
        assert max(part) - min(part) > 100
        return sum(a <= 0 < b for a, b in zip(part, part[1:]))
    high, low = rising_edges(2.58), rising_edges(3.64)
    assert low > 0 and abs(high - 2 * low) <= 2, (high, low)
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("emulator", "stock", "fitted", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    play = "3500-3570:PLAY"
    # The 0.4.0 batch runner spells the printed octave buttons OCTDN and OCTUP.
    cases = {"stock": (args.stock, play),
             "just-play": (args.fitted, "2800-2970:OCTDN," + play),
             "no-course": (args.fitted, "2200-2280:OCTUP,2800-2970:OCTDN," + play)}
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
    # Inspect the native colors. A framed control produces a long horizontal
    # edge; the unframed action caption below it does not.
    def rgb565(screen, point):
        r, g, b = screen.getpixel(point)
        return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3

    paper, ink = 0xfe54, 0x9000
    for ms, sides in ((2000, {"left", "right"}), (2630, {"left"})):
        screen = empty[ms]
        assert rgb565(screen, (0, 0)) == paper
        edges = []
        for y in range(180, 240):
            pixels = (rgb565(screen, (x, y)) for x in range(240))
            for color, group in groupby(enumerate(pixels), key=lambda pixel: pixel[1]):
                span = [x for x, _ in group]
                if color == ink and len(span) >= 25:
                    edges.append((span[0], span[-1], y))
        assert edges and max(y for _, _, y in edges) - min(y for _, _, y in edges) >= 12, (ms, edges)
        assert all(25 <= x1 - x0 + 1 <= 72 for x0, x1, _ in edges), (ms, edges)
        assert {"left" if x1 < 120 else "right" for x0, x1, _ in edges} == sides, (ms, edges)
    assert ImageChops.difference(stock[3290], stock[4050]).getbbox(), "Stock [PLAY] did not change the screen"
    assert ImageChops.difference(stock[2000], empty[2000]).getbbox(), "Missing startup card"
    assert ImageChops.difference(empty[2000], empty[2630]).getbbox(), "Missing empty-course reply"
    assert not ImageChops.difference(direct[2000], direct[2630]).getbbox(), "Startup card changed without input"
    for tested in (direct, empty):
        for ms in (3290, 4050):
            box = ImageChops.difference(tested[ms], stock[ms]).getbbox()
            assert box is None, f"Fitted and stock screens differ at {ms} ms within {box}"
    print("Direct and empty-course exits matched stock on TRACKS and after [PLAY], at every pixel.")
    with ThreadPoolExecutor(max_workers=2) as pool:
        audio = [pool.submit(octave_recording, args.emulator.resolve(), package.resolve(),
                             output / name, dismiss)
                 for name, package, dismiss in (("octave-stock", args.stock, False),
                                                ("octave-fitted", args.fitted, True))]
        assert audio[0].result() == audio[1].result(), "The octave recordings differ"
    print("The first note and the note played one octave down matched stock sample for sample.")
    timed = output / "timed-lcd"
    run_emulator(args.emulator.resolve(), args.fitted.resolve(), timed,
                 "2300-2400:PLAY,3900-4070:OCTDN", 4850,
                 ["--snap", "2000,2700,3100,3550,4700"], timed_lcd=True)
    for ms in (2000, 2700, 3100, 3550):
        with Image.open(timed / "work" / f"lcd_{ms}.bmp") as screen:
            assert not ImageChops.difference(empty[2000], screen.convert("RGB")).getbbox(), ms
    transport = (103, 3, 118, 18)
    with Image.open(timed / "work/lcd_4700.bmp") as screen:
        assert stock[4050].crop(transport).tobytes() == screen.convert("RGB").crop(transport).tobytes()
    print("With LCD transfer timing enabled, the card stayed intact while SLOOP played underneath.")


if __name__ == "__main__":
    main()

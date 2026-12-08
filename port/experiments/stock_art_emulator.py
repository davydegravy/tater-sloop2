#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare the LCD before and after packing the stock artwork, including USB rescue."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from usb_emulator import run_shot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "previous", "fitted", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    cases = (
        ("stock-logo", 650, ""),
        ("rescue", 1500, "0:OCTDN"),
        ("welcome", 1850, ""),
        ("tracks", 3200, "2400:OCTDN,2520:OCTDN^"),
        ("synth-page", 3650, "2400:OCTDN,2520:OCTDN^,3010:ENV,3130:ENV^"),
    )

    def capture(target):
        name, time, keys, firmware, phase = target
        directory = args.output / name / phase
        shot = run_shot(args.emulator, firmware, directory, duration=time, keys=keys,
                        cable=False, timed_lcd=True)
        with Image.open(shot.panel) as panel:
            screen = panel.crop((370, 42, 850, 522)).resize((240, 240), Image.Resampling.NEAREST)
        if len(screen.getcolors(240 * 240)) < 2:
            raise ValueError(f"Blank {name} capture from {firmware}")
        screen.save(directory / "lcd.png")
        return screen.tobytes()

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [(name, [pool.submit(capture, (name, time, keys, fw, label))
                           for label, fw in (("previous", args.previous), ("fitted", args.fitted))])
                   for name, time, keys in cases]
        seen = set()
        for name, (previous, fitted) in futures:
            before = previous.result()
            if fitted.result() != before:
                raise ValueError(f"LCD differs on {name}")
            if before in seen:
                raise ValueError(f"{name} repeats another screen")
            seen.add(before)
            print(f"{name}: all 57,600 LCD pixels match.")


if __name__ == "__main__":
    main()

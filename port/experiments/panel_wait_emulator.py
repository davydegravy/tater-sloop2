#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the computer's waiting card and its panel light with fm1-live 0.4.0."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
import re
import sys

from usb_emulator import run_shot, sysex

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from tater_host import claim, state


GUIDE = 78
OCT_DOWN = 0
TIMES = (2540, 2580, 2620, 2680, 2720, 2830, 3050, 3180)


def sample(emulator, firmware, output, ms):
    messages = [(2200, sysex(GUIDE, claim("sloop-2.8.5"))),
                (2290, sysex(GUIDE, (1,))), (2490, sysex(GUIDE, (1,)))]
    shot = run_shot(emulator, firmware, output / str(ms), duration=ms, usb=messages,
                    keys="2340:OCTUP,2420:OCTUP^", timed_lcd=True)
    shot.expect_reply(GUIDE, (8, 0), 2200, 2230)
    states = []
    for time in (2290, 2490):
        replies = shot.replies(GUIDE, time, time + 30)
        assert len(replies) == 1, (shot.log, replies)
        states.append(state(replies[0]))
    before, after = states
    assert before[:4] == (2, 0, 0, 1) and before == after, (shot.log, before, after)
    assert shot.leds.keys() == set(range(14)), (shot.log, shot.leds)
    assert all(value == 0.002 for key, value in shot.leds.items() if key != OCT_DOWN), (shot.log, shot.leds)

    line = re.search(r"at (\d+) ms; LEDs lit: \[([^\]]*)\]", shot.log.read_text())
    assert line and int(line[1]) == ms and line[2] in ("", str(OCT_DOWN)), shot.log
    return ms, line[2], shot.leds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "firmware", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()

    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(sample, args.emulator, args.firmware, args.output, ms) for ms in TIMES]
        samples = [job.result() for job in jobs]
    duty = {ms: leds.get(OCT_DOWN, 0) for ms, _, leds in samples}
    assert all(duty[ms] > 0.07 for ms in (2580, 2680, 3180)), duty
    assert duty[2830] == 0.002, duty

    with (args.output / "samples.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(("case", "emulated_ms", "lit_matrix_ids", "led_duty_fractions"))
        for ms, lit, leds in samples:
            writer.writerow(("computer-wait", ms, lit,
                             " ".join(f"{key}:{value:.3f}" for key, value in leds.items())))
    print("Only [OCT-] blinked while the FM-1 waited for the computer's first prompt.")
    print("The waiting state survived an early [OCT+] press and release.")


if __name__ == "__main__":
    main()

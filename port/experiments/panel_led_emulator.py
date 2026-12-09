#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the startup card and stock panel lights with fm1-live 0.4.0."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import os
from pathlib import Path
import re
import subprocess


STEP = 20  # Emulated milliseconds between panel snapshots.
WINDOW = range(2200, 3481, STEP)
# Stock's panel table maps the printed [OCT-] and [OCT+] to matrix IDs 0 and 1.
OCT_DOWN, OCT_UP = 0, 1
NOTE_KEY = 21  # The emulator's n7 is note index 7, starting from matrix ID 14.
SEQ_KEY, SEQ_GUIDES = 11, {14, 21, 28, 35}


def capture(emulator, package, output, case, keys, ms):
    directory = output / case / str(ms)
    (directory / "work").mkdir(parents=True)
    # This version's live runner accepts press times such as 1880:OCTUP.
    # The batch runner's start-end form is ignored by this version of --shot.
    env = dict(os.environ, FM1_BENCH_KEYS=keys, FM1_NO_PLAY="1", FM1_LCD_TIMED="1")
    result = subprocess.run(
        [str(emulator), "--fwsc", str(package), "--midi", "none", "--shot", str(ms)],
        cwd=directory, env=env, capture_output=True, text=True, timeout=30,
    )
    log = directory / "emulator.log"
    log.write_text(result.stdout + result.stderr)
    result.check_returncode()
    line = re.search(r"at (\d+) ms; LEDs lit: \[([^\]]*)\]", result.stdout)
    assert line and int(line[1]) == ms, log
    lit = tuple(map(int, line[2].split(", "))) if line[2] else ()
    fractions = next((line.split(": ", 1)[1] for line in result.stdout.splitlines()
                      if line.startswith("LED on-fractions: ")), "")
    return lit, {int(key): float(value) for key, value in
                 (pair.split(":") for pair in fractions.split())}


def check_blink(results, name, expected):
    active = []
    expected_ids = set(expected)
    for ms in WINDOW:
        lit, fractions = results[name, ms]
        assert lit in ((), expected), (name, ms, lit)
        assert fractions.keys() == set(range(14)), (name, ms, fractions)
        assert all(v == 0.002 for k, v in fractions.items() if k not in expected_ids), (name, ms, fractions)
        assert all(fractions[k] >= 0.002 for k in expected_ids), (name, ms, fractions)
        active.append(bool(lit))
    rises = [ms for ms, was_lit, lit in zip(WINDOW[1:], active, active[1:])
             if not was_lit and lit]
    falls = [ms for ms, was_lit, lit in zip(WINDOW[1:], active, active[1:])
             if was_lit and not lit]
    # Ignore any partial pulse cut by either edge of the sample window.
    assert len(rises) >= 4, (name, rises, falls)
    pulses = list(zip(rises, (end for end in falls if end > rises[0])))
    assert len(pulses) >= 4, (name, rises, falls)
    # The emulator measures duty over the preceding 40 ms.
    assert all(60 <= end - start <= 120 for start, end in pulses), (name, pulses)
    # A 20 ms sample grid can miss the center of a short pulse. Require a
    # foreground pulse each time and near-full duty on each prompted button.
    for key in expected:
        peaks = [max(results[name, ms][1][key] for ms in range(start, end, STEP))
                 for start, end in pulses]
        assert min(peaks) >= 0.070 and max(peaks) >= 0.080, (name, key, peaks)
    gaps = [second - first for first, second in zip(rises, rises[1:])]
    short_gaps = [gap < 250 for gap in gaps]
    assert all(a != b for a, b in zip(short_gaps, short_gaps[1:])), (name, gaps)
    assert all(abs(gap - (125 if gap < 250 else 375)) <= 35 for gap in gaps), (name, gaps)
    assert all(abs(later - earlier - 500) <= 30 for earlier, later in zip(rises, rises[2:])), (name, rises)
    print(f"{name}: LED IDs {expected} detected at {pulses} ms, backlit between pulses")
    return rises


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("emulator", "stock", "fitted", "output"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    emulator, fitted, stock, output = (path.resolve() for path in
                                       (args.emulator, args.fitted, args.stock, args.output))
    output.mkdir(parents=True)
    keys_to_exit = "2600:OCTDN"
    keys_to_reply = "1880:OCTUP"
    stock_note = "4040:n7"
    stock_times = (3200, 4450)
    cases = {
        "welcome": (fitted, "", WINDOW),
        "no-course": (fitted, keys_to_reply, WINDOW),
    }
    exits = {"stock": (stock, ""),
             "direct-dismissal": (fitted, keys_to_exit + ","),
             "reply-dismissal": (fitted, f"{keys_to_reply},{keys_to_exit},")}
    for name, (package, keys) in exits.items():
        cases[name] = (package, keys + stock_note, stock_times)
        cases[name + "-seq"] = (package, keys + "4040:SEQ", (4450,))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = {(name, ms): pool.submit(capture, emulator, package, output, name, keys, ms)
                for name, (package, keys, times) in cases.items() for ms in times}
        results = {sample: future.result() for sample, future in jobs.items()}

    with (output / "samples.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("case", "emulated_ms", "lit_matrix_ids", "led_duty_fractions"))
        for (name, ms), (lit, fractions) in results.items():
            writer.writerow((name, ms, " ".join(map(str, lit)),
                             " ".join(f"{key}:{value:.3f}" for key, value in fractions.items())))

    welcome = check_blink(results, "welcome", (OCT_DOWN, OCT_UP))
    reply = check_blink(results, "no-course", (OCT_DOWN,))
    for edge in welcome:
        assert any(abs(edge - other) <= STEP for other in reply), (welcome, reply)

    before, after = (results["stock", ms][0] for ms in stock_times)
    assert before and OCT_DOWN not in before and OCT_UP not in before, before
    assert set(after) == {*before, NOTE_KEY}, (before, after)
    seq, dim = results["stock-seq", 4450]
    assert seq == (SEQ_KEY,) and dim.keys() == {SEQ_KEY, *SEQ_GUIDES}, (seq, dim)
    assert all(0 < dim[key] < 0.010 for key in SEQ_GUIDES), dim
    for mode, times in (("", stock_times), ("-seq", (4450,))):
        for exit_name in ("direct-dismissal", "reply-dismissal"):
            name = exit_name + mode
            for ms in times:
                check_stock(results, name, "stock" + mode, ms)
    print(f"Both exits matched stock idle {before}, note {after}, and [SEQ] {seq} with four dim guides.")


def check_stock(results, name, stock, ms):
    actual, fractions = results[name, ms]
    expected, stock_fractions = results[stock, ms]
    assert actual == expected, (name, ms, actual, expected)
    assert fractions.keys() == (stock_fractions.keys() | set(range(14))), (name, ms, fractions, stock_fractions)
    assert all(fractions[k] == 0.002 for k in set(range(14)) - stock_fractions.keys()), (name, ms, fractions)
    assert all(abs(value - stock_fractions[key]) < 0.005
               for key, value in fractions.items() if key in stock_fractions), (name, ms, fractions, stock_fractions)


if __name__ == "__main__":
    main()

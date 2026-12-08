#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare all 512 factory drum sounds through the USB audio output of two actual FM-1 images."""

import argparse
import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys

from usb_emulator import run_shot, sysex

# Same lane order/GM notes as the upstream per-kit level calibrator (tests/drum_level.c).
NOTES = (36, 38, 39, 42, 46, 43, 48, 49, 51, 70, 63, 37, 56, 75, 35, 40)
PER_HIT = 160  # ms, leaving the front of every hit audible
BETWEEN_KITS = 240
BLOCK = 4
FIRST = 3300


def measure(emulator, fw, out, base, fitted):
    reads = []
    schedule = []
    for i in range(BLOCK):
        kit = 5 + base + i  # SLOOP's 0..4 are sampled, 5..36 are the 32 factory synth kits
        t = FIRST + i * (16 * PER_HIT + BETWEEN_KITS)
        args = (3, 63, kit, 64)  # drum track's native P_E0 = KIT, v14
        schedule.append((t - 120, sysex(31, args)))
        reads.append((t - 120, bytes(args)))
        for j, note in enumerate(NOTES):
            schedule += [(t+j*PER_HIT, bytes([0x99, note, 110])),
                         (t+j*PER_HIT+80, bytes([0x89, note, 0]))]
    duration = FIRST + BLOCK * (16 * PER_HIT + BETWEEN_KITS)
    run = run_shot(emulator, fw, out, duration=duration, usb=schedule,
                   keys="2400:OCTDN,2460:OCTDN^" if fitted else "", record_usb_audio=True)
    for t, packet in reads:
        run.expect_reply(31, packet, t, t+100)
    log = run.log.read_text()
    streaming = re.search(r"usb\s+(\d+): audio: streaming at 44100 Hz", log)
    if not streaming or "0 of them underruns" not in log:
        raise ValueError(f"USB audio interface or underrun at {run.log}")
    samples = array.array("h")
    samples.frombytes((out / "usb-audio.s16le").read_bytes())
    if sys.byteorder != "little":
        samples.byteswap()
    # Anchor the waveform to the first kick. Boot-to-enumeration time can differ.
    onset = next(i // 2 for i, v in enumerate(samples) if abs(v) > 32)
    if abs(onset / 44.1 - (FIRST - int(streaming[1]))) > 35:
        raise ValueError(f"unexpected audio start at {run.log}")
    energy = []
    for i in range(BLOCK):
        power = []
        for j in range(16):
            ms = i * (16 * PER_HIT + BETWEEN_KITS) + j * PER_HIT
            a = (onset + round(ms * 44.1)) * 2
            segment = samples[a:a + round(PER_HIT * 44.1) * 2]
            if not segment or max(map(abs, segment)) < 64:
                raise ValueError(f"silent factory kit {base+i+1} lane {j+1}: {run.log}")
            power.append(sum(v*v for v in segment))
        energy.append(sum(power))
    return energy


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "stock", "fitted", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    ratios = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for base in range(0, 32, BLOCK):
            runs = [pool.submit(measure, args.emulator, fw, args.output / label / str(base + 1),
                                base, label == "fitted") for label, fw in (("stock",args.stock),("fitted",args.fitted))]
            stock, fitted = [f.result() for f in runs]
            batch = [(b/a)**0.5 for a,b in zip(stock,fitted)]
            ratios.extend(batch)
            print(f"Kits {base+1}–{base+BLOCK}: " + ", ".join(f"{r:.4f}" for r in batch), flush=True)
    if min(ratios) < 0.90 or max(ratios) > 1.10:
        raise ValueError("stock and fitted per-kit RMS differ by more than 10 percent")
    print(f"All 32 kit selections acknowledged, all 512 hits audible; RMS ratio {min(ratios):.4f}–{max(ratios):.4f}.")


if __name__ == "__main__":
    main()

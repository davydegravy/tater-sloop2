#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Capture the four-bar HOUSE ONE loop from the standalone lesson, at the emulator's stereo PCM level."""
import argparse
from array import array
from concurrent.futures import ThreadPoolExecutor
import hashlib
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import wave

from hello_emulator import ACTIONS, keys_for
from hello_song_emulator import disk_song

RATE = 44100
FRAME_BYTES = 4


def take(emulator, firmware, seed, directory, actions, end_ms):
    directory.mkdir()
    flash = directory / "flash.bin"
    shutil.copyfile(seed, flash)
    raw = directory / "output.s16le"
    env = {key: value for key, value in os.environ.items() if not key.startswith("FM1_")}
    env.update(FM1_NO_PLAY="1", FM1_BENCH_KEYS=keys_for(actions), FM1_BENCH_WAV=str(raw))
    with (directory / "emulator.log").open("w") as log:
        subprocess.run([str(emulator), "--fwsc", str(firmware), "--midi", "none",
                        "--flash", str(flash), "--bench", str(end_ms)],
                       cwd=directory, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)
    return raw.read_bytes(), flash


def capture(emulator, firmware, seed, output, work):
    work.mkdir(parents=True)
    play_time, stop_time = (t for t, key in ACTIONS if key == "PLAY")
    setup = [a for a in ACTIONS if a[0] < play_time]
    with ThreadPoolExecutor(max_workers=2) as pool:
        song = pool.submit(take, emulator, firmware, seed, work / "play", [*setup, (play_time, "PLAY")], stop_time)
        control = pool.submit(take, emulator, firmware, seed, work / "stopped", setup, stop_time)
        audio, flash = song.result()
        silent, _ = control.result()
    # The reference boot differs only in omitting PLAY. This finds the first
    # output frame from transport even though the PCM stream starts after boot.
    if len(audio) != len(silent) or len(audio) % FRAME_BYTES:
        raise ValueError("capture durations differ")
    first_change = next((i for i,(left,right) in enumerate(zip(audio, silent)) if left != right), None)
    if first_change is None:
        raise ValueError("PLAY did not start audible playback")
    start = first_change // FRAME_BYTES
    if abs(start / RATE - play_time / 1000) > .3:
        raise ValueError("first transport audio did not coincide with the PLAY press")
    projects, _ = disk_song(flash)
    if projects[0] != projects[4] or projects[0][72] != 1:
        raise ValueError("the stock working loop does not match section C with lead selected")
    bpm = struct.unpack_from("<h", projects[4], 8)[0]  # stock persisted section C
    if bpm != 122:
        raise ValueError(f"unexpected native section tempo {bpm}")
    length = round(RATE * 60 * 16 / bpm)
    clip = audio[start * FRAME_BYTES:(start + length) * FRAME_BYTES]
    if len(clip) != length * FRAME_BYTES:
        raise ValueError("capture ended before four bars")
    samples = array("h")
    samples.frombytes(clip)
    if sys.byteorder != "little":
        samples.byteswap()
    left, right = samples[::2], samples[1::2]
    if left == right or not any(left) or not any(right):
        raise ValueError("both distinct stereo channels must carry signal")
    wav_file = work / "trimmed.wav"
    with wave.open(str(wav_file), "wb") as wav:
        wav.setparams((2, 2, RATE, length, "NONE", "not compressed"))
        wav.writeframes(clip)
    subprocess.run(["flac", "--silent", "--verify", "--no-padding", "-8",
                    "-o", str(output), str(wav_file)], check=True)
    restored = subprocess.check_output(["flac", "--silent", "--decode", "--stdout",
                                        "--force-raw-format", "--endian=little", "--sign=signed",
                                        str(output)])
    if restored != clip:
        raise ValueError("FLAC round-trip changed the trimmed PCM")
    for name, channel in (("Left", left), ("Right", right)):
        peak = max(abs(v) for v in channel)
        rms = math.sqrt(sum(v*v for v in channel) / length)
        print(f"{name}: peak {peak}, RMS {rms:.2f}")
    print(f"First transport audio frame {start}; {length} frames at {RATE} Hz; {length/RATE:.6f} seconds")
    print("PCM SHA-256", hashlib.sha256(clip).hexdigest())
    print("FLAC SHA-256", hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("emulator", "firmware", "seed", "output", "new_work_directory"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    capture(args.emulator.resolve(), args.firmware.resolve(), args.seed.resolve(),
            args.output.resolve(), args.new_work_directory.resolve())

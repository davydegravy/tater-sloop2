#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Use the generated stock headers from a prepared 2.8.5 build.
set -eu
gen=$(cd "${1:?usage: course_state_host.sh GENERATED_HEADER_DIRECTORY}" && pwd)
root=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
git -C "$root/firmware" archive HEAD firmware tests | tar -x -C "$scratch"
patch --quiet -d "$scratch" -p1 < "$root/port/course-state.patch"
"${CC:-cc}" -O1 -w -I"$scratch/tests" -I"$gen" -I"$scratch/firmware/src" \
    -I"$scratch/firmware/hal" -I"$root/player" -I"$root/port" \
    "$root/port/experiments/course_state_host.c" -lm -o "$scratch/state-check"
"$scratch/state-check"
python3 -B "$root/port/pack_course.py" "$scratch/course.tater"
"${CC:-cc}" -O1 -w -I"$scratch/tests" -I"$gen" -I"$scratch/firmware/src" \
    -I"$scratch/firmware/hal" -I"$root/player" -I"$root/port" \
    "$root/port/experiments/course_setup_host.c" -lm -o "$scratch/setup-check"
python3 -B "$root/port/experiments/collections_check.py" "$scratch/setup-check"
"$scratch/setup-check" "$scratch/course.tater" 0 "$scratch/plain.pcm"
"$scratch/setup-check" "$scratch/course.tater" 63 "$scratch/wobble.pcm"
python3 - "$scratch/plain.pcm" "$scratch/wobble.pcm" <<'PY'
from array import array
from math import sqrt
from pathlib import Path
import sys

plain, wobble = (array("i", Path(p).read_bytes()) for p in sys.argv[1:])
assert len(plain) == len(wobble) == 2 * 131072
rms = sqrt(sum((a - b) ** 2 for a, b in zip(plain, wobble)) / len(plain))
assert rms > 1000, f"Lesson 22 bass filter changed by only {rms:.2f} RMS"
print(f"Native setup and lesson 22 audio passed, full filter depth changed PCM by {rms:.2f} RMS")
PY
"$scratch/setup-check" "$scratch/course.tater" plain23 "$scratch/beat.pcm"
"$scratch/setup-check" "$scratch/course.tater" fill23 "$scratch/fill.pcm"
python3 - "$scratch/beat.pcm" "$scratch/fill.pcm" <<'PY'
from array import array
from math import sqrt
from pathlib import Path
import sys

beat, fill = (array("i", Path(p).read_bytes()) for p in sys.argv[1:])
assert len(beat) == len(fill) == 7000 * 32 * 2
first = next(i for i, (a, b) in enumerate(zip(beat, fill)) if a != b) / (44100 * 2)
assert 3.4 < first < 3.7, f"Lesson 23 fill first changed the track at {first:.3f} s"
rms = sqrt(sum((a-b)**2 for a,b in zip(beat,fill)) / len(beat))
assert rms > 100, f"Lesson 23 fill changed audio by only {rms:.2f} RMS"
print(f"Lesson 23 saved A unchanged, B's fill first sounded at {first:.3f} s, PCM change {rms:.2f} RMS")
PY

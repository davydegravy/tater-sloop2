#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Compare every authored Hello screen against the original on-device lesson."""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

FIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FIT / "tools"))
from tater_scene import BLACK, FIRST_CONTROL, FONT, WHITE, compile_step_scene, read_authored_lesson

# Only these two lines of the original reference sheet teach a different count.
# The digests are of the complete corrected card/strip in little-endian RGB565.
EDITED = {
    9: (41, 59, "49be3146a1e3d9587cb2f6538f3d673db4fe44d01b605a332de8ff08f3b0ebef"),
    11: (7, 27, "f41cc4b1aa8dfbcc56c4d045d687eed7b1e8cf39b95ae8293787eb9f899a20e3")
}
HOLD = {3: 1, 4: 14+WHITE[4], 6: 14+BLACK[1], 10: 12}


def rgb565(image):
    raw = bytearray()
    for r, g, b in image.convert("RGB").getdata():
        color = (r >> 3) << 11 | (g >> 2) << 5 | b >> 3
        raw.extend(struct.pack("<H", color))
    return bytes(raw)


def host_renderer(work, font=FONT):
    subprocess.run([sys.executable, FIT/"firmware/tools/gen_font.py", work/"felucca_font.h"],
                   check=True, stdout=subprocess.DEVNULL)
    exe = work/"render"
    includes = [work, FIT/"firmware/firmware/src", FIT/"firmware/firmware/hal", FIT/"port", FIT/"player"]
    subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-O1", "-fsanitize=undefined",
                    *["-I" + str(p) for p in includes], Path(__file__).with_name("hello_scene_host.c"),
                    "-o", exe], check=True)
    def render(scene, held=-1, encoder=None, fill=0):
        packed = work/"scene"
        packed.write_bytes(scene)
        dial = [] if encoder is None else [str(encoder), str(fill)]
        return subprocess.check_output([exe, font, packed, str(held), *dial])
    return render


def check_held(scene, control, resting, pressed):
    """A press changes only the rectangles naming this particular control."""
    regions = []
    at = 1
    while at < len(scene):
        tag = scene[at]
        if tag < 128:
            at += 3 + (tag & 63)
        else:
            if tag == FIRST_CONTROL + control:
                regions.append(scene[at+1:at+5])
            at += 5
    ink = set()
    for x, y, w, h in regions:
        ink.update(240*row + col for row in range(y, y+h) for col in range(x, x+w))
    changed = {i for i, (a, b) in enumerate(zip(struct.iter_unpack("<H", resting),
                                                 struct.iter_unpack("<H", pressed))) if a != b}
    assert changed <= ink and len(changed) > len(ink) // 2, (control, len(changed), len(ink))


def compare(sheet, scenes, render, screens):
    original = Image.open(sheet).convert("RGB")
    assert original.size == (1510, 1010), "expected the original 21-screen Hello sheet"
    count = pixels = 0
    for step, scene in enumerate(scenes, 1):
        if not scene:
            continue
        top = scene[0]
        x, y = 10 + (count % 6) * 250, 10 + (count // 6) * 250
        expected = rgb565(original.crop((x, y+top, x+240, y+240)))
        if screens:
            with Image.open(screens / f"step-{step:02}.png") as im:
                assert im.size == (240, 240)
                actual = rgb565(im.crop((0, top, 240, 240)))
        else:
            raw = render(scene)
            assert len(raw) == 240*240*2
            if step in HOLD:
                check_held(scene, HOLD[step], raw, render(scene, HOLD[step]))
            actual = raw[top*480:]
        if step in EDITED:
            a, b, digest = EDITED[step]
            assert actual[:a*480] == expected[:a*480] and actual[b*480:] == expected[b*480:], step
            assert hashlib.sha256(actual).hexdigest() == digest, step
        else:
            assert actual == expected, f"step {step} differs from the original"
            pixels += len(actual) // 2
        count += 1
    assert count == 21
    if screens:
        # Step 21 plays the fast phrase while step 20's words stay in view.
        with Image.open(screens / "step-20.png") as big, Image.open(screens / "step-21.png") as play:
            assert rgb565(big) == rgb565(play), "the silent run changed the Faster card"
    print(f"{count} scenes passed. {pixels:,} pixels matched on 19 original scenes. "
          "Both four-track replacements matched their complete expected image.")


def save_strip_pair(screens, output):
    pair = Image.new("RGB", (484, 240), (255, 255, 255))
    with Image.open(screens/"strip-14500.png") as first, Image.open(screens/"strip-14900.png") as second:
        assert first.size == second.size == (240, 240)
        strip = (0, 205, 240, 240)
        stock = (0, 0, 240, 205)
        assert first.crop(strip).tobytes() == second.crop(strip).tobytes()
        assert first.crop(stock).tobytes() != second.crop(stock).tobytes()
        pair.paste(first, (0, 0))
        pair.paste(second, (244, 0))
    pair.save(output)


def capture_hold(work, render, scene, emulator, firmware, seed, output):
    from five_step_emulator import save_screen
    from usb_emulator import run_shot
    flash = work/"held.bin"
    shutil.copyfile(seed, flash)
    # Start the packed lesson, dismiss its first card, then hold the illustrated
    # button on the second card while the display transfer model is enabled.
    keys = "2400:OCTUP,2495:OCTUP^,4500:OCTUP,4595:OCTUP^,5250:OCTUP"
    held = run_shot(emulator, firmware, work/"held", flash=flash, keys=keys,
                    duration=5800, cable=False, timed_lcd=True)
    save_screen(held, output)
    with Image.open(output) as image:
        assert rgb565(image) == render(scene, 1), "held OCT+ differs from native drawing"
    print("The held OCT+ card matched the native renderer across all 57,600 LCD pixels.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="original tutorial/lessons/screens/01-hello.png")
    parser.add_argument("--screens", type=Path, help="emulator output containing step-NN.png; defaults to the host renderer")
    parser.add_argument("--capture-held", nargs=4, type=Path,
                        metavar=("EMULATOR", "FIRMWARE", "COURSE_FLASH", "OUTPUT_PNG"),
                        help="capture and check the held frame on disposable emulator flash")
    parser.add_argument("--strip-pair", type=Path,
                        help="save the 14,500 and 14,900 ms timed-LCD captures from --screens side by side")
    args = parser.parse_args()
    if args.strip_pair and not args.screens:
        parser.error("--strip-pair needs --screens")
    steps = read_authored_lesson(FIT/"port/fixtures/01-hello.md")[3]
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        draw = host_renderer(work) if args.capture_held or not args.screens else None
        scenes = [compile_step_scene(s) for s in steps]
        compare(args.reference, scenes, draw, args.screens)
        if args.strip_pair:
            save_strip_pair(args.screens, args.strip_pair)
        if args.capture_held:
            capture_hold(work, draw, scenes[2], *args.capture_held)

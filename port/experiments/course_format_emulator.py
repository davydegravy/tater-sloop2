#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Try sending a format-2 course while an earlier FM-1 is running a valid format-1 course."""

import argparse
import hashlib
from pathlib import Path
import sys

from course_usb_emulator import BEFORE, CAPS, COURSE, IDENTITY, INSTALLED, SLOTS
from course_usb_emulator import guide, read_pack, require_slots, run_install
from sender_usb_emulator import replay
from stock_usb_emulator import prepare_neighbor_kit, sample_bytes
from usb_emulator import run_shot

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "port"), str(ROOT / "tools")]
from send_course import send_course


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "earlier_firmware", "v1_course", "v2_course", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--current-firmware", type=Path,
                        help="also verify the sender's format-2 transfer on a newer target")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    flash = prepare_neighbor_kit(args.emulator, args.earlier_firmware, args.output / "kit")
    v1_header, v1_payload = read_pack(args.v1_course)
    assert v1_payload.startswith(b"T2C1")
    run_install(args.emulator, args.earlier_firmware, args.output / "install-v1", flash,
                v1_header, v1_payload, BEFORE, True)
    existing = run_shot(args.emulator, args.earlier_firmware, args.output / "reboot",
                        duration=2400, usb=[(2200, guide(SLOTS))], flash=flash)
    require_slots(existing, INSTALLED, 2200)
    before = hashlib.sha256(flash.read_bytes()).digest()

    image = args.v2_course.read_bytes()
    assert image[32:36] == b"T2C2"
    requests = []

    def exchange(request):
        # The headless host runs timed USB scripts. Use the preceding requests at
        # the same times on each reboot, returning the most recent real response.
        requests.append(bytes(request))
        if requests != [bytes([CAPS]), bytes([14])][:len(requests)]:
            raise AssertionError(f"Unexpected request: {request.hex()}")
        times = [2000 + i * 100 for i in range(len(requests))]
        shot = run_shot(args.emulator, args.earlier_firmware, args.output / f"request-{len(requests)}",
                        duration=times[-1] + 250,
                        usb=[(at, guide(body[0], body[1:])) for at, body in zip(times, requests)],
                        flash=flash)
        replies = shot.replies(COURSE, times[-1])
        assert len(replies) == 1 and replies[0][0] == request[0], (shot.log, replies)
        assert shot.flash_operations == 0, shot.log
        if request[0] == CAPS:
            assert replies[0] == IDENTITY
        else:
            assert replies[0][1] != 0, replies
        return replies[0]

    try:
        send_course(image, exchange)
    except ValueError as error:
        assert "cannot read this course format" in str(error), error
        print(error)
    else:
        raise AssertionError("Earlier firmware accepted format 2")
    assert requests == [bytes([CAPS]), bytes([14])], requests
    assert hashlib.sha256(flash.read_bytes()).digest() == before
    print("Earlier firmware received only CAPS and FORMATS. Zero flash operations.")
    print(f"Whole flash, including the original course and USR3+4 kit, retained SHA-256 {before.hex()}.")

    if args.current_firmware:
        verify_format_two(args, image, v1_header, v1_payload)


def verify_format_two(args, image, v1_header, v1_payload):
    firmware = args.current_firmware
    dest = args.output / "current"
    flash = prepare_neighbor_kit(args.emulator, firmware, dest / "kit")
    run_install(args.emulator, firmware, dest / "install-v1", flash,
                v1_header, v1_payload, BEFORE, True)
    neighbors = {k: sample_bytes(flash, k) for k in (0, 2, 3)}
    # Read the discovery replies from firmware. Replay the resulting sender
    # requests and verify every real ACK in the final emulator run.
    queries = [(2000, CAPS), (2100, 14), (2200, SLOTS)]
    probe = run_shot(args.emulator, firmware, dest / "probe", duration=2450,
                     usb=[(time, guide(op)) for time, op in queries], flash=flash)
    observed = {bytes([op]): probe.replies(COURSE, time, time + 100)[0] for time, op in queries}
    assert observed[bytes([CAPS])] == IDENTITY
    assert observed[bytes([14])] == bytes([14, 0, 1, 2])
    require_slots(probe, INSTALLED, 2200)
    requests = []

    def exchange(body):
        requests.append(bytes(body))
        return observed.get(bytes(body), bytes([body[0], 0]))

    assert send_course(image, exchange) == 1
    assert [r[0] for r in requests] == [CAPS, 14, SLOTS, 3] + [4] * ((len(image) - 32 + 255) // 256) + [5]
    replay(args.emulator, firmware, dest / "replace-with-v2", flash, requests, observed)
    boot = run_shot(args.emulator, firmware, dest / "reboot", duration=2400,
                    usb=[(2100, guide(SLOTS))], flash=flash)
    require_slots(boot, INSTALLED, 2100)
    installed = sample_bytes(flash, 1)
    assert installed[:32] == image[:32] and installed[512:512 + len(image) - 32] == image[32:]
    assert neighbors == {k: sample_bytes(flash, k) for k in neighbors}
    print("New firmware advertised both formats. The sender replaced USR2, preserved the other three slots,"
          " and rebooted with the exact format-2 course.")


if __name__ == "__main__":
    main()

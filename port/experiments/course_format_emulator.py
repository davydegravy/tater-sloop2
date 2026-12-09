#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check format negotiation against earlier firmware with a real course and sample kit installed."""

import argparse
import hashlib
from pathlib import Path
import sys

from course_usb_emulator import BEFORE, CAPS, COURSE, IDENTITY, INSTALLED, SLOTS
from course_usb_emulator import BEGIN, begin, guide, read_pack, require_rejection, require_slots, run_install
from sender_usb_emulator import replay
from stock_usb_emulator import prepare_neighbor_kit, sample_bytes
from usb_emulator import run_shot

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "port"), str(ROOT / "tools")]
from send_course import send_course


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "earlier_firmware", "installed_course", "new_course", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--current-firmware", type=Path,
                        help="also verify the sender's transfer on a newer target")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    flash = prepare_neighbor_kit(args.emulator, args.earlier_firmware, args.output / "kit")
    header, payload = read_pack(args.installed_course)
    assert (header[4] == 1 and payload[:4] in (b"T2C1", b"T2C2", b"T2C4")) or (header[4] == 2 and payload[:4] == b"T2C4")
    prior = int(chr(payload[3]))
    run_install(args.emulator, args.earlier_firmware, args.output / "install-prior", flash,
                header, payload, BEFORE, True)
    existing = run_shot(args.emulator, args.earlier_firmware, args.output / "reboot",
                        duration=2400, usb=[(2200, guide(SLOTS))], flash=flash)
    require_slots(existing, INSTALLED, 2200)
    before = hashlib.sha256(flash.read_bytes()).digest()

    image = args.new_course.read_bytes()
    extension = prior == 4
    assert image[4] == (header[4] + 1 if extension else 1)
    assert image[32:36] == (b"T2C4" if extension else f"T2C{prior + 1}".encode())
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
        elif prior == 1:
            assert replies[0][1] != 0, replies
        elif extension:
            expected = bytes((14, 0, 1, 2, 3, 4)) + (bytes((0x40,)) if header[4] == 2 else b"")
            assert replies[0] == expected, replies
        else:
            assert replies[0] == bytes((14, 0, 1, 2)), replies
        return replies[0]

    try:
        send_course(image, exchange)
    except ValueError as error:
        assert ("step 1" if extension else "cannot read this course format") in str(error), error
        print(error)
    else:
        raise AssertionError("The sender accepted the incompatible firmware.")
    assert requests == [bytes([CAPS]), bytes([14])], requests
    assert hashlib.sha256(flash.read_bytes()).digest() == before
    print("Earlier firmware received only CAPS and FORMATS. Zero flash operations.")
    print(f"Whole flash, including the format-{prior} course and USR3+4 kit, retained SHA-256 {before.hex()}.")

    if extension:
        # A sender that skipped negotiation still cannot erase the installed
        # course by submitting the new transfer header to a released FM-1.
        shot = run_shot(args.emulator, args.earlier_firmware, args.output / "direct-begin", flash=flash,
                        duration=2450, usb=[(2000, begin(image[:32])), (2200, guide(SLOTS))])
        require_rejection(shot, BEGIN, 2000, 2200)
        require_slots(shot, INSTALLED, 2200)
        assert shot.flash_operations == 0 and hashlib.sha256(flash.read_bytes()).digest() == before
        print("Older firmware rejected a direct BEGIN with the new header. Existing course and progress preserved.")

    if args.current_firmware:
        verify_transfer(args, image, header, payload)


def verify_transfer(args, image, header, payload):
    firmware = args.current_firmware
    dest = args.output / "current"
    flash = prepare_neighbor_kit(args.emulator, firmware, dest / "kit")
    run_install(args.emulator, firmware, dest / "install-prior", flash,
                header, payload, BEFORE, True)
    neighbors = {k: sample_bytes(flash, k) for k in (0, 2, 3)}
    # Read the discovery replies from firmware. Replay the resulting sender
    # requests and verify every real ACK in the final emulator run.
    queries = [(2000, CAPS), (2100, 14), (2200, SLOTS)]
    probe = run_shot(args.emulator, firmware, dest / "probe", duration=2450,
                     usb=[(time, guide(op)) for time, op in queries], flash=flash)
    observed = {bytes([op]): probe.replies(COURSE, time, time + 100)[0] for time, op in queries}
    assert observed[bytes([CAPS])] == IDENTITY
    formats = observed[bytes([14])]
    assert formats[:2] == bytes([14, 0]) and {payload[3]-48, image[35]-48} <= set(formats[2:])
    require_slots(probe, INSTALLED, 2200)
    requests = []

    def exchange(body):
        requests.append(bytes(body))
        return observed.get(bytes(body), bytes([body[0], 0]))

    assert send_course(image, exchange) == 1
    assert [r[0] for r in requests] == [CAPS, 14, SLOTS, 3] + [4] * ((len(image) - 32 + 255) // 256) + [5]
    replay(args.emulator, firmware, dest / "replace", flash, requests, observed)
    boot = run_shot(args.emulator, firmware, dest / "reboot", duration=2400,
                    usb=[(2100, guide(SLOTS))], flash=flash)
    require_slots(boot, INSTALLED, 2100)
    installed = sample_bytes(flash, 1)
    assert installed[:32] == image[:32] and installed[512:512 + len(image) - 32] == image[32:]
    assert neighbors == {k: sample_bytes(flash, k) for k in neighbors}
    print("New firmware advertised both formats. The sender replaced USR2, preserved the other three slots,"
          " and rebooted with the exact new course.")


if __name__ == "__main__":
    main()

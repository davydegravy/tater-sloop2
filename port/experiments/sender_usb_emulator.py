#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run wire requests produced by the course sender on fm1-live 0.4.0."""

import argparse
from pathlib import Path
import shutil
import struct
import sys
import zlib

from course_usb_emulator import CAPS, COURSE, COURSE_SLOT, IDENTITY, OCCUPIED, PAGE, PAYLOAD_OFFSET
from course_usb_emulator import PLAIN_SLOT, SLOTS, check_unaffected_slots, guide, read_pack, require_slots
from stock_usb_emulator import expect_sample_writes, prepare_neighbor_kit, sample_bytes, sample_requests, sample_slot
from usb_emulator import run_shot, sysex

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "port"), str(ROOT / "tools")]
from send_course import send_course


def fill_slot(emulator, fitted, output, flash, slot):
    header, data = sample_slot(40 + slot, 0x68 + slot)
    usb = sample_requests(slot, 2000, header, data)
    shot = run_shot(emulator, fitted, output, duration=2500, usb=usb, flash=flash)
    expect_sample_writes(shot, slot, 2000)


def observed_inventory(emulator, fitted, output, flash):
    usb = [(2000, guide(CAPS)), (2100, guide(SLOTS))]
    shot = run_shot(emulator, fitted, output, duration=2350, usb=usb, flash=flash)
    return {bytes([CAPS]): shot.replies(COURSE, 2000, 2100)[0],
            bytes([SLOTS]): shot.replies(COURSE, 2100)[0]}


def plan_send(image, observed, occupied=False):
    """Feed real discovery replies to the sender, recording its exact request bytes.

    The shot runner needs a complete schedule before boot. Record the sender's
    writes with expected ACKs, then check every ACK in the real replay.
    """
    requests = []

    def exchange(body):
        requests.append(body)
        if body in observed:
            return observed[body]
        if occupied:
            raise AssertionError(f"Sender tried command {body[0]} when all slots were occupied")
        return bytes((body[0], 0))

    if occupied:
        try:
            send_course(image, exchange)
        except ValueError as exc:
            assert str(exc).startswith("All slots are occupied"), exc
        else:
            raise AssertionError("Sender must stop when all slots are occupied")
        assert requests == [bytes([CAPS]), bytes([SLOTS])], requests
    else:
        assert send_course(image, exchange) == 0, "Sender should choose empty USR1"
    return requests


def replay(emulator, fitted, output, flash, requests, observed):
    spacing = 100
    usb = [(2000 + spacing * index, sysex(COURSE, request)) for index, request in enumerate(requests)]
    shot = run_shot(emulator, fitted, output, duration=usb[-1][0] + 400, usb=usb, flash=flash)
    for (time, _), request in zip(usb, requests):
        expected = observed.get(request, bytes((request[0], 0)))
        shot.expect_reply(COURSE, expected, time, time + spacing)
    return shot


def check_preflight(image):
    wrong_fit = bytearray(image)
    wrong_fit[5] ^= 1
    bad_layout = bytearray(image)
    # A valid CRC alone cannot make a bad directory safe to install.
    struct.pack_into("<H", bad_layout, 32 + 8, 0)
    struct.pack_into("<I", bad_layout, 20, zlib.crc32(bad_layout[32:]))

    def unexpected_request(request):
        raise AssertionError(f"Sender began USB exchange for an invalid course: {request.hex(' ')}")

    for malformed in (wrong_fit, bad_layout):
        try:
            send_course(malformed, unexpected_request)
        except ValueError:
            continue
        raise AssertionError("Sender accepted an invalid course")
    print("Wrong fit and invalid course layout were rejected before any USB request.", flush=True)


def check_sender(emulator, fitted, pack, output):
    image = pack.read_bytes()
    header, data = read_pack(pack)
    check_preflight(image)
    original = prepare_neighbor_kit(emulator, fitted, output / "neighbor")
    flash = output / "alternate-flash.bin"
    shutil.copyfile(original, flash)
    fill_slot(emulator, fitted, output / "fill-usr2", flash, 1)
    baseline = output / "usr2-occupied-flash.bin"
    shutil.copyfile(flash, baseline)
    alternate_slots = (PLAIN_SLOT, OCCUPIED, OCCUPIED, OCCUPIED)
    observed = observed_inventory(emulator, fitted, output / "alternate-probe", flash)
    assert observed[bytes([CAPS])] == IDENTITY
    assert observed[bytes([SLOTS])] == bytes((SLOTS, 0, *alternate_slots))
    requests = plan_send(image, observed)
    assert [body[0] for body in requests] == [CAPS, SLOTS, 3] + [4] * ((len(data) + PAGE - 1) // PAGE) + [5]
    assert all(body[1] == 0 for body in requests[2:])
    replay(emulator, fitted, output / "alternate-transfer", flash, requests, observed)
    boot = run_shot(emulator, fitted, output / "alternate-reboot", duration=2350,
                    usb=[(2000, guide(SLOTS))], flash=flash)
    require_slots(boot, (COURSE_SLOT, OCCUPIED, OCCUPIED, OCCUPIED), 2000)
    saved = sample_bytes(flash, 0)
    assert saved[:len(header)] == header and saved[PAYLOAD_OFFSET:PAYLOAD_OFFSET + len(data)] == data
    check_unaffected_slots(baseline, flash, (1, 2, 3))
    print("Sender chose USR1 because USR2 was occupied. Every wire request succeeded and occupied slots stayed intact.",
          flush=True)

    all_full = output / "all-full-flash.bin"
    shutil.copyfile(baseline, all_full)
    fill_slot(emulator, fitted, output / "fill-usr1", all_full, 0)
    full_before = [sample_bytes(all_full, slot) for slot in range(4)]
    observed = observed_inventory(emulator, fitted, output / "full-probe", all_full)
    assert observed[bytes([CAPS])] == IDENTITY
    assert observed[bytes([SLOTS])] == bytes((SLOTS, 0, OCCUPIED, OCCUPIED, OCCUPIED, OCCUPIED))
    requests = plan_send(image, observed, occupied=True)
    shot = replay(emulator, fitted, output / "full-refusal", all_full, requests, observed)
    assert shot.flash_operations == 0
    assert full_before == [sample_bytes(all_full, slot) for slot in range(4)]
    print("With four occupied slots, the sender stopped after CAPS and SLOTS. No BEGIN or flash operation occurred.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "fitted", "pack", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    check_sender(args.emulator, args.fitted, args.pack, args.output)


if __name__ == "__main__":
    main()

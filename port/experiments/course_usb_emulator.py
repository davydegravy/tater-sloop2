#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check the fitted SLOOP 2 course transfer and flash using fm1-live 0.4.0."""

import argparse
from pathlib import Path
import shutil
import struct
import zlib

from stock_usb_emulator import SAMPLE_BASES, SAMPLE_BYTES, prepare_neighbor_kit, sample_bytes
from usb_emulator import pack7, run_shot, sysex, u21


COURSE = 78
CAPS, STATE, SLOTS, BEGIN, WRITE, COMMIT = range(6)
PLAIN_SLOT, COURSE_SLOT, INTERRUPTED, OCCUPIED = range(4)
DESTINATION = 1  # USR2
HEADER_BYTES = 32
PAYLOAD_OFFSET = 512
PAGE = 256
FIT = b"sloop-2.8.5"
IDENTITY = b"\x00\x00\x01" + FIT + b"\x00"
BEFORE = (PLAIN_SLOT, PLAIN_SLOT, OCCUPIED, OCCUPIED)
IN_PROGRESS = (PLAIN_SLOT, INTERRUPTED, OCCUPIED, OCCUPIED)
INSTALLED = (PLAIN_SLOT, COURSE_SLOT, OCCUPIED, OCCUPIED)


def guide(op, args=()):
    return sysex(COURSE, (op, *args))


def begin(header, slot=DESTINATION):
    return guide(BEGIN, (slot, *pack7(header)))


def write_page(offset, data):
    return guide(WRITE, (DESTINATION, *u21(offset), *pack7(data)))


def read_pack(path):
    data = path.read_bytes()
    header, payload = data[:HEADER_BYTES], data[HEADER_BYTES:]
    assert header[:4] == b"T2PK" and header[5:16] == FIT
    assert header[4] == 1 or (header[4] in (2, 3) and payload[:4] == b"T2C4")
    length, crc, progress_offset, progress_size = struct.unpack_from("<4I", header, 16)
    assert length == len(payload) <= SAMPLE_BYTES - PAYLOAD_OFFSET
    assert zlib.crc32(payload) == crc
    assert progress_size == 1024 and progress_offset + progress_size == length
    assert payload[progress_offset:] == b"\xff" * progress_size
    return header, payload


def require_rejection(shot, operation, start, end):
    replies = shot.replies(COURSE, start, end)
    assert len(replies) == 1 and len(replies[0]) >= 2 and replies[0][0] == operation and replies[0][1], (
        shot.log, replies)


def require_slots(shot, statuses, start, end=None):
    shot.expect_reply(COURSE, (SLOTS, 0, *statuses), start, end)


def check_unaffected_slots(original, current, slots):
    for slot in slots:
        assert sample_bytes(original, slot) == sample_bytes(current, slot), f"USR{slot + 1} changed"


def run_install(emulator, fitted, output, flash, header, payload, before, expect_success, flash_cut=None):
    start = 2200
    writes_start, spacing = start + 100, 50
    usb = [(2000, guide(CAPS)), (2100, guide(SLOTS)), (start, begin(header))]
    position = writes_start
    for offset in range(0, len(payload), PAGE):
        usb.append((position, write_page(offset, payload[offset:offset + PAGE])))
        position += spacing
    usb.extend(((position, guide(COMMIT, (DESTINATION,))), (position + 200, guide(SLOTS))))
    shot = run_shot(emulator, fitted, output, duration=position + 450, usb=usb, flash=flash, flash_cut=flash_cut)
    shot.expect_reply(COURSE, IDENTITY, 2000, 2100)
    require_slots(shot, before, 2100, start)
    shot.expect_reply(COURSE, (BEGIN, 0), start, writes_start)
    for time in range(writes_start, position, spacing):
        shot.expect_reply(COURSE, (WRITE, 0), time, time + spacing)
    if flash_cut is not None:
        assert shot.power_cut_at == flash_cut, shot.log
        require_rejection(shot, COMMIT, position, position + 200)
    elif expect_success:
        shot.expect_reply(COURSE, (COMMIT, 0), position, position + 200)
        require_slots(shot, INSTALLED, position + 200)
        saved = sample_bytes(flash, DESTINATION)
        assert saved[:HEADER_BYTES] == header and saved[PAYLOAD_OFFSET:PAYLOAD_OFFSET + len(payload)] == payload
    else:
        require_rejection(shot, COMMIT, position, position + 200)
        require_slots(shot, IN_PROGRESS, position + 200)
        assert sample_bytes(flash, DESTINATION)[:HEADER_BYTES] == b"\xff" * HEADER_BYTES
    return shot


def run_rejections(emulator, fitted, output, flash, header, payload):
    wrong_fit = bytearray(header)
    wrong_fit[5] = ord("x")
    usb = [(2000, guide(CAPS)), (2100, guide(SLOTS)), (2200, guide(STATE)),
           (2300, begin(wrong_fit)), (2400, begin(header, slot=2)), (2500, begin(header, slot=3)),
           (2600, write_page(0, payload[:PAGE])), (2700, guide(COMMIT, (DESTINATION,))),
           (2800, guide(SLOTS)), (2900, guide(STATE))]
    shot = run_shot(emulator, fitted, output, duration=3100, usb=usb, flash=flash)
    shot.expect_reply(COURSE, IDENTITY, 2000, 2100)
    require_slots(shot, BEFORE, 2100, 2200)
    for time, operation in [(2300, BEGIN), (2400, BEGIN), (2500, BEGIN), (2600, WRITE), (2700, COMMIT)]:
        require_rejection(shot, operation, time, time + 100)
    require_slots(shot, BEFORE, 2800, 2900)
    first_state = shot.replies(COURSE, 2200, 2300)
    assert len(first_state) == 1 and len(first_state[0]) >= 9 and first_state[0][:2] == bytes((STATE, 0)), shot.log
    shot.expect_reply(COURSE, first_state[0], 2900)
    assert shot.flash_operations == 0, shot.log


def run_interrupted(emulator, fitted, output, original, flash, header, payload):
    marker_flash = output / "marker-flash.bin"
    shutil.copyfile(original, marker_flash)
    marker = run_shot(emulator, fitted, output / "mark", duration=2300,
                      usb=[(2000, begin(header))], flash=marker_flash)
    marker.expect_reply(COURSE, (BEGIN, 0), 2000)
    assert marker.flash_operations > 0, marker.log
    cut_at = marker.flash_operations + 1
    usb = [(2000, begin(header)), (2070, write_page(1, payload[:PAGE])),
           (2120, write_page(PAGE, payload[PAGE:2 * PAGE])), (2180, guide(COMMIT, (DESTINATION,))),
           (2250, write_page(0, payload[:PAGE]))]
    cut = run_shot(emulator, fitted, output / "interrupt", duration=2500,
                   usb=usb, flash=flash, flash_cut=cut_at)
    cut.expect_reply(COURSE, (BEGIN, 0), 2000, 2070)
    require_rejection(cut, WRITE, 2070, 2120)
    require_rejection(cut, WRITE, 2120, 2180)
    require_rejection(cut, COMMIT, 2180, 2250)
    assert cut.power_cut_at == cut_at, cut.log
    saved = sample_bytes(flash, DESTINATION)
    assert saved[:HEADER_BYTES] == b"\xff" * HEADER_BYTES
    assert saved[PAYLOAD_OFFSET:PAYLOAD_OFFSET + PAGE] == payload[:PAGE // 2] + b"\xff" * (PAGE // 2)
    boot = run_shot(emulator, fitted, output / "interrupted-reboot", duration=2300,
                    usb=[(2000, guide(SLOTS))], flash=flash)
    require_slots(boot, IN_PROGRESS, 2000)
    check_unaffected_slots(original, flash, (0, 2, 3))


def check_torn_commit(emulator, fitted, output, original, flash, header, payload, cut_at):
    run_install(emulator, fitted, output / "torn-commit", flash, header, payload, IN_PROGRESS, False, cut_at)
    saved = sample_bytes(flash, DESTINATION)
    half = HEADER_BYTES // 2
    assert saved[:HEADER_BYTES] == header[:half] + b"\xff" * half
    assert saved[PAYLOAD_OFFSET:PAYLOAD_OFFSET + len(payload)] == payload
    boot = run_shot(emulator, fitted, output / "torn-commit-reboot", duration=2300,
                    usb=[(2000, guide(SLOTS))], flash=flash)
    require_slots(boot, IN_PROGRESS, 2000)
    run_install(emulator, fitted, output / "retry-torn-commit", flash, header, payload, IN_PROGRESS, True)
    check_unaffected_slots(original, flash, (0, 2, 3))
    print("A cut during header publication remained interrupted after reboot and accepted a retry.", flush=True)


def require_state(shot, mode, lesson, step, view, start):
    replies = shot.replies(COURSE, start, start + 100)
    expected = bytes((STATE, 0, mode, lesson, step, view))
    assert len(replies) == 1 and len(replies[0]) == 12 and replies[0].startswith(expected), (shot.log, replies)
    return replies[0]


def check_progress(emulator, fitted, output, flash, header, lesson_count):
    previous = sample_bytes(flash, DESTINATION)
    progress_at = PAYLOAD_OFFSET + struct.unpack_from("<I", header, 24)[0]
    start_keys = "2200:OCTUP,2280:OCTUP^"
    usb = [(2000, guide(SLOTS)), (2450, guide(STATE)), (2550, guide(STATE))]
    if lesson_count == 1:
        first = run_shot(emulator, fitted, output / "first-start", duration=2800,
                         usb=usb, flash=flash, keys=start_keys)
        resume_lesson, records = 1, b"\x0f"
    else:
        keys = (start_keys + ",2600:OCTUP,2680:OCTUP^,3000:PLAY,3080:PLAY^,3400:FX,3550:e2:+1,3670:FX^,"
                "4000:e3:-1,4200:e3:-1,4600:F3,4680:F3^,5300:OCTUP,5380:OCTUP^")
        first = run_shot(emulator, fitted, output / "first-start", duration=5900, flash=flash, keys=keys,
                         usb=usb + [(5050, guide(STATE)), (5600, guide(STATE))])
        require_state(first, 1, 1, 0, 4, 5050)
        require_state(first, 1, 2, 1, 3, 5600)
        resume_lesson, records = 2, b"\x0f\x17"
    require_slots(first, INSTALLED, 2000, 2450)
    state = require_state(first, 1, 1, 1, 3, 2450)
    first.expect_reply(COURSE, state, 2550, 2650)
    expected = previous[:progress_at] + records + previous[progress_at + len(records):]
    assert sample_bytes(flash, DESTINATION) == expected, "Each lesson start must write exactly one progress byte"
    reboot = run_shot(emulator, fitted, output / "progress-reboot", duration=2800,
                      usb=usb, flash=flash, keys=start_keys)
    require_slots(reboot, INSTALLED, 2000, 2450)
    state = require_state(reboot, 1, resume_lesson, 1, 3, 2450)
    reboot.expect_reply(COURSE, state, 2550)
    assert sample_bytes(flash, DESTINATION) == expected, "Resuming must keep the original progress bytes"
    print(f"Lesson starts wrote {records.hex(' ')}. Reboot resumed lesson {resume_lesson}.", flush=True)

    # On a separate copy, model an interrupted byte program with five bits left
    # set. Its invalid record must not hide the last valid one or unmount the pack.
    partial_flash = output / "partial-progress-flash.bin"
    shutil.copyfile(flash, partial_flash)
    torn_record = progress_at + len(records)
    with partial_flash.open("r+b") as image:
        image.seek(SAMPLE_BASES[DESTINATION] + torn_record)
        image.write(b"\x1f")
    reboot = run_shot(emulator, fitted, output / "partial-progress-reboot", duration=2800,
                      usb=usb, flash=partial_flash, keys=start_keys)
    require_slots(reboot, INSTALLED, 2000, 2450)
    state = require_state(reboot, 1, resume_lesson, 1, 3, 2450)
    reboot.expect_reply(COURSE, state, 2550)
    damaged = expected[:torn_record] + b"\x1f" + expected[torn_record + 1:]
    assert sample_bytes(partial_flash, DESTINATION) == damaged
    print("A seeded partial progress byte was ignored, and the last saved lesson still resumed.", flush=True)


def check_restored_empty(emulator, fitted, output, original, installed):
    flash = output / "restored-empty-flash.bin"
    shutil.copyfile(installed, flash)
    erase = run_shot(emulator, fitted, output / "restore-empty", duration=3600,
                     usb=[(2000, sysex(14, (DESTINATION,)))], flash=flash)
    erase.expect_reply(14, (DESTINATION, 0), 2000)
    assert sample_bytes(flash, DESTINATION) == b"\xff" * SAMPLE_BYTES
    check_unaffected_slots(original, flash, (0, 2, 3))
    boot = run_shot(emulator, fitted, output / "without-course", duration=2800, flash=flash,
                    keys="2300:OCTUP", usb=[(2000, guide(SLOTS)), (2550, guide(STATE))])
    require_slots(boot, BEFORE, 2000, 2550)
    replies = boot.replies(COURSE, 2550)
    assert len(replies) == 1 and replies[0][:2] == bytes((STATE, 0)) and replies[0][3:6] == b"\x00\x00\x02", boot.log
    print("A restored empty USR2 returned to the no-course card and preserved both kit halves.", flush=True)


def verify_transfer(emulator, stock, fitted, pack, output, replacement=None, progress=False):
    header, payload = read_pack(pack)
    stock_kit = prepare_neighbor_kit(emulator, stock, output / "stock-neighbor")
    # A saved emulator flash contains the running firmware as well as user slots.
    # Build the same kit with stock editor messages on a fresh fitted chip.
    original = prepare_neighbor_kit(emulator, fitted, output / "fitted-neighbor")
    check_unaffected_slots(stock_kit, original, range(4))
    flash = output / "flash.bin"
    shutil.copyfile(original, flash)
    run_rejections(emulator, fitted, output / "reject", flash, header, payload)
    check_unaffected_slots(original, flash, range(4))
    print("Wrong fit, occupied slots and writes without BEGIN left all four sample slots intact.", flush=True)

    run_interrupted(emulator, fitted, output, original, flash, header, payload)
    print("A torn first page left an interrupted install after reboot. Both kit halves survived.", flush=True)
    wrong_crc = bytearray(header)
    wrong_crc[20] ^= 1
    run_install(emulator, fitted, output / "bad-crc", flash, wrong_crc, payload, IN_PROGRESS, False)
    interrupted_flash = output / "interrupted-commit-flash.bin"
    shutil.copyfile(flash, interrupted_flash)
    install = run_install(emulator, fitted, output / "install", flash, header, payload, IN_PROGRESS, True)
    check_unaffected_slots(original, flash, (0, 2, 3))
    reboot = run_shot(emulator, fitted, output / "installed-reboot", duration=2350,
                      usb=[(2000, guide(CAPS)), (2100, guide(SLOTS)), (2200, guide(STATE))], flash=flash)
    reboot.expect_reply(COURSE, IDENTITY, 2000, 2100)
    require_slots(reboot, INSTALLED, 2100, 2200)
    print("A bad CRC failed commit. The verified retry mounted after reboot and preserved the kit.", flush=True)

    check_torn_commit(emulator, fitted, output, original, interrupted_flash, header, payload, install.flash_operations)

    if progress:
        check_progress(emulator, fitted, output, flash, header, payload[6])
        check_unaffected_slots(original, flash, (0, 2, 3))
    if replacement is not None:
        new_header, new_payload = read_pack(replacement)
        assert len(new_payload) < len(payload), "replacement fixture must be shorter"
        run_install(emulator, fitted, output / "replace", flash, new_header, new_payload, INSTALLED, True)
        boot = run_shot(emulator, fitted, output / "replacement-reboot", duration=2300,
                        usb=[(2000, guide(SLOTS))], flash=flash)
        require_slots(boot, INSTALLED, 2000)
        check_unaffected_slots(original, flash, (0, 2, 3))
        print("A smaller course replaced the installed course, survived reboot and preserved the kit.", flush=True)
    if progress:
        check_restored_empty(emulator, fitted, output, original, flash)
    return flash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "stock", "fitted", "pack", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--replacement", type=Path, help="Optional smaller course for the replacement test")
    parser.add_argument("--check-progress", action="store_true", help="Check local START, resume and course removal")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    verify_transfer(args.emulator, args.stock, args.fitted, args.pack, args.output, args.replacement, args.check_progress)


if __name__ == "__main__":
    main()

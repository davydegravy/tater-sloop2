#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Schedule USB MIDI requests and capture real replies with fm1-live 0.4.0."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess


FL_HEADER = b"\xf0\x7dFL"
USB_MIDI_MESSAGE = re.compile(r"^\[\s*(\d+) ms\] usb in:\s+([0-9a-f ]+)$", re.MULTILINE)
LED_DUTY = re.compile(r"^LED on-fractions: *(.*)$", re.MULTILINE)
FLASH_OPERATIONS = re.compile(r"^flash: (\d+) erases / programs(?:, power cut at op (\d+))?", re.MULTILINE)


def sysex(command, args=()):
    data = bytes((command, *args))
    if any(byte >= 128 for byte in data):
        raise ValueError("SLOOP SysEx data bytes must be 7-bit")
    return FL_HEADER + data + b"\xf7"


def pack7(data):
    out = bytearray()
    for start in range(0, len(data), 7):
        group = data[start:start + 7]
        out.append(sum((byte >> 7) << bit for bit, byte in enumerate(group)))
        out.extend(byte & 127 for byte in group)
    return out


def u21(value):
    if not 0 <= value < (1 << 21):
        raise ValueError("expected an unsigned 21-bit value")
    return tuple((value >> shift) & 127 for shift in (0, 7, 14))


@dataclass(frozen=True)
class Shot:
    log: Path
    panel: Path
    messages: tuple
    leds: dict
    flash_operations: int
    power_cut_at: int | None

    def replies(self, command, start=0, end=None):
        """Return decoded reply data within [start, end) in emulated milliseconds."""
        prefix = FL_HEADER + bytes([command])
        return [msg[len(prefix):-1] for time, msg in self.messages
                if time >= start and (end is None or time < end)
                and msg.startswith(prefix) and msg.endswith(b"\xf7")]

    def expect_reply(self, command, expected, start=0, end=None):
        replies = self.replies(command, start, end)
        if replies != [bytes(expected)]:
            raise AssertionError(f"Command {command} at {start}–{end} ms: expected {bytes(expected).hex(' ')}, "
                                 f"got {[reply.hex(' ') for reply in replies]}. See {self.log}")


def run_shot(emulator, firmware, output, *, duration, usb=(), flash=None, keys=None,
             cable=True, flash_cut=None, timed_lcd=False, record_usb_audio=False, trace_lcd=False):
    """Start a new virtual FM-1. `usb` contains (emulated ms, whole MIDI message) pairs.

    Use the same scratch `flash` path across shots to reboot and keep flash. Leave it
    unset for a cold boot with disposable flash. `keys` uses fm1-live's panel syntax.
    """
    emulator, firmware, output = map(lambda path: Path(path).resolve(), (emulator, firmware, output))
    usb = list(usb)
    if usb and not cable:
        raise ValueError("a USB send schedule requires the virtual USB cable")
    if any(not (0 <= time < duration) or not msg for time, msg in usb):
        raise ValueError("USB messages must fall within the run")
    (output / "work").mkdir(parents=True)
    log = output / "emulator.log"
    schedule = output / "usb-send.txt"
    # An explicit empty panel schedule suppresses the 0.4.0 shot's default chord.
    env = {name: value for name, value in os.environ.items() if not name.startswith("FM1_")}
    env.update(FM1_NO_PLAY="1", FM1_BENCH_KEYS=keys if keys is not None else "")
    args = [str(emulator), "--fwsc", str(firmware), "--midi", "none", "--shot", str(duration)]
    if cable:
        args.append("--usb")
        env["FM1_USB_TRACE"] = "1"
    if usb:
        schedule.write_text(";".join(f"{time}:{msg.hex()}" for time, msg in sorted(usb, key=lambda entry: entry[0])))
        env["FM1_USB_SEND"] = f"@{schedule}"
    if flash is not None:
        args.extend(("--flash", str(Path(flash).resolve())))
    if flash_cut is not None:
        env["FM1_FLASH_CUT"] = str(flash_cut)
    if record_usb_audio:
        if not cable:
            raise ValueError("recording USB audio requires a virtual USB cable")
        env["FM1_USB_WAV"] = str(output / "usb-audio.s16le")
    if trace_lcd:
        env["FM1_LCD_TRACE"] = "1"
    if timed_lcd:
        env["FM1_LCD_TIMED"] = "1"

    with log.open("w") as capture:
        result = subprocess.run(args, cwd=output, env=env, stdout=capture, stderr=subprocess.STDOUT,
                                timeout=600, check=False)
    if result.returncode:
        raise RuntimeError(f"Emulator exited with status {result.returncode}. See {log}")
    trace = log.read_text()
    messages = tuple((int(time), bytes.fromhex(data)) for time, data in USB_MIDI_MESSAGE.findall(trace))
    led_match = LED_DUTY.search(trace)
    leds = dict((int(index), float(fraction)) for index, fraction in
                (value.split(":") for value in led_match.group(1).split())) if led_match else {}
    flash_match = FLASH_OPERATIONS.search(trace)
    operations, cut = (flash_match.groups() if flash_match else ("0", None))
    panel = output / "work/panel.ppm"
    if not panel.is_file():
        raise RuntimeError(f"Emulator did not record a panel. See {log}")
    return Shot(log, panel, messages, leds, int(operations), int(cut) if cut is not None else None)

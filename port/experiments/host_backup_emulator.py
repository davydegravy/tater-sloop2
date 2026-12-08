#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Round-trip the host's .sloopsong recovery file with real stock-editor USB requests."""
import argparse
import base64
import copy
import json
from pathlib import Path
import shutil
import sys

from hello_song_emulator import make_fixture
from usb_emulator import run_shot, sysex

FIT_ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(FIT_ROOT / "tools"), str(FIT_ROOT / "port")]
from tater_song import BK_GET, BK_LIST, BK_PUT, SECTIONS, capture_song, list_objects
from tater_song import restore_song, save_before_lesson, u35


def requests_for_reads(obj, length):
    for off in range(0, length, 256):
        n = min(length - off, 256)
        yield BK_GET, bytes([obj]) + u35(off) + bytes([n & 127, n >> 7])


class Session:
    """A headless shot accepts a timeline. Replay exact requests against their captured replies."""
    def __init__(self, emulator, firmware, flash, folder):
        self.emulator, self.firmware, self.flash, self.folder = emulator, firmware, flash, folder

    def send(self, label, requests, settle=250):
        now = 2100
        times = []
        for cmd, payload in requests:
            times.append(now)
            now += 200 if cmd == BK_PUT and payload[0] == 2 else 95
        shot = run_shot(self.emulator, self.firmware, self.folder / label, duration=now + settle,
                        usb=[(ms, sysex(cmd, data)) for ms, (cmd, data) in zip(times, requests)],
                        flash=self.flash)
        out = []
        for i, (cmd, _) in enumerate(requests):
            replies = shot.replies(cmd, times[i], times[i+1] if i+1 < len(times) else now+settle)
            assert len(replies) == 1, (label, i, cmd, len(replies), shot.log)
            out.append(replies[0])
        return out

    def capture(self, label, save_to=None):
        discovery = self.send(f"{label}-list", [(BK_LIST, b"")])[0]
        items = list_objects(lambda cmd, args: discovery)
        requests = [(1, b""), (BK_LIST, b"")]
        for obj in (1, 0, *SECTIONS):
            requests.extend(requests_for_reads(obj, items[obj][0]))
        responses = self.send(f"{label}-read", requests)
        exp = iter(zip(requests, responses))

        def replay(cmd, args):
            request, response = next(exp)
            assert (cmd, args) == request
            return response

        if save_to:
            path = save_before_lesson(replay, save_to)
            song = json.loads(path.read_text(encoding="utf-8"))
        else:
            song = capture_song(replay)
        assert next(exp, None) is None
        return song, dict(zip(requests, responses))

    def restore(self, label, song, previous):
        requests = []

        def plan(cmd, args):
            requests.append((cmd, args))
            if cmd == BK_PUT:
                return args[:2] + b"\0"
            return previous[(cmd, args)]

        restore_song(plan, song)
        responses = self.send(f"{label}-write", requests, settle=17500)
        exp = iter(zip(requests, responses))

        def replay(cmd, args):
            wanted, actual = next(exp)
            assert wanted == (cmd, args), (cmd, args, wanted)
            return actual

        restore_song(replay, song)
        assert next(exp, None) is None


def verify(emulator, firmware, output, seed):
    output.mkdir(parents=True)
    origin = seed or make_fixture(emulator, firmware, output / "markers")
    flash = output / "flash.bin"
    shutil.copyfile(origin, flash)
    session = Session(emulator, firmware, flash, output)
    original, read = session.capture("before", output / "backups")
    assert {o["id"] for o in original["objects"]} == {0, 2, 3, 4, 5}
    # The different song uses original section A as its loop, clears B and D, and changes the order.
    changed = copy.deepcopy(original)
    objects = {obj["id"]: obj for obj in changed["objects"]}
    changed["objects"] = [dict(objects[2], id=0), objects[2], objects[4]]
    order = bytearray(base64.b64decode(changed["order"]))
    order[:8] = bytes([2, 1, 0, 0, 2, 3, 0, 2])
    changed["order"] = base64.b64encode(order).decode("ascii")
    session.restore("other-song", changed, read)
    after, read = session.capture("other-song-reboot")
    assert after["objects"] == changed["objects"] and after["order"] == changed["order"]
    session.restore("restore-backup", original, read)
    restored, _ = session.capture("restored-reboot")
    assert restored["objects"] == original["objects"] and restored["order"] == original["order"]
    bad = copy.deepcopy(original)
    bad["objects"][-1]["crc"] ^= 1
    try:
        restore_song(lambda *args: (_ for _ in ()).throw(AssertionError("early write")), bad)
    except ValueError:
        pass
    else:
        raise AssertionError("accepted damaged final section")
    print("Working loop, sections A–D and SONG order matched the original .sloopsong after restoration and reboot.")
    print("The replacement had two empty sections. A damaged final section was rejected before any write.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "firmware", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=Path, help="existing distinct-marker flash from hello_song_emulator")
    args = parser.parse_args()
    verify(args.emulator, args.firmware, args.output, args.seed)

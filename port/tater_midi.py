#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Send a TATER course, lead a lesson, or restore a saved song on named SLOOP MIDI ports."""
import argparse
import json
from pathlib import Path
import sys
import time

FIT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIT_ROOT / "tools"))
from send_course import send_course
from tater_hello_host import begin_hello
from tater_host import ComputerLesson
from tater_pack import read_lesson
from tater_song import restore_song


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("send", "lead", "restore-song"))
    parser.add_argument("file", type=Path, help="course .tater, control lesson .md, or saved .sloopsong")
    parser.add_argument("--input", required=True, help="exact MIDI input port name")
    parser.add_argument("--output", required=True, help="exact MIDI output port name")
    parser.add_argument("--lesson", type=int, default=1, help="lesson in the mounted scene course")
    parser.add_argument("--backup-dir", type=Path, default=FIT_ROOT / "backups",
                        help="where to save the current song before a computer-led scene lesson")
    parser.add_argument("--experienced", action="store_true", help="skip beginner-only cards in full courses")
    args = parser.parse_args()
    import mido

    with mido.open_input(args.input) as incoming, mido.open_output(args.output) as outgoing:
        def editor(cmd, payload=b""):
            header = (0x7d, 0x46, 0x4c, cmd)
            outgoing.send(mido.Message("sysex", data=header + tuple(payload)))
            end = time.monotonic() + 5
            while time.monotonic() < end:
                for reply in incoming.iter_pending():
                    if reply.type != "sysex" or tuple(reply.data[:4]) != header:
                        continue
                    data = bytes(reply.data[4:])
                    if cmd != 78 or data[:1] == payload[:1]:
                        return data
                time.sleep(.003)
            raise TimeoutError(f"The instrument did not reply to SLOOP command {cmd}")

        def guide(payload):
            return editor(78, payload)

        if args.action == "send":
            slot = send_course(args.file.read_bytes(), guide)
            print(f"Course installed in USR{slot+1}")
        elif args.action == "restore-song":
            firmware = editor(1).partition(b"\0")[0]
            if firmware != b"FELUCCA SLOOP 2.8.5":
                raise ValueError("song recovery requires SLOOP 2.8.5")
            restore_song(editor, json.loads(args.file.read_text(encoding="utf-8")))
            print("Restored the saved song")
        else:
            if args.file.suffix.lower() == ".tater":
                lesson = begin_hello(guide, editor, args.file.read_bytes(), args.backup_dir, args.lesson,
                                     experienced=args.experienced,
                                     on_backup=lambda path: print(f"Previous song saved to {path}", flush=True))
                close = lesson.close
            else:
                number, title, steps = read_lesson(args.file)
                lesson = ComputerLesson(guide, "sloop-2.8.5", number, steps)
                print(title)
                close = lambda: guide(bytes([9]))
            try:
                while not lesson.poll():
                    time.sleep(.02)
                print("Lesson complete")
            except BaseException:
                close()
                raise
            # The final card stays up until the learner chooses an exit.


if __name__ == "__main__":
    main()

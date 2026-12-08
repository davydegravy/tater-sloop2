#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Send a TATER course or lead a lesson through an explicitly named SLOOP MIDI port."""
import argparse
from pathlib import Path
import sys
import time

FIT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FIT_ROOT / "tools"))
from send_course import send_course
from tater_host import ComputerLesson
from tater_pack import read_lesson


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("send","lead"))
    parser.add_argument("file",type=Path)
    parser.add_argument("--input",required=True,help="exact MIDI input port name")
    parser.add_argument("--output",required=True,help="exact MIDI output port name")
    args=parser.parse_args()
    import mido
    header=(0x7d,0x46,0x4c,78)
    with mido.open_input(args.input) as incoming, mido.open_output(args.output) as outgoing:
        def exchange(payload):
            outgoing.send(mido.Message("sysex",data=header+tuple(payload)))
            end=time.monotonic()+5
            while time.monotonic()<end:
                for reply in incoming.iter_pending():
                    if reply.type=="sysex" and tuple(reply.data[:5])==header+(payload[0],):
                        return bytes(reply.data[4:])
                time.sleep(.003)
            raise TimeoutError("The fitted instrument did not reply")
        if args.action=="send":
            slot=send_course(args.file.read_bytes(),exchange)
            print(f"Course installed in USR{slot+1}")
        else:
            number,title,steps=read_lesson(args.file)
            lesson=ComputerLesson(exchange,"sloop-2.8.5",number,steps)
            print(title)
            try:
                while not lesson.poll(): time.sleep(.02)
                print("Lesson complete")
            except (KeyboardInterrupt, Exception):
                exchange(bytes([9]))
                raise
            # The completion card stays on screen until the learner chooses an exit.


if __name__=="__main__":
    main()

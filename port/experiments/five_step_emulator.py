#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run the control-check lesson in the FM-1 emulator, with and without a computer."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import sys

from PIL import Image

from usb_emulator import run_shot, sysex, u21


FIT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FIT_ROOT / "tools"))
from tater_host import ComputerLesson, Matcher
from tater_host import claim as host_claim, events as decode_events, present as host_present, state as decode_state
from tater_pack import read_lesson


GUIDE = 78
CAPS, STATE, SLOTS, PRESENT, EVENTS, CLAIM, HOST_END = 0, 1, 2, 6, 7, 8, 9
PLAIN, LOCAL, HOST = 0, 1, 2
CLOSED, WELCOME, STEP, DONE = 0, 1, 3, 4
OCTUP, FX, PLAY, F3, G3, KNOB1, KNOB2 = 1, 2, 12, 14, 16, 43, 44
CLOCK_OUT = (2000, sysex(3, (1, 48, 1, 64)))
SCREEN = (370, 42, 850, 522)

# The 0.4.0 live runner uses explicit "^" release edges and "e" for encoders.
# In its FM-1 matrix, e2 and e3 are the printed KNOB1 and KNOB2.
LOCAL_KEYS = (
    "2300:OCTUP,2520:OCTUP^,2720:e3:+1,2900:OCTUP,3050:OCTUP^,"
    "3200:FX,3270:FX^,3450:PLAY,3600:PLAY^,"
    "3790:e2:+1,3970:FX,4110:FX^,4200:e2:+1,4400:FX,4470:e2:-1,4650:e2:+1,4810:FX^,"
    "5000:F3,5100:e3:-1,5300:e3:-1,5500:F3^,5720:G3,5800:G3^,6040:F3,6230:F3^"
)
LOCAL_STATES = (
    (2100, 0, WELCOME, "welcome"),
    (2460, 1, STEP, "START pressed"),
    (2500, 1, STEP, "START still held"),
    (2600, 1, STEP, "START release crossed the screen change"),
    (2800, 1, STEP, "unrelated detent"),
    (2960, 1, STEP, "answer OCT+ down"),
    (3000, 1, STEP, "OCT+ still held"),
    (3150, 2, STEP, "answer OCT+ up"),
    (3330, 2, STEP, "wrong button tap"),
    (3510, 2, STEP, "PLAY down reached stock transport"),
    (3550, 2, STEP, "PLAY still held"),
    (3680, 3, STEP, "PLAY up"),
    (3880, 3, STEP, "KNOB1 turned without FX"),
    (4050, 3, STEP, "FX held without turn"),
    (4300, 3, STEP, "KNOB1 turned after FX released"),
    (4550, 3, STEP, "FX held through wrong turn"),
    (4740, 4, STEP, "FX still held through right turn"),
    (4890, 4, STEP, "FX release crossed the screen change"),
    (5190, 4, STEP, "one KNOB2 detent"),
    (5390, 5, STEP, "second KNOB2 detent"),
    (5580, 5, STEP, "pre-existing F3 released"),
    (5890, 5, STEP, "wrong key tapped"),
    (6120, 5, STEP, "F3 pressed"),
    (6160, 5, STEP, "F3 still held"),
    (6320, 0, DONE, "F3 released"),
    (6400, 0, DONE, "completion remains visible"),
)
LOCAL_FRAMES = {
    "welcome": 2140,
    "step-1": 2640,
    "step-2": 3170,
    "step-3": 3720,
    "step-4": 4770,
    "step-5": 5940,
    "complete": 6500,
}


def guide(operation, args=()):
    return sysex(GUIDE, (operation, *args))


def response(shot, operation, time, timeout=30):
    replies = shot.replies(GUIDE, time, time + timeout)
    assert len(replies) == 1 and replies[0].startswith(bytes((operation, 0))), (shot.log, time, replies)
    return replies[0][2:]


@dataclass(frozen=True)
class State:
    mode: int
    lesson: int
    step: int
    view: int
    revision: int
    cursor: int


def state_at(shot, time, timeout=30):
    data = response(shot, STATE, time, timeout)
    return State(*decode_state(bytes((STATE, 0)) + data))


def note_messages(shot, start, end):
    return [msg for time, msg in shot.messages if start <= time < end and 0x80 <= msg[0] <= 0x9F]


def require_key_released(on, off, log):
    assert len(on) == len(off) == 1, (log, on, off)
    assert on[0][0] & 0xF0 == 0x90 and on[0][2] > 0, (log, on)
    assert off[0] == bytes((on[0][0] - 0x10, on[0][1], 0)), (log, on, off)


def audio_peak(shot):
    match = re.search(r"audio peak over the last 0\.5 s: (\d+)", shot.log.read_text())
    assert match, shot.log
    return int(match[1])


def verify_stock(emulator, package, output):
    keys = "2200:F3,2260:F3^,2400:PLAY,2460:PLAY^,2600:PLAY,2660:PLAY^,2970:e2:+1,3130:e3:-1,3290:e3:-1"
    shot = run_shot(emulator, package, output, duration=3540, keys=keys,
                    usb=[CLOCK_OUT, (2090, sysex(22, (3,)))])
    require_key_released(note_messages(shot, 2200, 2260), note_messages(shot, 2260, 2400), shot.log)
    assert [(msg, time // 100) for time, msg in shot.messages if msg in (b"\xfa", b"\xfc")] == [
        (b"\xfa", 24), (b"\xfc", 26)
    ], shot.log
    shot.expect_reply(23, (1, 1, 1, 64), 2970, 3130)  # Swing goes from 0 to 1.
    shot.expect_reply(23, (0, 0, 103, 64), 3130, 3290)  # Level goes down one per detent.
    shot.expect_reply(23, (0, 0, 102, 64), 3290)
    print("Stock input control passed: physical F3 down/up, PLAY start/stop, and signed KNOB1 and KNOB2 detents.",
          flush=True)


def save_screen(shot, path):
    with Image.open(shot.panel) as panel:
        # The front-panel capture renders each 240 × 240 LCD pixel twice on each axis.
        screen = panel.crop(SCREEN).resize((240, 240), Image.Resampling.NEAREST)
        screen.save(path)
        return screen.tobytes()


def require_complete_title(path):
    with Image.open(path) as screen:
        background = screen.getpixel((0, 0))
        heading = screen.crop((0, 40, 240, 175))
        assert len(set(heading.getdata())) > 1, path
        for outer_edge in (heading.crop((0, 0, 4, 135)), heading.crop((236, 0, 240, 135))):
            assert set(outer_edge.getdata()) == {background}, f"Completion heading reaches the LCD edge: {path}"


def save_steps_sheet(evidence):
    labels = ("step-1", "step-2", "step-3", "step-4", "step-5", "complete")
    sheet = Image.new("RGB", (736, 488), (255, 255, 255))
    for index, label in enumerate(labels):
        with Image.open(evidence / f"local-{label}.png") as screen:
            row, col = divmod(index, 3)
            sheet.paste(screen, (col * 248, row * 248))
    sheet.save(evidence / "steps.png")


def run_local(emulator, firmware, flash_source, output, evidence):
    def boot(name, duration, keys=LOCAL_KEYS, **kwargs):
        shot_dir = output / name
        shot_dir.mkdir(parents=True, exist_ok=True)
        flash = shot_dir / "flash.bin"
        shutil.copyfile(flash_source, flash)
        return run_shot(emulator, firmware, shot_dir, duration=duration, keys=keys, flash=flash, **kwargs)

    queries = [(time, guide(STATE)) for time, *_ in LOCAL_STATES]
    observed = boot("observed-local", LOCAL_FRAMES["complete"], usb=[CLOCK_OUT, *queries])
    last = None
    with (output / "local-states.tsv").open("w") as report:
        print("ms\tmode\tlesson\tstep\tview\trevision\tcursor\taction", file=report)
        for time, step, view, label in LOCAL_STATES:
            state = state_at(observed, time)
            mode, lesson = (PLAIN, 0) if view == WELCOME else (LOCAL, 1)
            assert (state.mode, state.lesson, state.step, state.view) == (mode, lesson, step, view), (
                observed.log, time, label, state)
            if last is not None:
                same_view = (state.view, state.step) == (last.view, last.step)
                assert (state.revision == last.revision) == same_view, (observed.log, label, last, state)
            print(time, state.mode, state.lesson, state.step, state.view, state.revision,
                  state.cursor, label, sep="\t", file=report)
            last = state
    for first, second in ((2460, 2500), (2960, 3000), (3510, 3550), (6120, 6160), (6320, 6400)):
        assert state_at(observed, first) == state_at(observed, second), (observed.log, first, second)
    assert [time for time, data in observed.messages if data == b"\xfa" and 3450 <= time < 3510], observed.log
    require_key_released(note_messages(observed, 5000, 5100), note_messages(observed, 5500, 5580), observed.log)
    assert note_messages(observed, 6040, 6320) == [], observed.log
    print("Observed local run passed: all five steps, early and wrong actions, stale releases, and real transport.",
          flush=True)

    # Boot from the same unchanged flash image every time, with the USB cable absent.
    # Snapshots are taken by separate truncated replays, as --shot has one capture per boot.
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {label: pool.submit(boot, "local-unplugged-" + label, time, cable=False)
                for label, time in LOCAL_FRAMES.items()}
        disconnected = {label: job.result() for label, job in jobs.items()}
    screens = {label: save_screen(shot, evidence / f"local-{label}.png")
               for label, shot in disconnected.items()}
    assert not any(shot.messages for shot in disconnected.values())
    assert len(set(screens.values())) == len(screens), output
    assert screens["complete"] == save_screen(observed, evidence / "local-observed-complete.png"), output
    timed = boot("local-unplugged-timed-lcd", LOCAL_FRAMES["complete"], cable=False, timed_lcd=True)
    assert screens["complete"] == save_screen(timed, output / "timed-complete.png"), timed.log
    print("Unplugged local run passed: startup, all five distinct cards, and identical completion LCD with timed transfers.",
          flush=True)

    # Isolate the last half-second from the deliberately sounded earlier note.
    # The live runner measures its own audio output even with USB disconnected.
    earlier_notes = ("5000:", "5500:", "5720:", "5800:")
    with_answer = ",".join(key for key in LOCAL_KEYS.split(",") if not key.startswith(earlier_notes))
    without_answer = with_answer.split(",6040:")[0]
    plain = "2300:OCTDN,2520:OCTDN^,6040:F3,6230:F3^"
    with ThreadPoolExecutor(max_workers=3) as pool:
        audio = {label: pool.submit(boot, "audio-" + label, 6500, keys=keys, cable=False)
                 for label, keys in (("captured", with_answer), ("no-key", without_answer), ("plain", plain))}
        captured, no_key, plain = (audio[label].result() for label in ("captured", "no-key", "plain"))
    assert save_screen(captured, output / "audio-captured.png") == screens["complete"], captured.log
    assert save_screen(no_key, output / "audio-no-key.png") == screens["step-5"], no_key.log
    peaks = tuple(audio_peak(shot) for shot in (captured, no_key, plain))
    assert peaks[0] == peaks[1] and peaks[2] > peaks[0] + 100, (output, peaks)
    print(f"F3 audio peaks (captured, no key, plain): {peaks}. The captured note completed the card silently.",
          flush=True)


HOST_KEYS = (
    "2320:OCTUP,2370:OCTUP^,2400:FX,2600:FX^,2700:FX,2780:FX^,2860:OCTUP,2960:OCTUP^,"
    "3240:PLAY,3370:PLAY^,"
    "3660:e2:+1,3800:FX,3940:FX^,4040:e2:+1,4160:FX,4250:e2:-1,4360:e2:+1,4630:FX^,"
    "4700:F3,4770:e3:-1,4920:e3:-1,"
    "5140:F3^,5230:G3,5290:G3^,5390:F3,5510:F3^"
)


@dataclass(frozen=True)
class Event:
    revision: int
    control: int
    delta: int


def events_at(shot, time):
    data = response(shot, EVENTS, time)
    cursor, events = decode_events(bytes((EVENTS, 0)) + data)
    return cursor, [Event(*event) for event in events]


def present(revision, lesson, step, record=b""):
    return sysex(GUIDE, host_present(revision, lesson, step, record))


def poll_events(cursor):
    return guide(EVENTS, u21(cursor))


# For each step: its PRESENT time, the prior revision's early-action probe or
# a progress probe, the completed answer's poll time, and the full relevant
# physical events in their original order.
HOST_STEPS = (
    (2450, 2820, 3040, ((FX, 1), (FX, -1), (OCTUP, 1), (OCTUP, -1))),
    (3140, 3310, 3430, ((PLAY, 1), (PLAY, -1))),
    (3530, 4300, 4440, ((KNOB1, 1), (FX, 1), (FX, -1), (KNOB1, 1), (FX, 1), (KNOB1, -1), (KNOB1, 1))),
    (4540, 4830, 4970, ((F3, 1), (KNOB2, -1), (KNOB2, -1))),
    (5070, 5450, 5570, ((G3, 1), (G3, -1), (F3, 1), (F3, -1))),
)


def check_computer_lesson(lesson, records, shot, usb):
    # Replay the actual wire transcript through the public synchronous entry
    # point and check that each request is exactly the one it sent to the emulator.
    times = [2050, 2200, 2410]
    for start, _, poll, _ in HOST_STEPS:
        times.extend((start, start + 45, poll, poll + 35))
    times.extend((5680, 5760))
    wire = dict(usb)
    positions = iter(times)

    def exchange(payload):
        time = next(positions)
        assert sysex(GUIDE, payload) == wire[time], (shot.log, time, payload)
        replies = shot.replies(GUIDE, time, time + 30)
        assert len(replies) == 1, (shot.log, time, replies)
        return replies[0]

    computer = ComputerLesson(exchange, "sloop-2.8.5", lesson, records)
    for step in range(1, len(records) + 1):
        assert computer.step == step, (shot.log, computer.step, step)
        assert computer.poll() == (step == len(records)), (shot.log, step)
    assert next(positions, None) is None, shot.log


def check_empty_host(emulator, firmware, lesson, record, output, evidence):
    usb = [(2050, guide(CAPS)), (2100, guide(STATE)), (2135, guide(SLOTS)),
           (2200, sysex(GUIDE, host_claim("sloop-2.8.5"))), (2290, guide(STATE))]
    handshake = run_shot(emulator, firmware, output / "empty-host-claim", duration=2400, usb=usb)
    handshake.expect_reply(GUIDE, b"\x00\x00\x01sloop-2.8.5\0", 2050, 2080)
    slots = response(handshake, SLOTS, 2135)
    assert len(slots) == 4 and 1 not in slots, (handshake.log, slots)
    claimed = state_at(handshake, 2290)
    assert (claimed.mode, claimed.view) == (HOST, WELCOME), (handshake.log, claimed)
    usb.extend(((2450, present(claimed.revision, lesson, 1, record)), (2550, guide(STATE))))
    empty = run_shot(emulator, firmware, output / "empty-host-step-1", duration=2650, usb=usb)
    response(empty, PRESENT, 2450)
    step = state_at(empty, 2550)
    assert (step.mode, step.lesson, step.step, step.view) == (HOST, lesson, 1, STEP), (empty.log, step)
    fallback = save_screen(empty, evidence / "host-empty-step-1.png")
    with Image.open(evidence / "host-step-1.png") as mounted:
        assert mounted.tobytes() != fallback, empty.log
    print("An empty virtual FM-1 accepted the computer's first step and rendered the fallback font.", flush=True)

    cancel_usb = [(2200, sysex(GUIDE, host_claim("sloop-2.8.5"))),
                  (2290, guide(STATE)), (2390, guide(STATE)), (2500, guide(STATE))]
    cancel = run_shot(emulator, firmware, output / "host-welcome-cancel", duration=2620, usb=cancel_usb,
                      keys="2320:OCTUP,2370:OCTUP^,2430:OCTDN,2480:OCTDN^")
    assert state_at(cancel, 2290) == claimed, cancel.log
    assert state_at(cancel, 2390) == claimed, cancel.log
    plain = state_at(cancel, 2500)
    assert (plain.mode, plain.lesson, plain.step, plain.view) == (PLAIN, 0, 0, CLOSED), (cancel.log, plain)
    print("The learner could choose Just play with [OCT-] before the computer's first card.", flush=True)


def run_host(emulator, firmware, flash_source, lesson_path, output, evidence, compare_local=False):
    lesson, _, records = read_lesson(lesson_path)
    assert len(records) == len(HOST_STEPS), lesson_path
    usb = [CLOCK_OUT, (2050, guide(CAPS)), (2100, guide(STATE)),
           (2200, sysex(GUIDE, host_claim("sloop-2.8.5"))), (2290, guide(STATE)), (2410, guide(STATE))]

    def replay(label, duration, before=None):
        # A fresh copy keeps the packed font and identical startup state in every replay.
        shot_dir = output / label
        shot_dir.mkdir(parents=True, exist_ok=True)
        flash = shot_dir / "flash.bin"
        shutil.copyfile(flash_source, flash)
        cutoff = duration if before is None else before
        schedule = [(time, message) for time, message in usb if time < cutoff]
        return run_shot(emulator, firmware, shot_dir, duration=duration, keys=HOST_KEYS, usb=schedule, flash=flash)

    connect = replay("host-claim", 2500)
    connect.expect_reply(GUIDE, b"\x00\x00\x01sloop-2.8.5\0", 2050, 2080)
    response(connect, CLAIM, 2200)
    before_claim = state_at(connect, 2100)
    assert (before_claim.mode, before_claim.view) == (PLAIN, WELCOME), (connect.log, before_claim)
    claimed = state_at(connect, 2290)
    previous = state_at(connect, 2410)
    assert claimed.mode == HOST and claimed == previous, (connect.log, claimed, previous)
    save_screen(connect, evidence / "host-claimed.png")
    ledger = []
    cursor = claimed.cursor

    for index, (record, test) in enumerate(zip(records, HOST_STEPS), 1):
        start, early_time, poll_time, expected_events = test
        usb.extend(((start, present(previous.revision, lesson, index, record)),
                    (start + 45, guide(STATE)), (early_time, poll_events(cursor)),
                    (poll_time, poll_events(cursor)), (poll_time + 35, guide(STATE))))
        shot = replay(f"host-step-{index}", poll_time + 125)
        response(shot, PRESENT, start)
        current = state_at(shot, start + 45)
        assert (current.mode, current.lesson, current.step, current.view) == (HOST, lesson, index, STEP), (
            shot.log, current)
        after = state_at(shot, poll_time + 35)
        assert (after.mode, after.lesson, after.step, after.view, after.revision) == (
            current.mode, current.lesson, current.step, current.view, current.revision
        ), (shot.log, current, after)

        _, early = events_at(shot, early_time)
        matcher = Matcher(record)
        for event in early:
            if event.revision == current.revision:
                assert not matcher.feed(event.control, event.delta), (shot.log, early)

        newest, events = events_at(shot, poll_time)
        matching = [(event.control, event.delta) for event in events if event.revision == current.revision]
        assert tuple(matching) == expected_events, (shot.log, current, events)
        matcher = Matcher(record)
        matched = [matcher.feed(control, delta) for control, delta in matching]
        assert matched == [False] * (len(matching) - 1) + [True], (shot.log, matched, matching)
        if index == 2:
            assert any(data == b"\xfa" and 3240 <= time < 3310 for time, data in shot.messages), shot.log
        if index == 4:
            assert Event(previous.revision, FX, -1) in events, (shot.log, events)
        if index == 5:
            assert Event(previous.revision, F3, -1) in early, (shot.log, early)
        ledger.append((start, current, early_time, early, poll_time, newest, events))
        cursor, previous = newest, current
        save_screen(shot, evidence / f"host-step-{index}.png")

    usb.extend(((5680, present(previous.revision, lesson, 0)), (5760, guide(STATE)), (5800, guide(STATE)),
                (5860, guide(HOST_END)), (5940, guide(STATE))))
    final = replay("host-complete-and-end", 6030)
    response(final, PRESENT, 5680)
    done = state_at(final, 5760)
    assert (done.mode, done.lesson, done.step, done.view) == (HOST, lesson, 0, DONE), (final.log, done)
    assert done == state_at(final, 5800), final.log
    response(final, HOST_END, 5860)
    welcome = state_at(final, 5940)
    assert (welcome.mode, welcome.view) == (PLAIN, WELCOME), (final.log, welcome)
    require_key_released(note_messages(final, 4700, 4770), note_messages(final, 5140, 5230), final.log)
    assert note_messages(final, 5390, 5680) == [], final.log
    for start, current, early_time, early, poll_time, newest, events in ledger:
        assert state_at(final, start + 45) == current, (final.log, current)
        assert events_at(final, early_time)[1] == early, (final.log, early)
        assert events_at(final, poll_time) == (newest, events), (final.log, newest, events)
    check_computer_lesson(lesson, records, final, usb)
    # Capture completion before HOST_END in a replay of the same schedule.
    panel = replay("host-complete", 5910, before=5860)
    assert state_at(panel, 5800) == done, (panel.log, done)
    save_screen(panel, evidence / "host-complete.png")
    with (output / "host-events.tsv").open("w") as report:
        print("step\tpoll_ms\tcursor\tevent_revision\tcontrol\tdelta", file=report)
        for _, current, _, _, poll_time, newest, events in ledger:
            for event in events:
                print(current.step, poll_time, newest, event.revision, event.control, event.delta,
                      sep="\t", file=report)
    print("Computer-led run passed: real raw events drove all five host advances, with silent F3 and explicit handback.",
          flush=True)
    if compare_local:
        for label in ("step-1", "step-2", "step-3", "step-4", "step-5", "complete"):
            with Image.open(evidence / f"local-{label}.png") as local, Image.open(evidence / f"host-{label}.png") as host:
                assert local.tobytes() == host.tobytes(), (evidence, label)
        print("All five cards and the completion display matched every LCD pixel with the same font mounted.",
              flush=True)
    check_empty_host(emulator, firmware, lesson, records[0], output, evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator", "stock", "fitted", "flash", "output", "evidence"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--lesson", type=Path, default=FIT_ROOT / "port/fixtures/01-control-check.md")
    parser.add_argument("--mode", choices=("all", "stock", "local", "host"), default="all")
    parser.add_argument("--compare-screens", type=Path,
                        help="compare LCD pixels with a previous complete evidence directory")
    args = parser.parse_args()
    if args.compare_screens and args.mode != "all":
        parser.error("--compare-screens requires --mode all")
    args.output.mkdir(parents=True, exist_ok=True)
    args.evidence.mkdir(parents=True, exist_ok=True)
    if args.mode in ("all", "stock"):
        verify_stock(args.emulator, args.stock, args.output / "stock")
    if args.mode in ("all", "local"):
        run_local(args.emulator, args.fitted, args.flash, args.output, args.evidence)
    if args.mode in ("all", "host"):
        run_host(args.emulator, args.fitted, args.flash, args.lesson, args.output, args.evidence,
                 compare_local=args.mode == "all")
    if args.mode in ("all", "local"):
        require_complete_title(args.evidence / "local-complete.png")
        save_steps_sheet(args.evidence)
        shutil.copyfile(args.output / "local-states.tsv", args.evidence / "local-states.tsv")
    if args.mode in ("all", "host"):
        require_complete_title(args.evidence / "host-complete.png")
        shutil.copyfile(args.output / "host-events.tsv", args.evidence / "host-events.tsv")
    if args.compare_screens:
        previous = {p.name for p in args.compare_screens.glob("*.png")}
        captured = {p.name for p in args.evidence.glob("*.png")}
        if not previous or captured != previous:
            raise ValueError(f"Screen inventories differ: {sorted(captured ^ previous)}")
        for name in sorted(previous):
            with Image.open(args.compare_screens / name) as old, Image.open(args.evidence / name) as new:
                if old.size != new.size or old.convert("RGB").tobytes() != new.convert("RGB").tobytes():
                    raise ValueError(f"LCD differs from previous build: {name}")
        print(f"All {len(previous)} images matched the previous build at every pixel.", flush=True)


if __name__ == "__main__":
    main()

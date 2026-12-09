#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Run the authored Hello lesson on disposable fm1-live flash and check what a learner sees and hears."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import sys

from PIL import Image

from course_usb_emulator import CAPS, SLOTS
from five_step_emulator import CLOCK_OUT, DONE, LOCAL, STEP, WELCOME, guide, save_screen, state_at
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from house_one import decode_song
from send_course import send_course
from tater_course2 import parse_course
from hello_song_emulator import LABEL, disk_song, make_fixture, project
from usb_emulator import run_shot, sysex


# All button and piano actions go through the simulated physical panel.
# F3 is the leftmost white key; the fifth white key is C4, the second black key is G#3.
ACTIONS = (
    (2400, "OCTUP"),                             # Start; step 1 loads the song.
    (4500, "OCTUP"), (5250, "OCTUP"),             # Cards 2 and 3.
    (5540, "F3"), (5800, "C4"),                  # Wrong and right white keys.
    (7550, "F#3"), (7950, "G#3"),                # Wrong and right black keys.
    (9700, "OCTUP"), (10400, "OCTUP"),            # Headphones and groovebox.
    (11200, "PLAY"), (20400, "PLAY"),             # Start / four bars at 122 BPM / stop.
    (23700, "F3"),                               # Wrong key after the three-note demo.
    (24100, "A4"), (24500, "C5"), (24900, "E5"),
    (28900, "A4"), (29300, "B4"), (29700, "C5"), (30100, "D5"), (30500, "E5"),
    (34000, "A3"), (34350, "C4"),                # First two notes of the fast run.
    (35000, "F3"),                               # Any key is silent and launches the run.
    (39000, "OCTUP"),                            # Last authored card.
)
RUN = (57, 60, 64, 69, 72, 76, 72, 69, 64, 60, 57, 60,
       64, 69, 72, 76, 72, 69, 64, 60, 57, 64, 69, 76)
END = 39800
SAMPLE_MS = 80


def keys_for(actions):
    return ",".join(f"{t}:{key}{edge}" for at, key in actions for t, edge in ((at, ""), (at + 95, "^")))


def seeded(emulator, firmware, pack, output):
    flash = make_fixture(emulator, firmware, output / "prior-song")
    packed = output / "installed.bin"
    shutil.copyfile(flash, packed)
    # The shipping sender chooses its destination from this firmware's real, read-only answers.
    identity_ops = (CAPS, 14, SLOTS)
    discovery = run_shot(emulator, firmware, output / "capabilities", duration=2500, flash=packed,
                         usb=[(2000 + 100*i, guide(op)) for i,op in enumerate(identity_ops)])
    reads = {bytes([op]): discovery.replies(78, 2000 + i*100, 2100 + i*100)[0]
             for i,op in enumerate(identity_ops)}
    image = pack.read_bytes()
    requests = []
    def plan(packet):
        requests.append(packet)
        return reads.get(packet, bytes((packet[0], 0)))
    assert send_course(image, plan) == 1, "expected the verified free USR2"
    times = [2100 + 60*i for i in range(len(requests))]
    limit = times[-1]+250
    usb = [(t, sysex(78, packet)) for t,packet in zip(times,requests)]
    usb.append((limit, guide(SLOTS)))
    shot = run_shot(emulator, firmware, output / "install", duration=limit+200, flash=packed, usb=usb)
    answers = []
    for t, packet in zip(times,requests):
        replies = shot.replies(78, t,t+60)
        assert len(replies) == 1, (shot.log,t,packet[:3],replies)
        answers.append(replies[0])
    transcript = iter(zip(requests,answers))
    def exchange(packet):
        sent, received = next(transcript)
        assert sent == packet, (sent,packet)
        return received
    assert send_course(image, exchange) == 1 and next(transcript,None) is None
    assert shot.replies(78, limit)[0][3] == 1, shot.log
    assert disk_song(packed) == disk_song(flash), "installation changed the learner's song"
    # Boot and choose Just play. The presence of a pack alone must not load its song.
    skip = output / "just-play.bin"
    shutil.copyfile(packed, skip)
    plain = run_shot(emulator, firmware, output / "just-play", duration=3000, flash=skip,
                     keys="2350:OCTDN,2450:OCTDN^", usb=[(2700,guide(1)), (2800,sysex(2,(1,0)))])
    assert state_at(plain,2700).view == 0
    plain.expect_reply(2, (1,0,111,64), 2800)
    assert disk_song(skip) == disk_song(flash), "Just play replaced the learner's music"
    return packed


def play(emulator, firmware, seed, base, label, duration=END, *, usb=(), cable=True, timed=False, actions=ACTIONS):
    dest = base / label
    dest.mkdir(parents=True)
    flash = dest / "flash.bin"
    shutil.copyfile(seed, flash)
    return run_shot(emulator, firmware, dest, duration=duration, flash=flash,
                    keys=keys_for([(t, key) for t, key in actions if t < duration]), usb=usb,
                    cable=cable, timed_lcd=timed)


def validate_house(flash, old_flash, image):
    old, old_order = disk_song(old_flash)
    new, order = disk_song(flash)
    assert all(old[n] != data for n, data in new.items()), "a seeded section survived lesson setup"
    assert old_order != order and order[0] == 6, order
    assert list(zip(order[4:16:2], order[5:16:2])) == [(0, 4), (1, 4), (2, 4), (2, 4), (3, 4), (2, 4)], order
    # Match every byte of each saved native project (including ties, velocities, and patch parameters).
    _, packed_song = parse_course(image)
    expected_order, reference = decode_song(packed_song)
    assert order == expected_order
    for slot, raw in enumerate(reference, start=2):
        assert new[slot] == raw, f"section {LABEL[slot]} differs from its native project"
    expected = {2: (20, 0, 0, 64, 72), 3: (20, 0, 20, 64, 72),
                4: (20, 22, 20, 64, 72), 5: (0, 22, 20, 56, 56), 0: (20, 22, 20, 64, 72)}
    for n, data in new.items():
        p = project(data)
        assert p['bpm'] == 122 and (n != 0 or p['selected'] == 1), (LABEL[n], p)
        rows = p['tracks']
        assert all(t['length'] == 64 for t in rows), (LABEL[n], rows)
        assert [(t['engine'], t['preset']) for t in rows[:3]] == [(0, 18), (1, 20), (1, 4)], (LABEL[n], rows)
        assert all(len(chord) == 3 for chord in rows[2]['events'].values()), LABEL[n]
        counts = tuple(len(t['events']) for t in rows) + (sum(bin(m).count("1") for m in rows[3]['events'].values()),)
        assert counts == expected[n], (LABEL[n], counts)
    # The active working loop must hold section C's actual notes, not just the same counts.
    assert [t['events'] for t in project(new[0])['tracks']] == [t['events'] for t in project(new[4])['tracks']]


def assert_melody(shot, start, end, notes, interval):
    on, off = [], []
    for time, message in shot.messages:
        if start <= time < end:
            if message[0] & 240 == 144 and message[2]:
                on.append((time, message[1]))
            if message[0] & 240 == 128 or (message[0] & 240 == 144 and not message[2]):
                off.append((time, message[1]))
    assert tuple(n for _, n in on) == notes, (shot.log, start, end, on, notes)
    assert tuple(n for _, n in off) == notes, (shot.log, start, end, off, notes)
    assert all(abs((b[0] - a[0]) - interval) <= 35 for a, b in zip(on, on[1:])), on
    assert all(abs((b[0] - a[0]) - interval * 0.7) <= 15 for a, b in zip(on, off)), (on, off)
    return [(key, at, released) for (at, key), (released, _) in zip(on, off)]


def validate_trace(shot, samples, report):
    spans = {}
    order = []
    with report.open("w") as log:
        print("time_ms\tmode\tlesson\tstep\tview\trevision\tevent_cursor", file=log)
        for t in samples:
            state = state_at(shot, t)
            print(t, state.mode, state.lesson, state.step, state.view, state.revision, state.cursor, sep="\t", file=log)
            if state.view == STEP:
                assert (state.mode, state.lesson) == (LOCAL, 1), (t, state)
                if not order or order[-1] != state.step:
                    order.append(state.step)
                spans.setdefault(state.step, []).append(t)
    # Setup may load and advance before the first sample. Its effect is tested on disk and after reboot.
    assert [i for i in order if i != 1] == list(range(2, 24)), (shot.log, order)
    assert state_at(shot, samples[0]).view == WELCOME and state_at(shot, samples[-1]).view == DONE
    windows = {2:(4100,4450), 3:(4800,5170), 4:(5640,5780), 6:(7680,7870), 8:(9450,9620),
               9:(10000,10300), 10:(10600,11080), 11:(12500,18750), 12:(19700,20250),
               14:(23820,24000), 16:(28500,28770), 19:(33650,33900), 20:(34600,34900), 23:(38500,38700)}
    for step,(lo,hi) in windows.items():
        inside = [t for t in samples if lo <= t <= hi]
        assert inside and all(t in spans[step] for t in inside), (step, inside, spans[step][:2], spans[step][-2:])
    start = next(t for t,msg in shot.messages if msg == b"\xfa" and 11000 <= t <= 11500)
    stop = next(t for t,msg in shot.messages if msg == b"\xfc" and 20000 <= t <= 20700)
    assert spans[11][0] >= start and spans[12][0] < stop
    # Bracket the transition using independently emitted stock MIDI clock ticks (24 per quarter note).
    ticks = [t for t,msg in shot.messages if msg == b"\xf8" and start <= t < stop]
    earliest,latest = spans[11][-1], spans[12][0]
    assert sum(t < latest for t in ticks) >= 384 and sum(t < earliest for t in ticks) < 395, (start, earliest, latest, ticks)
    # The learner hears the real lead during the echoes, including the two keys that introduce RUN.
    learner = ((5800,60), (7950,56), (24100,69), (24500,72), (24900,76), (28900,69),
               (29300,71), (29700,72), (30100,74), (30500,76), (34000,57), (34350,60))
    for press, note in learner:
        notes = [(msg[0], msg[1]) for ms,msg in shot.messages
                 if press <= ms < press+140 and msg[0] & 240 in (128,144)]
        assert notes == [(0x91, note), (0x81, note)], (shot.log,press,notes)
    # These time windows contain only the demonstrations. The learner plays outside them.
    demos = ((14, 21400, 23500, (69, 72, 76), 380),
             (16, 25800, 28600, (69, 71, 72, 74, 76), 380),
             (18, 31600, 33800, RUN, 70), (21, 35000, 37200, RUN, 70))
    with (report.parent / "melody-notes.tsv").open("w") as log:
        print("step\tnote\ton_ms\toff_ms", file=log)
        for step, lo, hi, phrase, interval in demos:
            for note, at, released in assert_melody(shot, lo, hi, phrase, interval):
                print(step, note, at, released, sep="\t", file=log)
    return spans


def strip_panel(emulator, firmware, seed, output, evidence):
    # Timed LCD and the physical LED matrix are sampled together. Step 11 claims no panel LEDs;
    # step 12 owns [PLAY] while it asks the learner to stop the music.
    times = [(11, t) for t in (14500, 14650, 14900)]
    times += [(12, t) for t in range(19480, 20001, 52)]
    def snapshot(item):
        step, time = item
        shot = play(emulator, firmware, seed, output, f"strip-{time}", duration=time, cable=False, timed=True)
        panel = output / f"strip-{time}.png"
        save_screen(shot, panel)
        return step, time, shot.leds, panel

    with ThreadPoolExecutor(max_workers=3) as workers:
        shots = list(workers.map(snapshot, times))
    with (evidence / "strip-panel.tsv").open("w") as report:
        print("step\tms\tled_id:duty", file=report)
        for step, time, leds, _ in shots:
            print(step, time, " ".join(f"{k}:{v:.3f}" for k,v in leds.items()), sep="\t", file=report)
    # ID 8 is the stock [HOME] indicator on TRACKS. ID 12 is the physical [PLAY] LED.
    assert all(leds.get(8, 0) > 0.02 for _, _, leds, _ in shots), [(t, led) for _,t,led,_ in shots]
    prompted = [leds.get(12, 0) for step,_,leds,_ in shots if step == 12]
    assert max(prompted) > 0.05 and min(prompted) == 0.002, prompted
    for step in (11,12):
        frames = [Image.open(path).convert("RGB") for n,_,_,path in shots if n == step]
        assert len({im.crop((0,205,240,240)).tobytes() for im in frames}) == 1, step
        assert len({im.crop((0,0,240,205)).tobytes() for im in frames}) > 1, step
    print("SLOOP playheads moved above stable strips, the stock HOME lamp remained lit, and PLAY blinked on step 12.", flush=True)


def contact_sheet(images, path):
    cols = 4
    rows = (len(images) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 240 + (cols-1)*4, rows * 240 + (rows-1)*4), "white")
    for i, image in enumerate(images):
        with Image.open(image) as source:
            sheet.paste(source.convert("RGB"), ((i%cols)*244, (i//cols)*244))
    sheet.save(path)


def run_local(emulator, firmware, seed, pack, output, evidence, screenshots, strips):
    samples = list(range(2080, END - 60, SAMPLE_MS))
    observed = play(emulator, firmware, seed, output, "observed", usb=[CLOCK_OUT, *[(t, guide(1)) for t in samples]])
    spans = validate_trace(observed, samples, evidence / "local-states.tsv")
    validate_house(observed.log.parent / "flash.bin", seed, pack.read_bytes())
    # Read live values from a fresh boot without issuing Start again.
    check = run_shot(emulator, firmware, output / "reboot-house", flash=observed.log.parent / "flash.bin",
                     duration=2700, usb=[(2100, sysex(27)),(2290, sysex(2,(1,0))), (2480, guide(1))])
    assert check.replies(27, 2100, 2290)[0][0:2] == bytes((1,4)), check.log
    check.expect_reply(2, (1,0,122,64), 2290,2480)
    assert state_at(check,2480).view == WELCOME
    # Physical cable absent from the instant of boot; timed SPI enabled from boot through completion.
    disconnected = play(emulator, firmware, seed, output, "disconnected-timed", cable=False, timed=True)
    assert not disconnected.messages
    assert save_screen(disconnected, evidence / "unplugged-complete.png") == save_screen(observed, output / "observed-complete.png")
    if screenshots:
        # Each actual card is captured by truncating precisely the same panel performance.
        frames = {f"step-{step:02}": sample[len(sample)//2] for step, sample in spans.items() if step != 1}
        frames["complete"] = END
        def capture(item):
            name, ms = item
            shot = play(emulator, firmware, seed, output, name, duration=ms, cable=False)
            target = output / (name + ".png")
            save_screen(shot, target)
            return target
        with ThreadPoolExecutor(max_workers=3) as workers:
            paths = list(workers.map(capture, frames.items()))
        contact_sheet(paths, evidence / "steps.png")
    if strips:
        strip_panel(emulator, firmware, seed, output, evidence)
    print("Hello completed locally, with the cable absent and with read-only USB observation.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("emulator","firmware","pack","output","evidence"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--seed", type=Path, help="reuse an installed marker-song seed for this exact firmware")
    parser.add_argument("--skip-sheet", action="store_true")
    parser.add_argument("--seed-only", action="store_true")
    parser.add_argument("--skip-strips", action="store_true", help="skip the extra timed strip snapshots")
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    args.evidence.mkdir(exist_ok=True, parents=True)
    seed = args.seed or seeded(args.emulator, args.firmware, args.pack, args.output)
    if not args.seed_only:
        run_local(args.emulator, args.firmware, seed, args.pack, args.output, args.evidence,
                  not args.skip_sheet, not args.skip_strips)


if __name__ == "__main__":
    main()

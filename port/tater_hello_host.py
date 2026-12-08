# SPDX-License-Identifier: GPL-3.0-only
"""Lead a mounted scene course one step at a time over SLOOP command 78."""
import struct

from tater_host import claim, from_u21, present, state, u21
from tater_song import from_u35, save_before_lesson

FIT = "sloop-2.8.5"
RESOURCE_INFO, PRESENT_RESOURCE, OBSERVE, TIMED_EVENTS = 10, 11, 12, 13
READ_DIAL = 15


def timed_events(reply):
    if len(reply) < 5 or reply[0] != TIMED_EVENTS:
        raise ValueError("invalid timed event reply")
    cursor = from_u21(reply[2:5])
    if reply[1] == 6 and len(reply) == 5:
        return cursor, None
    if reply[1] or (len(reply)-5) % 8:
        raise ValueError("invalid timed event history")
    events = [(from_u21(reply[p:p+3]), reply[p+3], reply[p+4]-64, from_u21(reply[p+5:p+8]))
              for p in range(5, len(reply), 8)]
    return cursor, events


def dial_observation(reply, revision):
    """Decode the visible NOTES dial and the bass pattern stored in steps 1–16."""
    if len(reply) != 10 or reply[:5] != bytes([READ_DIAL, 0]) + u21(revision):
        raise RuntimeError(f"instrument could not read the requested dial: {list(reply)}")
    page, value = reply[5:7]
    mask = from_u21(reply[7:10])
    if page not in (0, 1) or (value != 127 and not 1 <= value <= 64) or mask > 0xffff:
        raise ValueError("invalid SLOOP NOTE dial observation")
    return page, value, mask


class HelloLesson:
    """The computer decides when to present each card, using the emulator or device's observations."""

    def __init__(self, exchange, image, number=1, *, before_setup, experienced=False):
        from pack_lesson import validate_fit_behavior
        from tater_course2 import parse_course
        from tater_sequence import Behavior

        self.exchange = exchange
        self.number = number
        self.step = 0
        self.claimed = False
        self.full_course = image[32:36] == b"T2C4"
        self.experienced = experienced
        if self.full_course:
            from tater_course4 import parse_course as parse_full_course
            lessons, _song = parse_full_course(image)
        else:
            lessons, _song = parse_course(image, fit_behavior=validate_fit_behavior)
        if image[5:16] != FIT.encode("ascii").ljust(11, b"\0"):
            raise ValueError("the course was packed for a different fit")
        if not 1 <= number <= len(lessons):
            raise ValueError(f"course has no lesson {number}")
        self.behaviors = lessons[number-1] if self.full_course else [
            Behavior(behavior) for behavior, _scene in lessons[number-1]]
        if self.request(b"\x00") != b"\x01" + FIT.encode() + b"\0":
            raise ValueError("the connected instrument has a different fit")
        mounted = self.request(bytes([RESOURCE_INFO]))
        if from_u35(mounted) != struct.unpack_from("<I", image, 20)[0]:
            raise ValueError("send this course to the instrument before leading it")
        try:
            self.request(claim(FIT))
            self.claimed = True
            mode, _, _, _, self.revision, self.cursor = self.read_state()
            if mode != 2:
                raise RuntimeError("the instrument left the computer-led lesson")
            # Claim holds the startup screen while the read-only editor capture takes its snapshot.
            self.backup = before_setup()
            self.present_step(1)
        except BaseException:
            self.close()
            raise

    def request(self, packet):
        reply = bytes(self.exchange(packet))
        if reply[:2] != bytes([packet[0], 0]):
            raise RuntimeError(f"TATER command {packet[0]} returned {list(reply)}")
        return reply[2:]

    def read_state(self):
        return state(b"\x01\x00" + self.request(b"\x01"))

    def present_step(self, next_step):
        mode, _, _, _, revision, cursor = self.read_state()
        if mode != 2 or revision != self.revision:
            raise RuntimeError("the instrument left the current computer prompt")
        if self.full_course and self.experienced:
            while next_step <= len(self.behaviors) and self.behaviors[next_step-1].flags & 1:
                next_step += 1
        if next_step > len(self.behaviors):
            self.request(present(revision, self.number, 0))
            self.step = 0
            return
        self.request(bytes([PRESENT_RESOURCE]) + u21(revision) + bytes([self.number, next_step]))
        mode, lesson, step, _, new_revision, _ = self.read_state()
        if (mode, lesson, step) != (2, self.number, next_step) or new_revision == revision:
            raise RuntimeError("the instrument did not enter the requested lesson step")
        # Read the first new edge even if it arrived during the PRESENT/STATE exchange.
        self.step, self.revision, self.cursor = next_step, new_revision, cursor
        if not self.full_course:
            self.behaviors[self.step-1].reset_input()

    def poll(self):
        if not self.step:
            return True
        if self.full_course:
            packet = bytes((16,)) + u21(self.revision)
            data = self.request(packet)
            if len(data) != 9 or from_u21(data[:3]) != self.revision:
                raise RuntimeError("The FM-1 left this lesson step")
            listening, phase, destination = data[3:6]
            if listening and phase == 9:
                if not 1 <= destination <= len(self.behaviors)+1:
                    raise ValueError("Invalid next lesson step")
                self.present_step(destination)
            return self.step == 0
        behavior = self.behaviors[self.step-1]
        self.cursor, entries = timed_events(self.exchange(bytes([TIMED_EVENTS]) + u21(self.cursor)))
        if entries is None:
            from tater_sequence import ANY, ECHO, NEXT
            if behavior.op in (ANY, ECHO, NEXT):
                # The FM-1 may have lit a later key while USB was delayed. Restart this prompt
                # on both sides so its next blinking key matches the sequence the computer expects.
                self.present_step(self.step)
                return False
        else:
            for rev, control, change, elapsed_ms in entries:
                if rev == self.revision:
                    behavior.event(control, change, elapsed_ms)
        reply = bytes(self.exchange(bytes([OBSERVE]) + u21(self.revision)))
        if reply == bytes([OBSERVE, 3]):
            return False
        if len(reply) != 12 or reply[:5] != bytes([OBSERVE, 0]) + u21(self.revision) or reply[5] > 1:
            raise RuntimeError(f"instrument could not observe the current prompt: {list(reply)}")
        music_q8 = from_u21(reply[6:9])
        elapsed_ms = from_u21(reply[9:12])
        observation = None
        if behavior.wants_dial:
            dial = bytes(self.exchange(bytes([READ_DIAL]) + u21(self.revision)))
            if dial == bytes([READ_DIAL, 3]):
                return False
            observation = dial_observation(dial, self.revision)
        if behavior.ready(elapsed_ms, music_q8, bool(reply[5]), observation):
            self.present_step(self.step+1)
        return self.step == 0

    def close(self):
        if self.claimed:
            self.claimed = False
            # If the cable was removed, preserve the original exception and the recovery file.
            try:
                mode, _, _, _, revision, _ = self.read_state()
                if mode == 2 and revision == getattr(self, "revision", None):
                    self.request(b"\x09")
            except Exception:
                pass


def begin_hello(guide_exchange, editor_exchange, image, backup_dir, number=1, *, on_backup=None, experienced=False):
    def before_setup():
        saved = save_before_lesson(editor_exchange, backup_dir)
        if on_backup:
            on_backup(saved)
        return saved

    return HelloLesson(guide_exchange, image, number, before_setup=before_setup, experienced=experienced)

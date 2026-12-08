# SPDX-License-Identifier: GPL-3.0-only
"""Compile authored performance actions and evaluate them in a computer-led lesson."""
import re

AUTO, NEXT, ECHO, PLAYING, STOPPED, BARS, DELAY, ANY, SETUP = range(9)
SILENT = 128
NOTE_OFFSETS = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
WHITE_KEYS = tuple(i for i in range(27) if (53 + i) % 12 in NOTE_OFFSETS.values())
BLACK_KEYS = tuple(i for i in range(27) if i not in WHITE_KEYS)


def note_key(word):
    note = re.fullmatch(r"([A-G])(#?)([0-9])", word.upper())
    if note:
        letter, sharp, octave = note.groups()
        key = (int(octave) + 1) * 12 + NOTE_OFFSETS[letter] + bool(sharp) - 53
        if 0 <= key < 27:
            return key
    raise ValueError(f"Expected an FM-1 note from F3 to G5, got {word!r}")


def phrase_keys(words, phrases, expanding=()):
    result = []
    numbered = ()
    for word in words:
        name = word.upper()
        if name in phrases:
            if name in expanding:
                raise ValueError(f"Recursive phrase {name}")
            notes = phrases[name].split()
            result.extend(phrase_keys(notes, phrases, expanding + (name,)))
        elif name in ("BOX", "BOXES", "WHITE"):
            numbered = WHITE_KEYS
        elif name == "BLACK":
            numbered = BLACK_KEYS
        elif name in ("KEY", "KEYS"):
            if not numbered:
                numbered = WHITE_KEYS
        elif numbered and word.isdecimal() and 1 <= int(word) <= len(numbered):
            result.append(numbered[int(word) - 1])
        else:
            result.append(note_key(word))
    if not result or len(result) > 255:
        raise ValueError("A phrase needs between 1 and 255 notes")
    return bytes(result)


def validate_behavior(b):
    if len(b) < 5 or len(b) != 5 + b[3] + b[4] or bool(b[2]) != bool(b[3]):
        raise ValueError("Invalid performance record length or note interval")
    op, arg = b[0] & 127, b[1]
    if op > SETUP or (op == ECHO) != bool(b[4]) or any(k > 26 for k in b[5:]):
        raise ValueError("Invalid performance action or FM-1 key")
    if op in (BARS, DELAY):
        valid_arg = arg > 0
    elif op == ANY:
        valid_arg = arg < 27
    else:
        valid_arg = arg == 0
    if not valid_arg:
        raise ValueError("Invalid performance action argument")


def compile_behavior(fields, phrases):
    """The field mapping preserves the Markdown's labels. Phrase names map to note text."""
    supported = {"Setup", "Card", "Strip", "Big", "Reply", "OCT+", "Do",
                 "Until", "Wait", "Play", "Echo", "Keys"}
    extra = fields.keys() - supported
    if extra:
        raise ValueError(f"Unsupported action fields: {', '.join(sorted(extra))}")
    play = echo = b""
    speed = arg = 0
    if "Play" in fields:
        words = fields["Play"].replace(",", " ").split()
        # The on-device reference stores whole tens of milliseconds.
        speeds = {"slow": 50, "fast": 7}
        speed = speeds.get(words[-1].lower(), 38) if words else 38
        if words and words[-1].lower() in speeds:
            words.pop()
        play = phrase_keys(words, phrases)
    if "Echo" in fields:
        echo = phrase_keys(fields["Echo"].replace(",", " ").split(), phrases)

    kinds = [name for name in ("Setup", "OCT+", "Echo", "Until", "Wait", "Reply") if name in fields]
    if len(kinds) > 1:
        raise ValueError(f"Unsupported combination of actions: {', '.join(kinds)}")
    action = kinds[0] if kinds else ""
    if action == "Setup":
        # The packer maps a fit's authored setup to its validated song resource.
        op = SETUP
    elif action == "OCT+":
        op = NEXT
    elif action == "Echo":
        op = ECHO
    elif action == "Until":
        if fields.get("Do") != "press PLAY" or fields["Until"] not in ("playing", "stopped"):
            raise ValueError("Unsupported transport condition")
        op = PLAYING if fields["Until"] == "playing" else STOPPED
    elif action == "Wait":
        bars = re.fullmatch(r"([0-9]+) bars?", fields["Wait"])
        if not bars or not 1 <= int(bars[1]) <= 255:
            raise ValueError(f"Unsupported wait {fields['Wait']!r}")
        op, arg = BARS, int(bars[1])
    elif action == "Reply":
        op, arg = DELAY, 12
    elif "Do" in fields:
        any_key = re.fullmatch(r"tap (\S+) or any key", fields["Do"])
        if not any_key:
            raise ValueError(f"Unsupported action {fields['Do']!r}")
        op, arg = ANY, note_key(any_key[1])
    elif play:
        op = AUTO
    else:
        raise ValueError("No action for this step")
    if "Do" in fields and op not in (ANY, PLAYING, STOPPED):
        raise ValueError("Unsupported additional Do action")
    if "Keys" in fields:
        if fields["Keys"] != "silent":
            raise ValueError(f"Unsupported key mode {fields['Keys']!r}")
        op |= SILENT
    result = bytes((op, arg, speed, len(play), len(echo))) + play + echo
    if len(result) > 255:
        raise ValueError("Action record exceeds 255 bytes")
    validate_behavior(result)
    return result


class Behavior:
    def __init__(self, record):
        validate_behavior(record)
        self.record = record
        self.op = record[0] & 127
        self.demo_ms = record[2] * record[3] * 10
        self.echo_keys = record[5 + record[3]:]
        self.reset_input()

    def reset_input(self):
        self.echo = 0
        self.down = False
        self.hit = False

    def event(self, control, change, event_ms):
        if event_ms < self.demo_ms:
            return
        if self.op == NEXT and control == 1:
            if change < 0 and self.down:
                self.hit = True
            self.down = change > 0
        elif self.op == ECHO and change > 0 and self.echo < len(self.echo_keys):
            if control == 14 + self.echo_keys[self.echo]:
                self.echo += 1
        elif self.op == ANY and change > 0 and 14 <= control < 41:
            self.hit = True

    def ready(self, elapsed_ms, music_q8, playing):
        if elapsed_ms < self.demo_ms:
            return False
        if self.op in (NEXT, ANY):
            return self.hit
        if self.op == ECHO:
            return self.echo == len(self.echo_keys)
        if self.op in (PLAYING, STOPPED):
            return bool(playing) == (self.op == PLAYING)
        if self.op == BARS:
            return music_q8 >= self.record[1] * 4 * 256
        if self.op == DELAY:
            return elapsed_ms - self.demo_ms >= self.record[1] * 100
        return True

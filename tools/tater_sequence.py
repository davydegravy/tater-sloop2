# SPDX-License-Identifier: GPL-3.0-only
"""Compile authored performance actions and evaluate them in a computer-led lesson."""
import re

from tater_pack import BUTTONS, KNOBS

AUTO, NEXT, ECHO, PLAYING, STOPPED, BARS, DELAY, ANY, SETUP, PAGE, DIAL, DIAL_NOTES = range(12)
NO_VALUE = 127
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


def validate_behavior3(b):
    if len(b) < 5:
        raise ValueError("Incomplete performance record")
    if b[0] == SETUP and b[1] == 1:
        if len(b) == 5 and not any(b[2:]):
            return
        raise ValueError("Invalid setup record")
    if b[0] not in (PAGE, DIAL, DIAL_NOTES):
        return validate_behavior(b)
    if not 0 < b[1] < NO_VALUE or b[3] or b[4]:
        raise ValueError("Invalid page or dial record")
    if b[0] == PAGE:
        if len(b) == 5 and b[2] <= len(BUTTONS):
            return
    elif (len(b) >= 7 and b[2] == 0 and b[5] < len(KNOBS) and b[6] < NO_VALUE):
        if b[0] == DIAL and len(b) == 7:
            return
        if (b[0] == DIAL_NOTES and len(b) == 11 and b[7] < 127 and b[8] < 27
                and 1 <= b[6] <= 16 and int.from_bytes(b[9:], "little") & (1 << (b[6] - 1))):
            return
    raise ValueError("Invalid page, control, target or required notes")


def _compile_observation(fields, words):
    actions = set(fields) - {"Card", "Strip", "Strip top", "Big", "Until", "Page", "Do", "Dial", "Robot"}
    if actions:
        raise ValueError(f"Unsupported additional page or dial fields: {', '.join(sorted(actions))}")
    until = fields["Until"]
    do = fields.get("Do", "")
    if until.startswith("page "):
        heading = re.fullmatch(r"page (?:is )?(.+)", until)
        if not heading:
            raise ValueError("Missing page name")
        page = heading[1]
        if "Page" in fields or "Dial" in fields:
            raise ValueError("A page wait cannot also request a dial")
        button = 0
        if do:
            if not do.startswith("press ") or do[6:] not in BUTTONS:
                raise ValueError(f"Unsupported page action {do!r}")
            button = BUTTONS.index(do[6:]) + 1
        record = bytes((PAGE, words["pages"][page], button, 0, 0))
    else:
        page_name = fields["Page"]
        page = words["pages"][page_name]
        dial = re.fullmatch(r"(.+) says (\d+)", fields.get("Dial", until))
        if not dial or dial[1] not in KNOBS or int(dial[2]) >= NO_VALUE:
            raise ValueError("Expected a printed encoder name and numerical dial value")
        knob = KNOBS.index(dial[1])
        value = int(dial[2])
        bounds = words.get("dials", {}).get(page_name, {}).get(dial[1])
        if bounds is None:
            raise ValueError(f"{page_name} has no supported numerical dial for {dial[1]}")
        if not bounds[0] <= value <= bounds[1]:
            raise ValueError(f"{page_name} {dial[1]} must be between {bounds[0]} and {bounds[1]}")
        if "Dial" not in fields:
            if do and do != f"turn {dial[1]}":
                raise ValueError(f"Unsupported dial action {do!r}")
            record = bytes((DIAL, page, 0, 0, 0, knob, value))
        else:
            notes = re.fullmatch(r"(.+) has notes on box(?:es)? (\d+(?: \d+)*)", until)
            tap = re.fullmatch(r"tap (\S+)", do)
            if not notes or not tap:
                raise ValueError("A note-writing dial step requires its track, boxes and piano key")
            boxes = [int(number) for number in notes[2].split()]
            if not all(1 <= box <= 16 for box in boxes):
                raise ValueError("Note box outside 1–16")
            mask = sum(1 << (box-1) for box in set(boxes))
            record = bytes((DIAL_NOTES, page, 0, 0, 0, knob, value,
                            words["tracks"][notes[1]], note_key(tap[1]))) + mask.to_bytes(2, "little")
    validate_behavior3(record)
    return record


def compile_behavior(fields, phrases, words=None):
    """The field mapping preserves the Markdown's labels. Phrase names map to note text."""
    until = fields.get("Until", "")
    if "Page" in fields or "Dial" in fields or until.startswith("page "):
        if words is None or not until:
            raise ValueError("A page or dial wait needs the fit's words and an Until condition")
        return _compile_observation(fields, words)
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
        if words is not None:
            arg = words["setups"][fields["Setup"]]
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
    (validate_behavior3 if words is not None else validate_behavior)(result)
    return result


class Behavior:
    def __init__(self, record):
        validate_behavior3(record)
        self.record = record
        self.op = record[0] & 127
        self.wants_dial = self.op in (PAGE, DIAL, DIAL_NOTES)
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

    def ready(self, elapsed_ms, music_q8, playing, observation=None):
        if self.wants_dial:
            if observation is None:
                return False
            page, value, notes = observation
            if page != self.record[1]:
                return False
            if self.op == PAGE:
                return True
            if value == NO_VALUE:
                return False
            if self.op == DIAL:
                return value == self.record[6]
            required = int.from_bytes(self.record[9:11], "little")
            return notes & required == required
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

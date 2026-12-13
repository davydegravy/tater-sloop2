#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Validate native SLOOP 2.8.5 projects and delta-pack four sections and an order."""
import argparse
import base64
import json
import math
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
SCORE = ROOT / "songs/house-one.json"
VOICES = ROOT / "port/assets/house-one-voices.fun6"
PROJECT_SIZE = 3816
TRACK_OFFSET, TRACK_SIZE, STEPS_OFFSET, STEP_SIZE = 76, 934, 134, 10
ORDER_SIZE = 36
SECTIONS = "ABCD"
DRUM_LANE = {36: 0, 39: 3, 42: 4, 46: 5}
REST = bytes((0, 0, 0, 0, 0, 2, 0, 0, 0, 0))
TIE = bytes((0, 0, 0, 0, 0, 1, 0, 0, 0, 0))


def fnv(data):
    result = 2166136261
    for value in data:
        result = ((result ^ value) * 16777619) & 0xffffffff
    return result


def check_project(raw):
    if (len(raw) != PROJECT_SIZE or raw[:8] != struct.pack("<4sI", b"6NUF", PROJECT_SIZE)
            or struct.unpack_from("<I", raw, PROJECT_SIZE - 4)[0] != fnv(raw[:-4])):
        raise ValueError("invalid stock section size, magic or checksum")


def pattern(notes, length, drum):
    """Follow the tagged editor's SMF.toSteps mapping, including ties and each drum's level."""
    starts = {}
    for pitch, beat, duration, vel in notes:
        at = math.floor(beat * 4 + .5)
        end = max(at + 1, math.floor((beat + duration) * 4 + .5))
        if not 0 <= at < length or not 0 <= pitch < 128 or not 1 <= vel <= 127 or duration <= 0:
            raise ValueError(f"invalid note {pitch, beat, duration, vel}")
        starts.setdefault(at, []).append((pitch, end, vel))
    rows = [bytes(STEP_SIZE) if drum else REST for _ in range(64)]
    ordered = sorted(starts)
    for i, at in enumerate(ordered):
        group = sorted(starts[at])
        pitches = [pitch for pitch, _, _ in group]
        if len(set(pitches)) != len(pitches):
            raise ValueError("duplicate pitch on a single step")
        if drum:
            hits, levels = 0, 0
            for pitch, _, vel in group:
                lane = DRUM_LANE[pitch]
                hits |= 1 << lane
                # SLOOP's standard MIDI drum input uses ghost, soft, normal and hard.
                level = 1 if vel < 56 else 2 if vel < 88 else 0 if vel < 116 else 3
                levels |= level << (2 * lane)
            rows[at] = struct.pack("<HII", hits, levels, 0)
        else:
            if len(group) > 4:
                raise ValueError("a SLOOP synth step holds four notes")
            rows[at] = bytes(pitches + [0] * (4 - len(group)) +
                             [len(group), 0, 0, max(n[2] for n in group), 0, 0])
            end = min(max(n[1] for n in group), ordered[i + 1] if i + 1 < len(ordered) else length)
            for tie in range(at + 1, end):
                rows[tie] = TIE
    return b"".join(rows)


def make_sections(spec):
    voices = VOICES.read_bytes()
    check_project(voices)
    if [t["role"] for t in spec["tracks"]] != ["bass", "lead", "chords", "drums"]:
        raise ValueError("HOUSE ONE needs its four SLOOP 2 tracks in panel order")
    sound_names = [t["sloop"].get("preset") or t["sloop"].get("kit") for t in spec["tracks"]]
    if sound_names != ["MONO BASS", "FM PLUCK", "M1 PIANO", "HOUSE"]:
        raise ValueError("the stock voice snapshot does not contain these presets")
    sections = []
    for name in SECTIONS:
        project = bytearray(voices)
        sec = spec["sections"][name]
        length = 16 * sec["bars"]
        if not 1 <= length <= 64:
            raise ValueError("section exceeds SLOOP's 64-step pattern")
        struct.pack_into("<h", project, 8, spec["tempo"])
        project[72] = 1  # native project.sel: lead
        for k, track in enumerate(spec["tracks"]):
            off = TRACK_OFFSET + k * TRACK_SIZE
            drum = k == 3
            level = track["sloop"]["level"]
            struct.pack_into("<h", project, 8 + 2 * 25 if drum else off, level)
            struct.pack_into("<hh", project, off + 2 * 29, length, 2)  # SLEN, SDIV 1/16
            if not drum:
                voice = {"MONO": 1, "POLY": 0}[track["sloop"]["voice"]]
                struct.pack_into("<h", project, off + 2 * 37, voice)
            pos = off + STEPS_OFFSET
            project[pos:pos + 64 * STEP_SIZE] = pattern(sec["clips"][track["name"]], length, drum)
        struct.pack_into("<I", project, PROJECT_SIZE - 4, fnv(project[:-4]))
        sections.append(bytes(project))
    # SLOOP's SONG screen exposes existing entries when KNOB4 grows the order.
    # Keep the dormant entries initialized just as arr_defaults() does.
    order = bytearray(4) + bytearray(v for i in range(16) for v in (i % 4, 4))
    order[0] = len(spec["order"])
    for i, (name, bars) in enumerate(spec["order"]):
        struct.pack_into("BB", order, 4 + 2 * i, SECTIONS.index(name), bars)
    check_order(order)
    return bytes(order), sections


def check_order(order):
    if len(order) != ORDER_SIZE or not 1 <= order[0] <= 16 or order[1] > 1:
        raise ValueError("invalid SLOOP song order")
    for i in range(order[0]):
        scene, bars = order[4 + 2*i:6 + 2*i]
        if scene >= 4 or not 1 <= bars <= 64:
            raise ValueError("invalid section or duration in song order")


def changes(previous, current):
    """Merge neighboring spans when the clean gap costs no more than another span header."""
    diff = [i for i, (a, b) in enumerate(zip(previous, current)) if a != b]
    if diff:
        first = last = diff[0]
        for pos in diff[1:]:
            if pos - last > 5:
                yield first, current[first:last + 1]
                first = pos
            last = pos
        yield first, current[first:last + 1]


def read_projects(spec):
    """Read a 2.8.5 editor export entirely offline. Never contact the device."""
    if (spec.get("format") != "sloop-song" or spec.get("version") != 1 or
            spec.get("firmware") not in ("SLOOP 2.8.5","FELUCCA SLOOP 2.8.5")):
        raise ValueError("use an editor export from SLOOP 2.8.5")
    objects = {}
    for entry in spec["objects"]:
        key = entry["id"]
        if type(key) is not int or key not in (0,2,3,4,5) or key in objects:
            raise ValueError("unexpected or duplicate SLOOP object")
        raw = base64.b64decode(entry["data"], validate=True)
        check_project(raw)
        if entry["len"] != len(raw) or zlib.crc32(raw) != entry["crc"]:
            raise ValueError("SLOOP object checksum or length mismatch")
        objects[key] = raw
    if 0 not in objects:
        raise ValueError("missing working loop")
    return objects


def read_order(spec):
    if not isinstance(spec.get('order'), str):
        raise ValueError("no saved order, select --song-source loop or a saved section")
    order = base64.b64decode(spec['order'], validate=True)
    check_order(order)
    return order


SOURCES = ('loop', *SECTIONS, 'arrangement', 'all')


def import_song(spec, source=None):
    """Choose the material explicitly whenever a working edit could be lost."""
    objects = read_projects(spec)
    if source is None:
        if len(objects) == 1:
            source = 'loop'
        elif len(objects) == 5 and objects[0] in [objects[i] for i in range(2, 6)]:
            source = 'all'  # Existing complete, saved score.
        else:
            raise ValueError("choose --song-source loop, A/B/C/D, arrangement or all before packing")
    if source in ('loop', *SECTIONS):
        key = 0 if source == 'loop' else SECTIONS.index(source) + 2
        if key not in objects:
            raise ValueError(f"section {source} is empty")
        # The player stores four slots even for a single loop. No other music is copied.
        order = bytes([1,0,0,0]) + bytes(v for i in range(16) for v in (i%4,4))
        return order, [objects[key]] * 4
    if source not in ('arrangement', 'all'):
        raise ValueError("unknown music selection")
    order = read_order(spec)
    used = list(order[4:4+2*order[0]:2])
    needed = range(4) if source == 'all' else used
    for i in needed:
        if i+2 not in objects:
            raise ValueError(f"section {SECTIONS[i]} is missing, select the loop or a saved section")
    # Preserve the original section letters, even when an order starts with C.
    return order, [objects[(i if i in needed else used[0])+2] for i in range(4)]


def encode_song(spec_path=SCORE, source=None):
    path = Path(spec_path)
    spec = json.loads(path.read_text(encoding="utf-8"))
    if path.suffix.lower() == ".sloopsong":
        order, sections = import_song(spec, source)
    else:
        if source is not None:
            raise ValueError("--song-source requires a .sloopsong export")
        order, sections = make_sections(spec)
    return encode_sections(order, sections)


def encode_sections(order, sections):
    data = bytearray(order)
    previous = bytes(PROJECT_SIZE)
    for current in sections:
        for offset, span in changes(previous, current):
            data.extend(struct.pack("<HH", offset, len(span)))
            data.extend(span)
        data.extend(b"\xff\xff")
        previous = current
    if decode_song(data) != (order, sections):
        raise ValueError("song pack does not reproduce its native sections")
    return bytes(data)


def decode_song(data):
    """Validate every copy bound and the same native checksums before presenting an asset to the sender."""
    order = bytes(data[:ORDER_SIZE])
    check_order(order)
    sections = []
    current = bytearray(PROJECT_SIZE)
    pos = ORDER_SIZE
    for _ in SECTIONS:
        last = 0
        while pos + 2 <= len(data):
            offset, = struct.unpack_from("<H", data, pos)
            pos += 2
            if offset == 65535:
                break
            if pos + 2 > len(data):
                raise ValueError("incomplete section span")
            size, = struct.unpack_from("<H", data, pos)
            pos += 2
            if offset < last or not size or offset + size > PROJECT_SIZE or pos + size > len(data):
                raise ValueError("invalid section span")
            last = offset + size
            current[offset:last] = data[pos:pos + size]
            pos += size
        else:
            raise ValueError("missing end of section")
        check_project(current)
        sections.append(bytes(current))
    if pos != len(data):
        raise ValueError("extra bytes after the song")
    return order, sections


def clip_bars(data):
    """tc4_clip slices 16 steps per bar and requires them on every track."""
    _, sections = decode_song(data)
    return [min(struct.unpack_from("<h", section, TRACK_OFFSET + k*TRACK_SIZE + 2*29)[0]
                for k in range(4)) // 16 for section in sections]


def validate_song(data):
    decode_song(data)


def editor_song(data):
    order, sections = decode_song(data)
    objects = [{"id": i, "len": len(raw), "crc": zlib.crc32(raw),
                "data": base64.b64encode(raw).decode("ascii")}
               for i, raw in [(0, sections[2]), *enumerate(sections, start=2)]]
    return {"format": "sloop-song", "version": 1, "firmware": "SLOOP 2.8.5", "name": "HOUSE ONE",
            "order": base64.b64encode(order).decode("ascii"), "objects": objects}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--editor-song", type=Path)
    args = parser.parse_args()
    binary = encode_song()
    args.output.write_bytes(binary)
    if args.editor_song:
        args.editor_song.write_text(json.dumps(editor_song(binary), indent=2) + "\n")

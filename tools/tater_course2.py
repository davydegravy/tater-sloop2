# SPDX-License-Identifier: GPL-3.0-only
"""Pack authored lesson behavior and scenes together with a fit's opaque song."""
from pathlib import Path
import struct
import zlib

from tater_pack import FONT, validate_fonts
from tater_scene import compile_step_scene, read_authored_lesson, scene_version, validate_scene
from tater_sequence import compile_behavior, validate_behavior, validate_behavior3

HEADER = struct.Struct("<4sB11sIIII")
RESERVE = 1024


def course_image(paths, song, fit, *, words=None):
    lessons = [read_authored_lesson(Path(path)) for path in paths]
    if not 1 <= len(lessons) <= 63:
        raise ValueError("course needs between 1 and 63 lessons")
    version = 2
    payload = bytearray(10 + 2 * len(lessons))
    for index, (number, title, phrases, steps) in enumerate(lessons):
        if number != index + 1 or not 1 <= len(steps) <= 127:
            raise ValueError("lesson numbers must be consecutive and have 1–127 steps")
        if len(payload)>65535:
            raise ValueError("lesson directory exceeds 65535 bytes")
        struct.pack_into("<H", payload, 10 + 2 * index, len(payload))
        payload.extend(bytes((number, len(steps))) + title.encode("ascii") + b"\0")
        for step, fields in enumerate(steps, 1):
            try:
                behavior = compile_behavior(fields, phrases, words=words)
                scene = compile_step_scene(fields)
                version = max(version, scene_version(scene))
                if version == 2:
                    try:
                        validate_behavior(behavior)
                    except ValueError:
                        validate_behavior3(behavior)
                        version = 3
                payload.extend(struct.pack("<HB", 3 + len(behavior) + len(scene), len(behavior)))
                payload.extend(behavior)
                payload.extend(scene)
            except (ValueError, KeyError, struct.error) as err:
                raise ValueError(f"lesson {number}, step {step}: {err}") from err
    font = FONT.read_bytes()
    if len(payload)>65535:
        raise ValueError("lesson directory exceeds 65535 bytes")
    struct.pack_into("<4sHBBH", payload, 0, b"T2C2" if version == 2 else b"T2C3", len(payload), len(lessons), 0, len(font))
    payload.extend(font)
    payload.extend(song)
    progress_at = len(payload)
    payload.extend(b"\xff"*RESERVE)
    fit = fit.encode("ascii")
    if not 1 <= len(fit) <= 11 or b"\0" in fit:
        raise ValueError("fit identity must use 1–11 ASCII bytes")
    image = HEADER.pack(b"T2PK",1,fit,len(payload),zlib.crc32(payload),progress_at,RESERVE) + payload
    parse_course(image)
    return image


def parse_course(image, *, fit_behavior=None):
    if len(image) < HEADER.size:
        raise ValueError("incomplete course")
    magic, version, fit, size, crc, at, reserve = HEADER.unpack_from(image)
    content = image[HEADER.size:]
    if (magic != b"T2PK" or version != 1 or not fit.rstrip(b"\0") or size != len(content)
            or at + RESERVE != size or reserve != RESERVE or content[at:] != b"\xff"*RESERVE
            or crc != zlib.crc32(content)):
        raise ValueError("invalid course header or checksum")
    return parse_content(content[:at], fit_behavior=fit_behavior)


def parse_content(content, *, fit_behavior=None):
    if len(content)<12:
        raise ValueError("incomplete course directory")
    magic, font_at, count, reserved, font_len = struct.unpack_from("<4sHBBH", content)
    first = 10 + 2 * count
    song_at = font_at + font_len
    if (magic not in (b"T2C2", b"T2C3") or not 1<=count<=63 or reserved or first>font_at or song_at>len(content)):
        raise ValueError("invalid sequence directory")
    offsets = struct.unpack_from(f"<{count}H",content,10) + (font_at,)
    if offsets[0]!=first:
        raise ValueError("invalid first lesson offset")
    lessons = []
    for number,(pos,end) in enumerate(zip(offsets,offsets[1:]),1):
        if pos+4>=end or end>font_at or content[pos]!=number:
            raise ValueError("invalid lesson bounds")
        step_count = content[pos+1]
        title_end = content.find(b"\0",pos+2,end)
        if (not 1<=step_count<=127 or title_end<=pos+2
                or any(b<32 or b>126 for b in content[pos+2:title_end])):
            raise ValueError("invalid lesson name or step count")
        pos=title_end+1
        steps=[]
        for _ in range(step_count):
            if pos+3>end:
                raise ValueError("truncated step")
            length, beh_len = struct.unpack_from("<HB",content,pos)
            if length<3+beh_len or pos+length>end:
                raise ValueError("invalid step bounds")
            split=pos+3+beh_len
            behavior,scene=content[pos+3:split],content[split:pos+length]
            (validate_behavior if magic == b"T2C2" else validate_behavior3)(behavior)
            if magic == b"T2C3" and fit_behavior:
                fit_behavior(behavior)
            validate_scene(scene,version=magic[3]-48)
            steps.append((behavior,scene))
            pos+=length
        if pos!=end:
            raise ValueError("unexpected bytes after lesson")
        lessons.append(steps)
    validate_fonts(content[font_at:song_at])
    return lessons,content[song_at:]

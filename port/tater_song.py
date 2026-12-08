# SPDX-License-Identifier: GPL-3.0-only
"""Save the current song with SLOOP 2.8.5's ordinary editor protocol and .sloopsong format."""
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile
import zlib

from tater_host import pack7

BK_LIST, BK_GET, BK_PUT = 34, 35, 36
SECTIONS = (2, 3, 4, 5)
ORDER_START, ORDER_END = 48, 84
PROJECT_SIZES = {1: 688, 2: 2552, 3: 2584, 4: 3112, 5: 3840, 6: 3816}


def u35(value):
    return bytes((value >> shift) & 127 for shift in range(0, 35, 7))


def from_u35(data):
    if len(data) != 5 or data[-1] > 15:
        raise ValueError("invalid SLOOP length or CRC")
    return sum(value << shift for value, shift in zip(data, range(0, 35, 7)))


def unpack7(data, length):
    if len(data) != length + (length + 6) // 7 or any(x >= 128 for x in data):
        raise ValueError("invalid SLOOP backup chunk")
    result = bytearray()
    for i in range(0, len(data), 8):
        bits = data[i]
        group = data[i+1:i+8]
        if bits >> len(group):
            raise ValueError("extraneous high bits in SLOOP backup chunk")
        result.extend(b | ((bits >> k) & 1) << 7 for k, b in enumerate(group))
    return bytes(result)


def list_objects(exchange):
    reply = exchange(BK_LIST, b"")
    if len(reply) < 2 or reply[0] or len(reply) != 2 + 11 * reply[1]:
        raise ValueError("SLOOP could not list its backup objects")
    items = {}
    for i in range(2, len(reply), 11):
        obj = reply[i]
        if obj in items:
            raise ValueError("duplicate SLOOP backup object")
        items[obj] = (from_u35(reply[i+1:i+6]), from_u35(reply[i+6:i+11]))
    return items


def read_object(exchange, obj, descriptor):
    length, crc = descriptor
    if length > 3840:
        raise ValueError("SLOOP song object is larger than a project")
    data = bytearray()
    for offset in range(0, length, 256):
        n = min(256, length - offset)
        request = bytes([obj]) + u35(offset) + bytes([n & 127, n >> 7])
        reply = exchange(BK_GET, request)
        if reply[:9] != bytes([obj, 0]) + request[1:]:
            raise ValueError(f"SLOOP could not read object {obj} at byte {offset}")
        data.extend(unpack7(reply[9:], n))
    if zlib.crc32(data) != crc:
        raise ValueError(f"Checksum changed while reading SLOOP object {obj}")
    return bytes(data)


def validate_project(data):
    magic = data[:4]
    version = magic[0] - ord("0") if len(magic) == 4 and magic[1:] == b"NUF" else 0
    if len(data) != PROJECT_SIZES.get(version) or struct.unpack_from("<I", data, 4)[0] != len(data):
        raise ValueError("unsupported SLOOP project size or version")
    h = 2166136261
    for b in data[:-4]:
        h = ((h ^ b) * 16777619) & 0xffffffff
    if struct.unpack_from("<I", data, len(data)-4)[0] != h:
        raise ValueError("SLOOP project checksum failed")


def settings_order(settings):
    if settings[:4] != b"3REP" or len(settings) < ORDER_END:
        raise ValueError("unsupported SLOOP arranger layout")
    return settings[ORDER_START:ORDER_END]


def encode(data):
    return base64.b64encode(data).decode("ascii")


def capture_song(exchange, name="Before lesson"):
    """Read the working loop, every occupied section and the arranger. No editor writes."""
    info = exchange(1, b"")
    version = info.partition(b"\0")[0].decode("ascii")
    items = list_objects(exchange)
    if not {0, 1, *SECTIONS}.issubset(items):
        raise ValueError("SLOOP did not report its working loop, settings and four sections")
    order = settings_order(read_object(exchange, 1, items[1]))
    objects = []
    for obj in (0, *SECTIONS):
        data = read_object(exchange, obj, items[obj])
        if obj in SECTIONS and not data:
            continue
        validate_project(data)
        objects.append(dict(id=obj, len=len(data), crc=items[obj][1], data=encode(data)))
    return dict(format="sloop-song", version=1, firmware=version, name=name,
                date=datetime.now(timezone.utc).isoformat(), order=encode(order), objects=objects)


def save_before_lesson(exchange, directory):
    """Publish a complete, editor-readable recovery file before sending a song-changing setup."""
    song = capture_song(exchange)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    with NamedTemporaryFile("w", dir=directory, prefix=f"before-lesson-{stamp}-",
                            suffix=".sloopsong", delete=False, encoding="utf-8") as f:
        try:
            json.dump(song, f)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            Path(f.name).unlink(missing_ok=True)
            raise
    return Path(f.name)


def write_object(exchange, obj, data):
    def put(op, args=b""):
        reply = exchange(BK_PUT, bytes([op, obj]) + args)
        if reply == bytes([op, obj, 3]):
            raise RuntimeError("Stop playback before restoring a song")
        if reply != bytes([op, obj, 0]):
            raise RuntimeError(f"SLOOP refused object {obj} operation {op}: {list(reply)}")
    put(0, u35(len(data)) + u35(zlib.crc32(data)))
    try:
        for offset in range(0, len(data), 256):
            put(1, u35(offset) + pack7(data[offset:offset+256]))
        put(2)
    except Exception:
        # A timeout may mean the device never saw the request. The backup stays reusable.
        try:
            exchange(BK_PUT, bytes([3, obj]))
        except Exception:
            pass
        raise


def restore_song(exchange, song):
    """Restore on an explicit request, as the stock song loader does. Missing sections are empty."""
    if song.get("format") != "sloop-song" or song.get("version") != 1:
        raise ValueError("invalid SLOOP song file")
    order = base64.b64decode(song["order"], validate=True) if song.get("order") else None
    if order is not None:
        if len(order) != ORDER_END - ORDER_START or not 1 <= order[0] <= 16 or order[1] > 1:
            raise ValueError("invalid SLOOP arranger")
        if any(order[i] > 3 or not 1 <= order[i+1] <= 64 for i in range(4, 4 + 2*order[0], 2)):
            raise ValueError("invalid SLOOP arranger entry")
    objects = {}
    for entry in song["objects"]:
        obj = entry["id"]
        data = base64.b64decode(entry["data"], validate=True)
        if obj not in (0, *SECTIONS) or obj in objects or len(data) != entry["len"] or zlib.crc32(data) != entry["crc"]:
            raise ValueError("invalid SLOOP song object or checksum")
        validate_project(data)
        objects[obj] = data
    if 0 not in objects:
        raise ValueError("no working loop in SLOOP song")
    for obj in (*SECTIONS, 0):
        write_object(exchange, obj, objects.get(obj, b""))
    if order is not None:
        items = list_objects(exchange)
        settings = read_object(exchange, 1, items[1])
        if settings_order(settings) != order:
            write_object(exchange, 1, settings[:ORDER_START] + order + settings[ORDER_END:])

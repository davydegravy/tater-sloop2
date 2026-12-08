#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Check pack compatibility and compare native mount validation with transfer preflight."""
import argparse
import ctypes
import hashlib
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'port'), str(ROOT / 'tools')]
from pack_lesson import FIT_WORDS, pack_lesson, validate_fit_behavior
from send_course import send_course
from tater_course2 import HEADER, parse_content
from tater_hello_host import begin_hello
from tater_pack import pack
from tater_sequence import compile_behavior


def native_validator(temp):
    source = '''
#include <string.h>
#define main sequence_regressions
#include "port/experiments/sequence_host.c"
#undef main
#include "player/course.h"
#include "player/course2.h"
int valid(const uint8_t *p, unsigned len, int fit)
{
    return tc_course_ok(p,len) || tc2_course_ok(p,len,fit ? tater_supports_behavior : NULL);
}
'''
    library = Path(temp) / "readers.so"
    subprocess.run(["cc", "-std=c11", "-shared", "-fPIC", "-I", str(ROOT), "-x", "c", "-",
                    "-o", str(library)], input=source, text=True, check=True)
    valid = ctypes.CDLL(str(library)).valid
    valid.argtypes = (ctypes.c_char_p, ctypes.c_uint, ctypes.c_int)
    return valid


def rejected(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError:
        return True
    return False


def no_usb(*_args):
    raise AssertionError("Invalid course reached the instrument")


def verify(temp, target=None):
    native = native_validator(temp)
    hello = ROOT / 'lessons/01-hello.md'
    fixtures = ROOT / 'port/fixtures'
    images = [pack([fixtures / '01-control-check.md'], 'sloop-2.8.5'), pack_lesson([hello]),
              pack_lesson([hello, fixtures / '02-note-dial.md'])]
    old_hashes = ['89395e1c7389440ba88a3623653acfb9386a0fa1388fbb4643ea9bd72d465878',
                  '7732e8f4cf5d4c45b6c287e13f0c3833b562497586d686dfcef567159ac3631b']
    for version, image in enumerate(images, 1):
        assert image[32:36] == f'T2C{version}'.encode()
        _, _, _, _, _, size, _ = HEADER.unpack_from(image)
        assert native(image[32:32+size], size, 1)
        if version <= 2:
            assert hashlib.sha256(image).hexdigest() == old_hashes[version-1]
    for what in ('KNOB 2 says 4', 'KNOB 1 says 0', 'KNOB 1 says 65'):
        assert rejected(compile_behavior, {'Page':'NOTES', 'Until':what}, {}, words=FIT_WORDS)

    image = images[-1]
    for at in (0, 4, 5, 16, 20, 24, 28):
        damaged = bytearray(image)
        damaged[at] ^= 1
        assert rejected(send_course, bytes(damaged), no_usb)
    assert rejected(send_course, image[:31], no_usb)

    # Find the fixture's records from the directory. The source can reflow the scene
    # without changing which condition or drawing operation the test exercises.
    _, _, _, _, _, size, _ = HEADER.unpack_from(image)
    content = image[32:32+size]
    lesson_at = struct.unpack_from('<H', content, 12)[0]
    at = content.index(0, lesson_at+2) + 1
    steps = []
    for _ in range(content[lesson_at+1]):
        length, behavior = struct.unpack_from('<HB', content, at)
        steps.append((at, at+3, at+3+behavior))
        at += length
    page = steps[1][1]
    record, action, scene = steps[3]
    numeric = steps[4][1]
    tests = {
        'older content identity': (3, ord('2')), 'unknown content identity': (3, ord('9')),
        'reserved directory byte': (7, 1), 'invalid first directory offset': (10, 0),
        'truncated record': (record, 1), 'empty behavior': (record+2, 0),
        'invalid page': (page+1, 127), 'invalid button cue': (page+2, 15),
        'invalid control': (action+5, 7), 'invalid target': (numeric+6, 127),
        'missing target in box mask': (action+9, 1), 'invalid piano key': (action+8, 27),
        'empty clip': (scene+1, 0), 'invalid shape': (scene+2, 255),
    }
    fit_only = {'other page': (page+1, 2), 'other encoder': (action+5, 3),
                'unbound track': (action+7, 1), 'unreachable box': (numeric+6, 65)}
    for label, (at, value) in (tests | fit_only).items():
        bad = bytearray(image)
        bad[32+at] = value
        # A valid envelope CRC lets this exercise the inner grammar.
        struct.pack_into('<I', bad, 20, zlib.crc32(bad[32:]))
        body = bytes(bad[32:32+size])
        assert rejected(send_course, bytes(bad), no_usb), label
        assert rejected(begin_hello, no_usb, no_usb, bytes(bad), temp, number=2), label
        assert rejected(parse_content, body, fit_behavior=validate_fit_behavior), label
        assert not native(body, len(body), 1), label
        assert bool(native(body, len(body), 0)) == (label in fit_only), label
        assert rejected(parse_content, body) == (label not in fit_only), label
    if target:
        check_target(*target, images[-1], action)
    print(f"Legacy C1/C2 byte-identical; C3 accepted. Rejected 8 malformed envelopes, "
          f"{len(tests)} malformed records or directories and {len(fit_only)} unsupported fit bindings.")


def check_target(emulator, firmware, output, image, action):
    """COMMIT and reboot both check a well-formed record bound to an unavailable dial."""
    from course_usb_emulator import BEFORE, COMMIT, COURSE, DESTINATION, INSTALLED, IN_PROGRESS
    from course_usb_emulator import SLOTS, guide, require_slots, run_install
    from stock_usb_emulator import SAMPLE_BASES, prepare_neighbor_kit, sample_bytes
    from usb_emulator import run_shot

    flash = prepare_neighbor_kit(emulator, firmware, output / 'neighbors')
    run_install(emulator, firmware, output / 'valid', flash, image[:32], image[32:], BEFORE, True)
    before = {k:sample_bytes(flash,k) for k in (0,2,3)}
    bad = bytearray(image)
    bad[32+action+5] = 3  # A printed KNOB 2, which the NOTES dial does not expose.
    struct.pack_into('<I', bad, 20, zlib.crc32(bad[32:]))
    rejected_install = run_install(emulator, firmware, output / 'invalid', flash,
                                   bad[:32], bad[32:], INSTALLED, False)
    assert rejected_install.replies(COURSE).count(bytes((COMMIT,5))) == 1
    assert before == {k:sample_bytes(flash,k) for k in before}

    # Seed only the missing header into a copy, to test mount independently of COMMIT.
    seeded = output / 'valid-header-unsupported-dial.bin'
    shutil.copyfile(flash, seeded)
    with seeded.open('r+b') as fp:
        fp.seek(SAMPLE_BASES[DESTINATION])
        fp.write(bad[:32])
    digest = hashlib.sha256(seeded.read_bytes()).digest()
    boot = run_shot(emulator, firmware, output / 'boot', duration=2400,
                    usb=[(2150,guide(SLOTS))], flash=seeded)
    require_slots(boot, IN_PROGRESS, 2150)
    assert boot.flash_operations == 0 and hashlib.sha256(seeded.read_bytes()).digest() == digest
    print('Target accepted the valid C3 course. It rejected the unsupported encoder at COMMIT '
          'with status 5, kept the destination header erased and the three neighboring slots intact. '
          'With a matching header seeded, reboot left the course unmounted with zero flash operations.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, nargs=3, metavar=('EMULATOR', 'FIRMWARE', 'NEW_OUTPUT'),
                        help='also exercise COMMIT and reboot on disposable emulator flash')
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        verify(directory, args.target)

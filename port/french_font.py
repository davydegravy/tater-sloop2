# SPDX-License-Identifier: GPL-3.0-only
"""Add French accents to this course's copy of the TPF1 lesson font.

Keep the original advances, key symbols, knob arrows and all letters used by
the firmware menus. Only unused punctuation slots change. SceneFont refuses
the displaced punctuation rather than silently showing the wrong character.
Original bitmap lettering and licence: tools/assets/fonts/ (SIL OFL 1.1).
"""
import struct
import unicodedata

from tater_scene import FONT, SceneFont

# An explicit table keeps wire positions stable across edits to the course.
LETTERS = dict(zip('#$%*;\\`^~_"', 'éèêàâîùçÉÀÇ'))
GLYPH = struct.Struct('<BBbbBxH')
TABLE = 6 + 95 * GLYPH.size


def accented(face, letter):
    base, mark = unicodedata.normalize('NFD', letter)
    w, h, dx, dy, advance, offset = GLYPH.unpack_from(face, 6 + (ord(base)-32)*8)
    bits = face[5]
    maximum = (1 << bits) - 1
    data = face[TABLE+offset:]
    pixels = []
    for bit in range(0, w*h*bits, bits):
        at, shift = divmod(bit, 8)
        pixels.append(((data[at] << 8 | data[at+1]) >> (16-bits-shift)) & maximum)

    # Coverage masks at the two native sizes. Leave one clear row between
    # the stem and accents above it. The cedilla joins the baseline below.
    large = bits == 2
    if base == 'i':
        dot = 7 if large else 4
        pixels = pixels[dot*w:]
        h -= dot
        dy += dot
    if mark == '\u0327':
        rows = ['03200','03320','00231','13330','13200'] if large else ['570','077','671']
    elif mark == '\u0302':
        rows = ['013310','033330','132231','230032','110011'] if large else ['0770','3773','7107']
    else:
        rows = ['000233','001331','013310','133100','220000'] if large else ['00377','03770','57100']
        if mark == '\u0300':
            rows = [row[::-1] for row in rows]
        elif mark != '\u0301':
            raise ValueError(f'unknown accent on {letter}')
    accent = [int(v) for row in rows for v in row.center(w, '0')]
    if mark == '\u0327':
        pixels.extend(accent)
    else:
        dy -= len(rows)+1
        pixels = accent + [0]*w + pixels
    packed = bytearray((len(pixels)*bits + 7)//8)
    for i, value in enumerate(pixels):
        byte, shift = divmod(i*bits, 8)
        pair = value << (16-bits-shift)
        packed[byte] |= pair >> 8
        if shift+bits > 8:
            packed[byte+1] |= pair & 255
    return (w, len(pixels)//w, dx, dy, advance), packed


def french_font():
    original = FONT.read_bytes()
    split = struct.unpack_from('<H', original, 6)[0]
    faces = []
    for face in (original[8:split], original[split:]):
        # Repack both faces so old punctuation pixels take no slot space.
        table = bytearray(face[:TABLE])
        bitmap = bytearray()
        for index in range(95):
            slot = chr(32 + index)
            pos = 6 + index*8
            if slot in LETTERS:
                metrics, pixels = accented(face, LETTERS[slot])
            else:
                *metrics, start = GLYPH.unpack_from(face, pos)
                size = (metrics[0]*metrics[1]*face[5]+7)//8
                pixels = face[TABLE+start:TABLE+start+size]
            GLYPH.pack_into(table, pos, *metrics, len(bitmap))
            bitmap.extend(pixels)
        faces.append(table + bitmap + b'\0')
    header = struct.pack('<4sHH', b'TPF1', 8, 8+len(faces[0]))
    return SceneFont(header + b''.join(faces), [LETTERS.get(chr(i), chr(i)) for i in range(32,127)])

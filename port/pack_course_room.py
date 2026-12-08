# SPDX-License-Identifier: GPL-3.0-only
"""Pack the pinned stock drum kits and DSP tables for boot-time expansion."""

import re
from pathlib import Path

from stock_lz4 import compress

TABLES = ("SINE", "PITCH_OCT", "TANH_Q15", "FM6_EXP2", "TIME_MS_X10", "ENV_EXP",
          "LFO_HZ_X100", "CUTOFF_HZ", "DECAY_K", "FM6_DETUNE", "FM6_FINE")


def byte_array(name, data):
    lines = [f"static const uint8_t {name}[{len(data)}] = {{"]
    for i in range(0, len(data), 16):
        lines.append("    " + ", ".join(f"0x{x:02x}" for x in data[i:i + 16]) + ",")
    return "\n".join([*lines, "};"])


def pack_kits(text):
    array = re.search(r"static const dkit_t DS_KITS\[DS_NKITS\] = \{(.*?)\n\};", text, re.S)
    if not array:
        raise ValueError("missing stock drum kit definition")
    kit_pattern = (r'\s*\{("[^"\\]*"), ("[^"\\]*"), (0x[0-9a-fA-F]+), \{\n'
                   r'(.*?)^    \}\},')
    count = int(re.search(r"#define DS_NKITS (\d+)u", text)[1])
    meta = []
    raw = bytearray()
    for kit in re.finditer(kit_pattern, array[1], re.S | re.M):
        name, style, crush, lanes = kit.groups()
        rows = re.findall(r"^\s*\{([\d, -]+)\},\s*/\*[^*]*\*/\s*$", lanes, re.M)
        if len(rows) != 16:
            raise ValueError(f"{name}: expected 16 stock drum sounds")
        for row in rows:
            fields = [int(value) for value in row.split(",")]
            if len(fields) != 22 or any(v < -128 or v > 255 for v in fields):
                raise ValueError(f"{name}: unexpected drum field layout")
            raw.extend(value & 255 for value in fields)
        meta.append(f"    {{{name}, {style}, {crush}}},")
    if len(meta) != count:
        raise ValueError(f"expected {count} drum kits, found {len(meta)}")
    packed = compress(bytes(raw))
    replacement = "\n".join((
        "#define TATER_PACKED_KITS 1",
        '_Static_assert(DS_LANES == 16 && sizeof(dsnd_t) == 22, "stock kit layout changed");',
        "static dkit_t DS_KITS[DS_NKITS];",
        "static const struct { const char *name, *style; uint8_t crush; }",
        "TATER_KIT_META[DS_NKITS] = {", *meta, "};",
        byte_array("TATER_KIT_SOUNDS", packed),
    ))
    print(f"TATER stock drum kit sounds: {len(raw)} -> {len(packed)} bytes (lossless)")
    return text[:array.start()] + replacement + text[array.end():]


def pack_tables(text):
    for name in TABLES:
        pattern = rf"static const (u?int(?:16|32)_t) {name}\[(\d+)\] = \{{(.*?)\}};"
        array = re.search(pattern, text, re.S)
        if not array:
            raise ValueError(f"missing stock DSP table {name}")
        ctype, count, body = array.groups()
        values = [int(token.strip().removesuffix("u"), 0)
                  for token in body.split(",") if token.strip()]
        if len(values) != int(count):
            raise ValueError(f"{name}: wrong number of values")
        if name == "SINE":
            if len(values) != 1025 or any(
                    values[i] != values[512 - i] or values[i] != -values[512 + i]
                    or values[i] != -values[1024 - i] for i in range(257)):
                raise ValueError("stock sine no longer has exact quarter-wave symmetry")
            values = values[:257]
        # Fourth forward differences of these smooth integer tables fit signed nibbles.
        # Four seeds, successive addition, and these exact residuals recover every bit.
        seeds = []
        for _ in range(4):
            seeds.append(values[0])
            values = [b - a for a, b in zip(values, values[1:])]
        if min(values) < -8 or max(values) > 7:
            raise ValueError(f"{name}: fourth difference outside signed nibble")
        values.extend((0, 0, 0, 0))  # lets the last iterations use the same unpacking loop
        if len(values) % 2:
            values.append(0)
        packed = bytes((lo & 15) | ((hi & 15) << 4)
                       for lo, hi in zip(values[::2], values[1::2]))
        seed_text = ", ".join(f"0x{x & 0xffffffff:08x}u" for x in seeds)
        replacement = "\n".join((
            f"static {ctype} {name}[{count}];",
            f"static const uint32_t TATER_{name}_SEEDS[4] = {{{seed_text}}};",
            byte_array(f"TATER_{name}_DIFF", packed),
        ))
        text = text[:array.start()] + replacement + text[array.end():]
        print(f"TATER stock DSP {name}: {int(count) * (4 if '32' in ctype else 2)}"
              f" -> {len(packed) + 16} bytes (lossless)")
    return text + "\n#define TATER_WHOLE_TABLES(F) " + " ".join(f"F({n})" for n in TABLES if n != "SINE") + "\n"


def pack_course_room(generated):
    destination = Path(generated).parent / "stock-art"
    destination.mkdir(exist_ok=True)
    for filename, pack in (("felucca_drumkits.h", pack_kits), ("felucca_tables.h", pack_tables)):
        (destination / filename).write_text(pack((generated / filename).read_text()))

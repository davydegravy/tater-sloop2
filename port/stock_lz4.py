# SPDX-License-Identifier: GPL-3.0-only
"""A deterministic build-time search for longer stock LZ4 matches. Same boot decoder."""

from collections import defaultdict, deque

import lz4blk


def compress(src):
    """Try older matches and a one-byte lookahead. Keep the smallest valid block."""
    n = len(src)
    choices = [(0, 0)] * n
    history = defaultdict(lambda: deque(maxlen=256))
    for i in range(n - 11):
        key = src[i:i + 4]
        candidates = history[key]
        best = distance = 0
        limit = n - 5 - i  # LZ4 requires five trailing literals
        for j in reversed(candidates):
            if i - j > 65535:
                break
            if best and src[j + best - 1] != src[i + best - 1]:
                continue
            length = 4
            while length < limit and src[j + length] == src[i + length]:
                length += 1
            if length > best:
                best, distance = length, i - j
                if best == limit:
                    break
        choices[i] = best, distance
        candidates.append(i)

    def extension(out, extra):
        if extra >= 0:
            out.extend([255] * (extra // 255))
            out.append(extra % 255)

    def encode(lazy):
        out = bytearray()
        start = i = 0
        while i < n - 11:
            length, distance = choices[i]
            if not length or (lazy and choices[i + 1][0] > length + 1):
                i += 1
                continue
            literals = i - start
            out.append((min(literals, 15) << 4) | min(length - 4, 15))
            extension(out, literals - 15)
            out.extend(src[start:i])
            out.extend(distance.to_bytes(2, "little"))
            extension(out, length - 19)
            start = i = i + length
        literals = n - start
        out.append(min(literals, 15) << 4)
        extension(out, literals - 15)
        out.extend(src[start:])
        return bytes(out)

    result = min((lz4blk.compress(src), encode(False), encode(True)), key=len)
    if lz4blk.decompress(result) != src:
        raise ValueError("lossless LZ4 comparison failed")
    return result

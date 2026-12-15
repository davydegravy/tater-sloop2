# SPDX-License-Identifier: GPL-3.0-only
"""Compile the displays in a full Teachie Beachie step, including its alternate replies."""
import re

from tater_scene import _knob_icons, compile_scene, wrap


DISPLAY_KINDS = {"card", "big", "reply", "strip", "strip top", "strip corner"}


def course_scenes(kind, text, subs, *, font=None):
    """Return scene lists by course field; keep repeated hints in authored order.

    Strip choices live in the behavior. Their names are already framed inline
    in the authored words. Full cards draw a separate footer with the choices.
    """
    kind = kind.lower()
    if kind not in DISPLAY_KINDS:
        if kind in {"setup", "wait", "play", "echo"}:
            return {}
        raise ValueError(f"unknown course display kind {kind!r}")
    fields = dict(subs)

    def words(s):
        s = re.sub(r"\s*\*\([^)]*\)\*", "", s).strip()
        # MASTER is the analog volume knob. It has no encoder event for
        # the player to follow, so its knob icon uses an ordinary outline.
        return _knob_icons(s, fields).replace("[MASTER]", "[MASTER |]").replace("[BLACK]", "[@]")

    left = fields.get("OCT-", "") if kind in {"card", "big"} else ""
    right = fields.get("OCT+", "") if kind in {"card", "big"} else ""
    out = {"TEXT": [compile_scene(kind, words(text), left, right, font=font)]}
    for key, value in subs:
        if key == "Hint":
            out.setdefault("HINT", []).append(compile_scene(kind, words(value), font=font))
        elif key in {"Right", "Wrong"}:
            reply = words(value)
            # The on-device course picks its face using the number of encoded
            # text bytes after newline and black-key substitution.
            wire = re.sub(r"\[BLACK (\d+)\]", r"[@\1]", reply)
            wire = wire.replace(" // ", "\n\n").replace(" / ", "\n")
            if "\n\n" in wire and sum(bool(row) for row in wrap(wire, False, font=font)) <= 4:
                wire = wire.replace("\n\n", "\n\n\n")
            face = "big" if len(wire) < 24 else "card"
            out.setdefault(key.upper() + "TXT", []).append(compile_scene(face, reply, font=font))
    return out

# SPDX-License-Identifier: GPL-3.0-only
"""Run with python3. A serial model of accepted, debounced transitions.

The physical input producer continues classifying events between player ticks.
Sets and lists express the routing rules, not the target's memory layout.
"""

from dataclasses import dataclass
import unittest


@dataclass(frozen=True)
class Press:
    step: int
    captured: bool


class Controls:
    def __init__(self, capacity=16):
        self.capacity = capacity
        self.step = 0
        self.capture = set()
        self.physical = {}  # Controls currently held, including silent keys.
        self.demo_held = set()
        self.stock_edges = []
        self.stock_turns = []
        self.queue = []
        self.overflow = False

    def arm(self, *controls):
        self.step += 1
        self.capture = set(controls)

    def stock_holds(self, key):
        press = self.physical.get(key)
        return key in self.demo_held or (press is not None and not press.captured)

    def publish_change(self, key, previous):
        current = self.stock_holds(key)
        if current != previous:
            self.stock_edges.append((key, "down" if current else "up"))

    def observe(self, step, control, value):
        if self.overflow:
            return
        if len(self.queue) == self.capacity:
            self.overflow = True
            return
        self.queue.append((step, control, value))

    def edge(self, key, down):
        if down == (key in self.physical):
            return  # Repeated level, not a new debounced transition.
        previous = self.stock_holds(key)
        if down:
            press = Press(self.step, key in self.capture)
            self.physical[key] = press
        else:
            press = self.physical.pop(key)
        self.publish_change(key, previous)
        self.observe(press.step, key, "down" if down else "up")

    def demo(self, key, down):
        previous = self.stock_holds(key)
        if down:
            self.demo_held.add(key)
        else:
            self.demo_held.discard(key)
        self.publish_change(key, previous)

    def turn(self, knob, delta):
        if delta:
            self.observe(self.step, knob, delta)
            if knob not in self.capture:
                self.stock_turns.append((knob, delta))

    def drain(self, accept=None):
        if self.overflow:
            self.overflow = False
            self.queue.clear()
            self.arm(*self.capture)
            return "retry", []
        events = []
        for step, key, value in self.queue:
            if step == self.step:
                events.append((key, value))
                if accept is not None:
                    accept(key, value)  # May advance the card during this batch.
        self.queue.clear()
        return "ok", events


class RoutingChecks(unittest.TestCase):
    def test_negative_control_live_policy_can_lose_note_off(self):
        stock_held = set()
        for down, captured_now in ((True, False), (False, True)):
            if not captured_now:
                if down:
                    stock_held.add("key")
                else:
                    stock_held.discard("key")
        self.assertEqual(stock_held, {"key"})  # The naive design leaves the note on.

    def test_captured_answer_held_into_next_step(self):
        r = Controls()
        r.arm("OCT+")
        r.edge("OCT+", True)
        self.assertEqual(r.drain(), ("ok", [("OCT+", "down")]))
        r.arm()
        r.edge("OCT+", False)
        self.assertEqual((r.stock_edges, r.drain()), ([], ("ok", [])))
        r.edge("OCT+", True)
        r.edge("OCT+", False)
        self.assertEqual(r.stock_edges, [("OCT+", "down"), ("OCT+", "up")])

    def test_pass_through_down_before_card_still_releases(self):
        r = Controls()
        r.edge("key", True)
        r.arm("key")
        self.assertTrue(r.stock_holds("key"))
        r.edge("key", False)
        self.assertEqual(r.stock_edges, [("key", "down"), ("key", "up")])
        self.assertEqual(r.drain(), ("ok", []))

    def test_two_taps_between_ticks_and_a_mixed_chord(self):
        r = Controls()
        r.arm("silent")
        for state in (True, False, True):
            r.edge("silent", state)
        r.edge("sounding", True)
        r.edge("silent", False)
        r.edge("sounding", False)
        self.assertEqual(r.drain(), ("ok", [
            ("silent", "down"), ("silent", "up"), ("silent", "down"),
            ("sounding", "down"), ("silent", "up"), ("sounding", "up")]))
        self.assertEqual(r.stock_edges, [("sounding", "down"), ("sounding", "up")])

    def test_demonstration_overlap_and_silent_learner(self):
        for first, last in (("physical", "demo"), ("demo", "physical"),
                            ("physical", "physical"), ("demo", "demo")):
            with self.subTest(first=first, last=last):
                r = Controls()
                edge = {"physical": r.edge, "demo": r.demo}
                other = {"physical": "demo", "demo": "physical"}
                edge[first]("key", True)
                edge[other[first]]("key", True)
                edge[other[last]]("key", False)
                self.assertTrue(r.stock_holds("key"))
                edge[last]("key", False)
                pair = [("key", "down"), ("key", "up")]
                self.assertEqual(r.stock_edges, pair)
                self.assertEqual(r.drain(), ("ok", pair))
        r = Controls()
        r.arm("key")
        r.edge("key", True)
        r.demo("key", True)
        r.demo("key", False)
        self.assertFalse(r.stock_holds("key"))
        self.assertIn("key", r.physical)
        r.edge("key", False)
        self.assertEqual(r.stock_edges, [("key", "down"), ("key", "up")])
        self.assertEqual(r.drain(), ("ok", [("key", "down"), ("key", "up")]))

    def test_stale_taps_and_signed_turns(self):
        r = Controls()
        r.arm("KNOB1")
        r.turn("KNOB1", 1)
        r.edge("PLAY", True)
        r.arm("KNOB1")
        r.edge("PLAY", False)
        r.turn("KNOB1", -1)
        r.turn("KNOB1", 1)
        r.turn("KNOB2", 2)
        self.assertEqual(r.drain(), ("ok", [("KNOB1", -1), ("KNOB1", 1), ("KNOB2", 2)]))
        self.assertEqual(r.stock_turns, [("KNOB2", 2)])
        self.assertEqual(r.stock_edges, [("PLAY", "down"), ("PLAY", "up")])

    def test_advance_discards_old_inputs_during_the_same_drain(self):
        r = Controls()
        r.arm("answer")
        for down in (True, False, True, False):
            r.edge("answer", down)

        def accept(key, value):
            r.arm("answer")

        self.assertEqual(r.drain(accept), ("ok", [("answer", "down")]))
        self.assertEqual(r.stock_edges, [])
        self.assertEqual(r.drain(), ("ok", []))

    def test_overflow_retries_step_without_stuck_keys_or_phantom_success(self):
        r = Controls(capacity=2)
        r.arm("answer")
        r.edge("sounding", True)
        r.edge("answer", True)
        r.turn("KNOB1", 1)
        self.assertEqual(r.drain(), ("retry", []))
        self.assertTrue(r.stock_holds("sounding"))
        self.assertFalse(r.stock_holds("answer"))
        r.edge("sounding", False)
        r.edge("answer", False)
        self.assertEqual(r.drain(), ("ok", []))
        r.edge("answer", True)
        r.edge("answer", False)
        self.assertEqual(r.drain(), ("ok", [("answer", "down"), ("answer", "up")]))
        self.assertEqual(r.stock_edges, [("sounding", "down"), ("sounding", "up")])


if __name__ == "__main__":
    unittest.main(verbosity=2)

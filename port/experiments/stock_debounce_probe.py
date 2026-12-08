# SPDX-License-Identifier: GPL-3.0-only
"""Host-only Stage 4 design probe, runnable with python3 from any directory.

Compile the actual tagged debounce, audio key dispatcher and MIDI remote handlers.
Compare stock traces with a private debounce state and a per-down routing latch.
Replace hardware critical sections and audio side effects with host counters.
"""
from pathlib import Path
import subprocess
import tempfile


repo = Path(__file__).resolve().parents[2] / "firmware"
rev = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
assert rev == "bac9c05ea7627449405aa10e48da21d75b6c8c56"
src = repo / "firmware" / "src"
hal = repo / "firmware" / "hal"


def function(path, signature):
    text = path.read_text()
    start = text.index(signature)
    return text[start:text.index("\n}\n", start) + 2]


stock = function(hal / "fm1_input.h", "static void fm1__key(")
gated = stock.replace("fm1__key(", "gated_key(").replace(
    "(note ? fm1_in.notes : fm1_in.buttons)", "source[note]"
)
anchor = "    *c = 0;\n    if (note) {"
assert gated.count(anchor) == 1
gated = gated.replace(anchor, """    *c = 0;
    source[note] ^= bit;
    if (!on && (capture[note] & bit)) owned[note] |= bit;
    if (owned[note] & bit) {
        observed_down += !on;
        observed_up += on;
        if (on) owned[note] &= ~bit;
        return;
    }
    if (note) {""")
remote = function(src / "ui_input.c", "UI_SMALL static void remote_poll(")
assert remote.count("fm1_in.buttons & b") == 1
remote = remote.replace("fm1_in.buttons & b", "source[0] & b")
remote_cc = function(src / "seq.c", "static void remote_cc(")
keyboard = function(src / "seq.c", "static void keyboard_block(")

declarations = """
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "fm1_input.h"
#define UI_SMALL
enum { NB = 14, G_RMCH = 0, LY_ROLL = 0, NROLL = 1 };
static uint32_t source[2], capture[2], owned[2], observed_down, observed_up;
static volatile uint32_t remote_lbl, remote_up;
static struct { uint32_t g[1]; } song;
static struct { uint32_t config; } usb;
static struct { uint8_t btn[NB]; } panel;
static struct { uint32_t on, key; } roll[NROLL];
static uint32_t ly_bit[1], kb_prev, sounded, stopped;
static void audition_block(void) {}
static uint32_t layer_buttons(void) { return fm1_in.buttons; }
static void roll_end(uint32_t k) { (void)k; }
static void key_down(uint32_t k) { assert(k < 27); sounded++; }
static void key_up(uint32_t k) { assert(k < 27); stopped++; }
static void fm1_irq_on(void) {}
static void fm1_irq_off(void) {}
"""

cases = """
static void reset(void) {
    memset((void *)&fm1_in, 0, sizeof fm1_in);
    memset(source, 0, sizeof source);
    memset(capture, 0, sizeof capture);
    memset(owned, 0, sizeof owned);
    observed_down = observed_up = kb_prev = sounded = stopped = 0;
    remote_lbl = remote_up = fm1_remote_btn = 0;
    for (uint32_t i = 0; i < NB; i++) panel.btn[i] = (uint8_t)((i + 2) % NB);
    song.g[G_RMCH] = usb.config = 1;
}

typedef void (*scan_fn)(uint32_t, uint32_t);
struct snapshot { uint32_t notes, buttons, press, release, notes_press, sounded, stopped; };
static void trace(scan_fn scan, struct snapshot *trace) {
    reset();
    for (unsigned i = 0; i < 44; ++i) {
        scan(17, (i >= 1 && i < 2) || (i >= 4 && i < 15) || (i >= 23 && i < 28));
        scan(1, (i >= 2 && i < 8) || (i >= 12 && i < 17) || (i >= 29 && i < 35));
        keyboard_block();
        trace[i] = (struct snapshot){fm1_in.notes, fm1_in.buttons, fm1_in.pressed,
            fm1_in.released, fm1_in.notes_pressed, sounded, stopped};
        if (i % 5 == 0) fm1_in.pressed = fm1_in.released = fm1_in.notes_pressed = 0;
    }
}

static void sample(uint32_t id, uint32_t down, uint32_t count) {
    while (count--) {
        gated_key(id, down);
        keyboard_block();
    }
}

int main(void) {
    struct snapshot original[44], filtered[44];
    trace(fm1__key, original);
    trace(gated_key, filtered);
    assert(!memcmp(original, filtered, sizeof original));
    assert(!observed_down && !observed_up && sounded == 2 && stopped == 2);
    puts("PASS disabled: stock levels, edge latches and audio dispatch match on all 44 scans");

    reset();
    capture[1] = 1u << 3;
    sample(17, 1, FM1_DEB_PRESS - 1);
    assert(!source[1] && !observed_down);
    sample(17, 1, 1);
    assert(source[1] == capture[1] && owned[1] == capture[1] && observed_down == 1);
    capture[1] = 0;
    sample(17, 1, 12);
    sample(17, 0, FM1_DEB_RELEASE - 1);
    assert(source[1] && owned[1] && !observed_up);
    sample(17, 0, 1);
    assert(!source[1] && !owned[1] && observed_up == 1);
    assert(!fm1_in.notes && !fm1_in.notes_pressed && !sounded && !stopped);
    puts("PASS captured key: silent across every audio dispatch, owned until debounced up after card change");

    reset();
    sample(17, 1, FM1_DEB_PRESS);
    capture[1] = 1u << 3;
    sample(17, 0, FM1_DEB_RELEASE);
    assert(sounded == 1 && stopped == 1 && !observed_up && !owned[1] && !fm1_in.notes);
    puts("PASS previously sounding key receives its own release after a consuming card opens");

    reset();
    uint32_t button = panel.btn[4], bit = 1u << button;
    capture[0] = bit;
    remote_cc(4, 127);
    remote_cc(4, 0);
    remote_poll();
    assert(remote_lbl && remote_up && fm1_remote_btn == bit);
    sample(button, 0, FM1_DEB_PRESS);
    assert(source[0] == bit && !fm1_in.buttons);
    remote_poll();
    assert(!remote_lbl && !remote_up && !fm1_remote_btn);
    capture[0] = 0;
    sample(button, 0, FM1_DEB_RELEASE);
    assert(observed_down == 1 && observed_up == 1 && !owned[0] && !source[0]);
    assert(!fm1_in.pressed && !fm1_in.released);
    puts("PASS REMOTE tap: calibrated button acknowledges down, releases and rearms while consumed");
    return 0;
}
"""

with tempfile.TemporaryDirectory() as folder:
    binary = Path(folder) / "probe"
    unit = "\n".join([declarations, gated, remote_cc, remote, keyboard, cases])
    subprocess.run(["cc", "-std=c11", "-O2", "-Wno-int-to-pointer-cast", "-I", str(hal),
                    "-x", "c", "-", "-o", str(binary)], input=unit, text=True, check=True)
    subprocess.run([str(binary)], check=True)

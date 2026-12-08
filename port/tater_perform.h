/* SPDX-License-Identifier: GPL-3.0-only
 * SLOOP 2 bindings for a packed performance step. The audio interrupt owns
 * synthesized key edges. Physical key edges alone enter the lesson's event ring. */
#ifndef TATER_PERFORM_H
#define TATER_PERFORM_H

static void tater_ed21(uint32_t n);
static const uint8_t *tater_behavior;
#include "tater_dial.h"
static unsigned tater_dial_start = HB_NO_VALUE;
static int tater_dial_frame;

static int tater_scene_dial_fill(unsigned encoder)
{
    if (tater_behavior && (tater_behavior[0] == HB_DIAL || tater_behavior[0] == HB_DIAL_NOTES)
        && tater_behavior[5] == encoder) return tater_dial_frame;
    return tater4_dial_fill(encoder);
}

static void tater_dial_frame_update(const uint8_t *b, hb_observation obs)
{
    int fill = 0;
    if (b[0] != HB_PAGE && obs.page == b[1] && obs.value != HB_NO_VALUE) {
        if (tater_dial_start == HB_NO_VALUE) tater_dial_start = obs.value;
        fill = hb_dial_fill(tater_dial_start, obs.value, b[6]);
    }
    if (tater_dial_frame != fill) {
        tater_dial_frame = fill;
        tater_dirty_bands = 3;
    }
}
static uint32_t tater_perform_start_ms, tater_perform_start_music;
static hb_input tater_perform_input;
static uint8_t tater_waited_bars;

/* These fields are changed by the foreground only while interrupts are off.
 * Each note uses the same keyboard and release logic as a physical note. */
static const uint8_t *tater_demo_next;
static uint32_t tater_demo_deadline;
static unsigned tater_demo_remaining, tater_demo_gate, tater_demo_gap;

/* Once per audio control block. A delayed block skips elapsed edges and
 * presents the key appropriate to the current time. The normal path is one
 * deadline check; no division, rendering, or lesson parsing runs in audio. */
static uint32_t tater_demo_keys(void)
{
    while ((tater_demo_remaining || tater_demo_light) &&
           (int32_t)(fm1_ms - tater_demo_deadline) >= 0) {
        if (tater_demo_light) {
            tater_demo_light = 0;
            tater_demo_deadline += tater_demo_gap;
        } else {
            tater_demo_light = 1u << *tater_demo_next++;
            tater_demo_remaining--;
            tater_demo_deadline += tater_demo_gate;
        }
    }
    return tater_demo_light;
}

/* Called under the same interrupt guard as the view's capture publication. */
static void tater_perform_capture(const uint8_t *b)
{
    unsigned op = hb_kind(b);
    tater_capture = op == HB_NEXT ? 1u << panel.btn[B_OCTUP] : 0;
    tater_capture_keys = b[0] & HB_SILENT ? (1u << 27) - 1u : 0;
    tater_capture_enc = 0;
    tater_point_buttons = op == HB_NEXT ? tater_capture :
        (op == HB_PLAYING || op == HB_STOPPED) ? 1u << panel.btn[B_PLAY] : 0;
    if (op == HB_PAGE && b[2]) tater_point_buttons = 1u << tater_panel_button(b[2]-1u);
    tater_point_keys = 0;
}

static void tater_perform_begin(const uint8_t *b)
{
    tater_behavior = b;
    tater_perform_input = (hb_input){0};
    tater_waited_bars = 0;
    if (hb_external(b)) tater_dial_frame_update(b, tater_dial_read(b));
    uint32_t flags = irq_save();
    tater_perform_start_ms = fm1_ms;
    tater_perform_start_music = tater_music_units;
    tater_demo_light = 0;
    tater_demo_next = b + 5;
    tater_demo_remaining = b[3];
    tater_demo_gate = b[2] * 7u;
    tater_demo_gap = b[2] * 3u;
    tater_demo_deadline = tater_perform_start_ms;
    irq_restore(flags);
}

static void tater_perform_stop(void)
{
    uint32_t flags = irq_save();
    tater_demo_next = 0;
    tater_demo_light = tater_demo_remaining = 0;
    irq_restore(flags);
    tater_behavior = 0;
    tater_dial_start = HB_NO_VALUE;
    tater_dial_frame = 0;
}

static void tater_perform_gap(void)
{
    tater_perform_input = (hb_input){0};
}

static void tater_perform_event(unsigned id, int edge, unsigned event_ms)
{
    hb_event(&tater_perform_input, tater_behavior, id, edge,
             event_ms - tater_perform_start_ms);
}

static unsigned tater_musical_q8(void)
{
    uint32_t units = tater_music_units - tater_perform_start_music;
    unsigned beats = units / BEAT_U;
    if (tater_waited_bars) return 4u * tater_behavior[1] * 256u;
    /* BEAT_U is 2,646,000. Its remainder times 256 fits in 32 bits. */
    return beats * 256u + ((units % BEAT_U) * 256u) / BEAT_U;
}

static int tater_perform_tick(void)
{
    const uint8_t *b = tater_behavior;
    if (hb_external(b)) {
        hb_observation obs = tater_dial_read(b);
        tater_dial_frame_update(b, obs);
        tater_point_keys = b[0] == HB_DIAL_NOTES && obs.page == b[1] && obs.value == b[6] &&
            !(obs.notes & (1u << (b[6]-1))) ? 1u << b[8] : 0;
        return hb_observed_ready(b, obs);
    }
    unsigned elapsed = fm1_ms - tater_perform_start_ms;
    unsigned hint = 0;
    if (elapsed >= hb_duration(b)) {
        if (hb_kind(b) == HB_ECHO && tater_perform_input.echo < b[4])
            hint = 1u << b[5u + b[3] + tater_perform_input.echo];
        else if (hb_kind(b) == HB_ANY) hint = 1u << b[1];
    }
    tater_point_keys = hint;
    unsigned musical = hb_kind(b) == HB_BARS ? tater_musical_q8() : 0;
    int ready = hb_ready(&tater_perform_input, b, elapsed, musical, song.playing);
    if (ready && hb_kind(b) == HB_BARS) tater_waited_bars = 1;
    return ready;
}

static void tater_perform_observe(void)
{
    unsigned elapsed = fm1_ms - tater_perform_start_ms;
    tater_ed21(tater_revision);
    ed_b(song.playing != 0);
    tater_ed21(tater_musical_q8());
    tater_ed21(elapsed < TATER_SEQ_MASK ? elapsed : TATER_SEQ_MASK);
}

/* Pure read for a matching live C3 prompt. The host uses these observations
 * to evaluate the same condition and chooses when to present the next step. */
static void tater_perform_dial_observe(void)
{
    hb_observation obs = tater_dial_read(tater_behavior);
    tater_ed21(tater_revision);
    ed_b(obs.page);
    ed_b(obs.value);
    tater_ed21(obs.notes);
}

#endif

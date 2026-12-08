/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_LIGHTS_H
#define TATER_SLOOP_LIGHTS_H
#include "tater_display.h"

/* SLOOP's led_pos maps the physical buttons and keys onto the scanned matrix.
 * Only the positions in these masks belong to a strip. Clear each position
 * even in the dark interval so a stock pulse or backlight cannot show through. */
static void tater_light_group(uint8_t *bright, uint8_t *dim, uint8_t *back,
                              unsigned id, uint32_t blink, uint32_t steady, int pulse)
{
    for (; blink || steady; id++, blink >>= 1, steady >>= 1) {
        if (!((blink | steady) & 1u)) continue;
        uint8_t pos = led_pos[id];
        if (pos == 255) continue;
        unsigned col = pos >> 3, bit = 1u << (pos & 7u);
        dim[col] &= ~bit;
        back[col] &= ~bit;
        if ((steady & 1u) || pulse) bright[col] |= bit;
        else bright[col] &= ~bit;
    }
}

static void tater_panel_lights(uint8_t *bright, uint8_t *dim, uint8_t *back)
{
    if (!tater_visible) return;
    if (!tater_overlay_top && tater_overlay_end == 240)
        for (unsigned c = 0; c < FM1_NCOL; c++)
            bright[c] = dim[c] = back[c] = 0;
    uint32_t phase = fm1_ms % 500u;
    int pulse = phase < 63u || (phase >= 125u && phase < 188u);
    tater_light_group(bright, dim, back, 0, tater_point_buttons, 0, pulse);
    tater_light_group(bright, dim, back, 14, tater_point_keys, tater_demo_light | (tater4_steady_keys & ~tater_point_keys), pulse);
}
#endif

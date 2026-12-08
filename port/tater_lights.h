/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_LIGHTS_H
#define TATER_SLOOP_LIGHTS_H
#include "tater_display.h"

/* SLOOP has already computed all three masks and the calibrated LED positions. */
static void tater_panel_lights(uint8_t *bright, uint8_t *dim, uint8_t *back)
{
    if (!tater_visible)
        return;
    for (unsigned c = 0; c < FM1_NCOL; c++)
        bright[c] = dim[c] = back[c] = 0;
    for (unsigned key=0;key<27;key++)
        if (tater_demo_light & (1u<<key)) led_put(bright,14+key,1);
    uint32_t phase = fm1_ms % 500u;
    if (phase >= 63u && (phase < 125u || phase >= 188u))
        return;
    for (unsigned id = 0; id < NB; id++)
        if (tater_point_buttons & (1u << id))
            led_put(bright, id, 1);
    for (unsigned key=0;key<27;key++)
        if (tater_point_keys & (1u<<key)) led_put(bright, 14+key, 1);
}
#endif

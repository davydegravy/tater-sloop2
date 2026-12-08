/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_INPUT_H
#define TATER_SLOOP_INPUT_H

#include <stdint.h>

/* Main publishes capture and armed. The scan interrupt accepts the first
 * answer to a visible card. A captured down keeps its matching up. */
static volatile uint32_t tater_capture, tater_armed, tater_answer, tater_owned;

static inline uint32_t tater_source_buttons(uint32_t forwarded)
{
    return forwarded | tater_owned;
}

static inline int tater_take_button(uint32_t bit, uint32_t was_down)
{
    if (was_down) {
        if (!(tater_owned & bit))
            return 0;
        tater_owned &= ~bit;
        return 1;
    }
    if (!(tater_capture & bit))
        return 0;
    tater_owned |= bit;
    if (tater_armed & bit) {
        tater_armed = 0;
        tater_answer = bit;
    }
    return 1;
}

#endif

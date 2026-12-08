/* SPDX-License-Identifier: GPL-3.0-only
 * Pre-positioned glyph runs and shapes for 240 x 240 lesson cards.
 * Counts 1..63 are text, bit 6 selects the large face. Shapes contain
 * four geometry bytes. Control frames reference the same IDs as gestures. */
#ifndef TATER_SCENE_FORMAT_H
#define TATER_SCENE_FORMAT_H
#include <stdint.h>

enum { TC_RECT = 128, TC_FRAME = 129, TC_CONTROL_FRAME = 130 };

static int tater_scene_ok(const uint8_t *p, unsigned size)
{
    if (!size) return 1; /* A step can keep displaying the previous scene. */
    unsigned top = *p++;
    if (top >= 240 || size == 1) return 0;
    const uint8_t *end = p + size - 1;
    while (p != end) {
        unsigned op = *p++;
        if (op < TC_RECT) {
            unsigned n = op & 63;
            if (!n || (unsigned)(end-p) < 2+n || p[0] >= 240 ||
                p[1] < top || p[1] >= 240) return 0;
            p += 2;
            while (n--) {
                if (*p < 32 || *p > 126) return 0;
                ++p;
            }
        } else {
            if (op >= TC_CONTROL_FRAME + 41 || end-p < 4 || !p[2] ||
                !p[3] || p[0]+p[2] > 240 || p[1] < top || p[1]+p[3] > 240)
                return 0;
            p += 4;
        }
    }
    return 1;
}
#endif

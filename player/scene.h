/* SPDX-License-Identifier: GPL-3.0-only
 * Pre-positioned glyph runs and shapes for 240 x 240 lesson cards.
 * Counts 1..63 are text, bit 6 selects the large face. Shapes contain
 * four geometry bytes. Control frames reference the same IDs as gestures. */
#ifndef TATER_SCENE_FORMAT_H
#define TATER_SCENE_FORMAT_H
#include <stdint.h>

enum {
    TC_RECT = 128, TC_FRAME = 129, TC_CONTROL_FRAME = 130,
    TC_DIAL_FRAME = TC_CONTROL_FRAME + 41, TC_TOP_STRIP = 240, TC_CORNER = 241
};

/* Full cards and bottom strips retain their C2 one-byte header. A C3 top
 * strip has marker 240 followed by its exclusive bottom row. A C4 corner
 * has marker 241, width and height; its upper-left pixel is (0, 0). */
static unsigned tc_scene_top(const uint8_t *p)
{
    return p && p[0] < TC_TOP_STRIP ? p[0] : 0;
}
static unsigned tc_scene_end(const uint8_t *p)
{
    if (p && p[0] == TC_CORNER) return p[2];
    return p && p[0] == TC_TOP_STRIP ? p[1] : 240;
}
static unsigned tc_scene_width(const uint8_t *p)
{
    return p && p[0] == TC_CORNER ? p[1] : 240;
}
static unsigned tc_scene_header_size(const uint8_t *p)
{
    if (p[0] == TC_CORNER) return 3;
    return 1 + (p[0] == TC_TOP_STRIP);
}

static int tater_scene_version_ok(const uint8_t *p, unsigned size, unsigned version)
{
    if (!size) return 1; /* A step can keep displaying the previous scene. */
    if (size < 2 || *p > TC_CORNER) return 0;
    const uint8_t *end = p + size;
    if (*p == TC_TOP_STRIP && (version < 3 || size < 3 || !p[1] || p[1] >= 240)) return 0;
    if (*p == TC_CORNER && (version < 4 || size < 4 || !p[1] || p[1] >= 240 ||
                            !p[2] || p[2] >= 240)) return 0;
    unsigned top = tc_scene_top(p), bottom = tc_scene_end(p), width = tc_scene_width(p);
    p += tc_scene_header_size(p);
    while (p != end) {
        unsigned op = *p++;
        if (op < TC_RECT) {
            unsigned n = op & 63;
            if (!n || (unsigned)(end-p) < 2+n || p[0] >= width ||
                p[1] < top || p[1] >= bottom) return 0;
            p += 2;
            while (n--) {
                if (*p < 32 || *p > 126) return 0;
                ++p;
            }
        } else {
            if (op >= TC_DIAL_FRAME + (version >= 3 ? 7 : 0) || end-p < 4 || !p[2] ||
                !p[3] || p[0]+p[2] > width || p[1] < top || p[1]+p[3] > bottom)
                return 0;
            p += 4;
        }
    }
    return 1;
}
static int tater_scene_ok(const uint8_t *p, unsigned size)
{
    return tater_scene_version_ok(p, size, 4);
}
#endif

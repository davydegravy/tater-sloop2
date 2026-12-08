/* SPDX-License-Identifier: GPL-3.0-only
 * Expand the stock generator's immutable LZ4 blocks before the first LCD draw.
 * The unmodified renderers then read exactly their original arrays from RAM. */
#ifndef TATER_STOCK_ART_H
#define TATER_STOCK_ART_H

/* A length nibble of 15 is followed by extension bytes, with 255 meaning
 * another byte follows. Blocks come only from the checked build generator. */
static unsigned tater_lz4_length(const uint8_t **src, unsigned n)
{
    if (n == 15u) {
        unsigned more;
        do {
            more = *(*src)++;
            n += more;
        } while (more == 255u);
    }
    return n;
}

static void tater_unpack_art(uint8_t *out, const uint8_t *src, unsigned size)
{
    const uint8_t *end = src + size;
    while (src < end) {
        unsigned token = *src++;
        unsigned literals = tater_lz4_length(&src, token >> 4);
        while (literals--) *out++ = *src++;
        if (src == end) return;
        unsigned offset = src[0] | ((unsigned)src[1] << 8);
        src += 2;
        unsigned match = 4u + tater_lz4_length(&src, token & 15u);
        const uint8_t *back = out - offset;
        while (match--) *out++ = *back++;
    }
}

#ifdef TATER_PACKED_KITS
#include "course_room.h"
#endif

static void tater_expand_stock_art(void)
{
#ifdef TATER_PACKED_KITS
    tater_expand_stock_sounds();
#endif
    tater_unpack_art(FONT_S_DATA, FONT_S_DATA_LZ4, sizeof FONT_S_DATA_LZ4);
#ifdef TATER_PACKED_ICON_DATA
    tater_unpack_art((uint8_t *)&ICON_DATA, ICON_DATA_LZ4, sizeof ICON_DATA_LZ4);
#endif
#ifdef TATER_PACKED_SLOOP_SPLASH_RLE
    tater_unpack_art(SLOOP_SPLASH_RLE, SLOOP_SPLASH_RLE_LZ4, sizeof SLOOP_SPLASH_RLE_LZ4);
#endif
}
#endif

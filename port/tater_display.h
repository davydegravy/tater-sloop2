/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_DISPLAY_H
#define TATER_SLOOP_DISPLAY_H

/* LCD windows have inclusive bounds. All LCD writes are synchronous with
 * the UI thread, even when DMA is still transferring the last rectangle. */
static unsigned char tater_visible, tater_dirty_bands, tater_cover_page;
/* A strip occupies one edge of the screen. The default is a full card. */
static unsigned char tater_overlay_top, tater_overlay_end = 240, tater_overlay_width = 240;

/* Leave only stock rows outside the overlay. A blit advances its source
 * pointer by the returned number of leading rows times its original width. */
static inline unsigned tater_clip_rows(uint32_t *y, uint32_t *h)
{
    /* A corner leaves stock pixels on its right. Stock draws that band as
     * usual; tater_lcd_rows schedules the small overlay after the stock draw. */
    if (!tater_cover_page || tater_overlay_width < 240) return 0;
    if (tater_overlay_top) { /* bottom strip */
        unsigned room = *y < tater_overlay_top ? tater_overlay_top - *y : 0;
        if (*h > room) *h = room;
        return 0;
    }
    if (*y >= tater_overlay_end) return 0;
    unsigned skip = tater_overlay_end - *y;
    if (skip >= *h) { *h = 0; return 0; }
    *y += skip;
    *h -= skip;
    return skip;
}
static uint32_t tater_point_buttons, tater_point_keys, tater4_steady_keys;

static inline void tater_lcd_rows(unsigned first, unsigned last)
{
    if (tater_visible && first<tater_overlay_end && last>=tater_overlay_top)
        tater_dirty_bands |= (first < 120u) | ((last >= 120u) << 1);
}

#endif

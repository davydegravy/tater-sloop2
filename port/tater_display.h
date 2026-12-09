/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_DISPLAY_H
#define TATER_SLOOP_DISPLAY_H

/* LCD windows have inclusive bounds. All LCD writes are synchronous with
 * the UI thread, even when DMA is still transferring the last rectangle. */
static unsigned char tater_visible, tater_dirty_bands, tater_cover_page;
/* A strip occupies one edge of the screen. The default is a full card. */
static unsigned char tater_overlay_top, tater_overlay_end = 240, tater_overlay_width = 240;
static uint32_t tater_point_buttons, tater_point_keys, tater4_steady_keys;

static inline void tater_lcd_rows(unsigned left, unsigned first, unsigned last)
{
    if (tater_visible && left<tater_overlay_width && first<tater_overlay_end && last>=tater_overlay_top)
        tater_dirty_bands |= (first < 120u) | ((last >= 120u) << 1);
}

#endif

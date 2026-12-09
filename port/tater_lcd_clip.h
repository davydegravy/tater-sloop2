/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_LCD_CLIP_H
#define TATER_SLOOP_LCD_CLIP_H

/* The panel displays each write immediately. Keep stock pixels out of a
 * visible card or strip, even between the stock draw and the overlay draw.
 * All rectangles here use a width and height. Only lcd_window takes inclusive
 * bounds. A null source selects a solid fill. */
static __attribute__((noinline)) void tater_lcd_rect(uint32_t x, uint32_t y,
    uint32_t w, uint32_t h, const uint16_t *pixels, uint16_t color)
{
    if (tater_cover_page && w && h) {
        if (tater_overlay_top) { /* A bottom strip spans the whole screen. */
            if (y >= tater_overlay_top) return;
            if (h > tater_overlay_top-y) h=tater_overlay_top-y;
        } else if (x < tater_overlay_width && y < tater_overlay_end) {
            uint32_t rows=tater_overlay_end-y, cut=tater_overlay_width-x;
            if (rows > h) rows=h;
            if (cut < w) { /* Preserve the portion to the right of a corner. */
                if (pixels) {
                    lcd_window(x+cut, y, x+w-1, y+rows-1);
                    for (uint32_t r=0; r<rows; ++r)
                        lcd_data(pixels+r*w+cut, (w-cut)*2u);
                } else {
                    tater_stock_fill(x+cut, y, w-cut, rows, color);
                }
            }
            if (rows == h) return;
            if (pixels) pixels+=rows*w;
            y+=rows;
            h-=rows;
        }
    }
    if (pixels) tater_stock_blit(x, y, w, h, pixels);
    else tater_stock_fill(x, y, w, h, color);
}

static inline void lcd_fill(uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint16_t c)
{
    tater_lcd_rect(x, y, w, h, 0, c);
}

static inline void lcd_blit(uint32_t x, uint32_t y, uint32_t w, uint32_t h, const uint16_t *p)
{
    tater_lcd_rect(x, y, w, h, p, 0);
}

#endif

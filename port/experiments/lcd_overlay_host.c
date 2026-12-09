/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise production lcd_fill/lcd_blit from the fitted source tree. The mock
 * SPI sink sees every transferred pixel, including writes hidden by a later redraw.
 */
#include "host_lcd.h"

static uint16_t wanted[SIDE][SIDE], src[PIXELS];
static unsigned cases;
#define UI_SMALL
#include "lcd.c"  /* prepared SLOOP + TATER, through its normal hardware interface */

static uint16_t sample(unsigned x, unsigned y, unsigned salt)
{
    return (uint16_t)(1u + x*1237u + y*257u + salt*41u);
}

/* The oracle walks the requested stock rectangle in its original coordinate
 * system. Nonuniform source pixels distinguish wrong pointer offsets and
 * incorrectly advancing a clipped source row by its visible width.
 */
static void exercise(const char *name, rect overlay, int cover, rect r, int blit)
{
    lcd_sync();
    operation = name;
    tater_visible = overlay.w != 0;
    tater_overlay_top = overlay.y;
    tater_overlay_end = overlay.y + overlay.h;
    tater_overlay_width = overlay.w;
    tater_cover_page = cover;
    protected = cover ? overlay : (rect){0};
    unsigned salt = ++cases, previous_windows = windows, visible_pixels = 0;
    tater_dirty_bands = 0;
    uint16_t color = sample(0, 0, salt);
    for (unsigned y = 0; y < r.h; y++) for (unsigned x = 0; x < r.w; x++) {
        unsigned xx = r.x+x, yy = r.y+y;
        uint16_t c = blit ? sample(x, y, salt) : color;
        if (xx < SIDE && yy < SIDE && !inside(protected, xx, yy)) {
            wanted[yy][xx] = c;
            visible_pixels++;
        }
        if (blit) src[y*r.w+x] = (uint16_t)((c << 8) | (c >> 8));
    }
    if (blit) lcd_blit(r.x, r.y, r.w, r.h, src);
    else lcd_fill(r.x, r.y, r.w, r.h, color);
    lcd_sync();
    assert(visible_pixels || windows == previous_windows);
    if (cover) assert(!tater_dirty_bands);  /* A clipped stock window must not trigger a repaint. */
    if (memcmp(display, wanted, sizeof wanted)) {
        for (unsigned y=0; y<SIDE; y++) for (unsigned x=0; x<SIDE; x++)
            if (display[y][x] != wanted[y][x]) {
                fprintf(stderr, "%s: pixel (%u,%u) is %04x, expected %04x\n",
                        name, x, y, display[y][x], wanted[y][x]);
                exit(1);
            }
    }
}

int main(void)
{
    const rect full = {0,0,240,240}, tag = {0,0,130,26};
    const rect areas[] = {
        tag,                /* completely hidden */
        {110,3,45,12},      /* right edge only */
        {6,20,32,35},       /* bottom edge only */
        {122,16,48,40},     /* both edges, nonzero source x/y */
        {0,0,240,40},       /* SONG header launch/update */
        {130,0,110,26}, {0,26,240,16}, {130,26,1,1}, {129,25,2,2},
        {233,220,7,20}, {0,0,0,1}, {1,0,1,0}, full
    };
    const rect overlays[] = {tag, {0,0,1,1}, {0,0,239,239},
                              {0,0,240,58}, {0,182,240,58}, full};
    exercise("stock without tutorial", (rect){0}, 0, full, 1);
    exercise("overlay can paint its own reminder", tag, 0, tag, 1);
    for (unsigned o=0; o<sizeof overlays/sizeof *overlays; o++) {
        for (unsigned i=0; i<sizeof areas/sizeof *areas; i++) {
            exercise("stock fill", overlays[o], 1, areas[i], 0);
            exercise("stock blit", overlays[o], 1, areas[i], 1);
        }
        /* lcd_fill accepts off-panel requests; it clips them to 240x240. */
        exercise("fill crossing panel right edge", overlays[o], 1, (rect){125,4,150,30}, 0);
        exercise("fill crossing panel bottom edge", overlays[o], 1, (rect){7,233,200,20}, 0);
        exercise("fill outside panel", overlays[o], 1, (rect){240,5,9,10}, 0);
    }
    exercise("menu can paint over the former corner", full, 0, full, 1);
    exercise("stock restored after closing", (rect){0}, 0, full, 0);
    printf("%u fill/blit cases passed, %u pixel transfers checked at the LCD bus.\n", cases, writes);
    return 0;
}

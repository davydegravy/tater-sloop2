/* SPDX-License-Identifier: GPL-3.0-only
 * Build with the prepared fit's src/ and hal/ and the generated stock font. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void lcd_sync(void) {}
static void lcd_blit(uint32_t, uint32_t, uint32_t, uint32_t, const uint16_t *);
#define __attribute__(x)
#include "gfx.c"
#undef __attribute__
static uint32_t st_crc32(const void *p, uint32_t n) { (void)p; (void)n; abort(); }

#include "tater_input.h"
#include "tater_display.h"
static uint16_t display[240][240], welcome[240][240];
static unsigned band_blits;
static void lcd_fill(uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint16_t color)
{
    if (tater_cover_page) return;
    tater_lcd_rows(y, y + h - 1);
    for (uint32_t row = y; row < y + h; row++)
        for (uint32_t col = x; col < x + w; col++)
            display[row][col] = color;
}

static void lcd_blit(uint32_t x, uint32_t y, uint32_t w, uint32_t h, const uint16_t *pixels)
{
    if (tater_cover_page) return;
    tater_lcd_rows(y, y + h - 1);
    assert(x + w <= 240 && y + h <= 240);
    for (uint32_t row = 0; row < h; row++)
        for (uint32_t col = 0; col < w; col++)
            display[y + row][x + col] = swap16(*pixels++);
    band_blits++;
}

enum { B_OCTDN, B_OCTUP };
static struct { uint8_t btn[2]; } panel = {{4, 9}}; /* Deliberately remapped. */
static struct { int force; } ui;
#include "tater_sloop.h"

int main(void)
{
    unsigned left = 1u << panel.btn[B_OCTDN], right = 1u << panel.btn[B_OCTUP];
    pal_bg = RGB(32, 64, 96);
    tater_open();
    assert(tater_take_button(right, 0) && !tater_answer); /* Before the first paint. */
    tater_after_draw();
    assert(band_blits == 2 && tater_armed == (left | right));
    assert(tater_take_button(right, 1) && !tater_answer);
    memcpy(welcome, display, sizeof display);
    assert(display[0][0] == TATER_PAPER && display[184][8] == TATER_INK);
    tater_before_draw();
    lcd_fill(0, 10, 240, 180, C_BLACK);
    cv_begin(240, 120, C_BLACK);
    cv_blit(0, 120);
    assert(!memcmp(display, welcome, sizeof display)); /* Even during the stock draw. */
    tater_after_draw();
    assert(band_blits == 2);
    for (unsigned y = 0; y < 180; y++)
        for (unsigned x = 0; x < 8; x++)
            assert(display[y][x] == TATER_PAPER && display[y][239 - x] == TATER_PAPER);
    lcd_fill(15, 73, 20, 4, C_BLACK);
    tater_after_draw();
    assert(band_blits == 3 && !memcmp(display, welcome, sizeof display));
    lcd_fill(15, 119, 20, 2, C_BLACK);
    tater_after_draw();
    assert(band_blits == 5 && !memcmp(display, welcome, sizeof display));
    tater_after_draw();
    assert(band_blits == 5); /* No stock damage since the last repaint. */

    assert(!tater_take_button(left, 1)); /* Forward a pre-card down's release. */
    assert(tater_take_button(right, 0) && tater_answer == right);
    tater_before_draw();
    tater_after_draw();
    assert(tater_view == TATER_NO_COURSE && tater_armed == left);
    assert(display[184][124] == TATER_PAPER && display[184][8] == TATER_INK);
    assert(tater_take_button(right, 1));
    assert(tater_take_button(left, 0));
    tater_before_draw();
    assert(ui.force && tater_view == TATER_CLOSED);
    assert(tater_source_buttons(0) == left && tater_take_button(left, 1));
    assert(!tater_source_buttons(0) && !tater_take_button(left, 0));
    for (unsigned y = 0; y < 240; y++)
        for (unsigned x = 0; x < 240; x++)
            assert(display[y][x] == C_BLACK);
    puts("Start card: two-band paint, damage, early and remapped presses, empty course, themed dismissal passed.");
    return 0;
}

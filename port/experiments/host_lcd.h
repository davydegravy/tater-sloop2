/* SPDX-License-Identifier: GPL-3.0-only
 * Host model of the ST7789 address window and the FM-1's deferred SPI DMA.
 * Include before the fitted lcd.c to exercise its real fill and blit functions.
 */
#ifndef TATER_HOST_LCD_H
#define TATER_HOST_LCD_H
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SIDE = 240, PIXELS = SIDE * SIDE };
typedef struct { unsigned x, y, w, h; } rect;
static uint16_t display[SIDE][SIDE];
static uint8_t snapshot[2 * PIXELS];
static const uint8_t *dma;
static unsigned dma_bytes, command, window_left, window_right, window_top, window_bottom, pixel;
static rect protected;
static const char *operation;
static unsigned windows, card_bands, writes;

static int inside(rect r, unsigned x, unsigned y)
{
    return x >= r.x && x-r.x < r.w && y >= r.y && y-r.y < r.h;
}

static void fm1_lcd_wait(void)
{
    if (!dma) return;
    assert(!memcmp(dma, snapshot, dma_bytes));  /* source must remain stable until sync */
    if (command == 0x2a || command == 0x2b) {
        assert(dma_bytes == 4);
        unsigned a = dma[0]*256u + dma[1], b = dma[2]*256u + dma[3];
        assert(a <= b && b < SIDE);
        if (command == 0x2a) { window_left = a; window_right = b; }
        else { window_top = a; window_bottom = b; }
    } else {
        assert(command == 0x2c && !(dma_bytes & 1u));
        for (unsigned i = 0; i < dma_bytes; i += 2) {
            unsigned x = window_left + pixel % (window_right-window_left+1), y = window_top + pixel / (window_right-window_left+1);
            assert(y <= window_bottom);
            if (inside(protected, x, y)) {
                fprintf(stderr, "%s: stock LCD transfer hit protected pixel (%u,%u)\n", operation, x, y);
                exit(1);
            }
            display[y][x] = dma[i]*256u + dma[i+1];
            pixel++;
        }
        writes++;
    }
    dma = NULL;
}
static void fm1_lcd_send_cmd(uint8_t c)
{
    assert(!dma);
    command = c;
    if (c == 0x2c) {
        pixel = 0;
        windows++;
        if (window_left == 0 && window_right == 239 && (window_top == 0 || window_top == 120) && window_bottom == window_top+119)
            card_bands++;
    }
}
static void fm1_lcd_send_data(const void *ptr, uint32_t n)
{
    assert(!dma && n && n <= sizeof snapshot);
    dma = ptr; dma_bytes = n;
    memcpy(snapshot, ptr, n);
}
static void fm1_delay_ms(uint32_t ms) { (void)ms; }
static void fm1_lcd_hw_init(void) {}
static void fm1_lcd_deselect(void) {}
static void fm1_lcd_baud(unsigned baud) { (void)baud; }
#endif

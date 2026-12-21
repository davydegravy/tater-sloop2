/* SPDX-License-Identifier: GPL-3.0-only
 * Check the prepared driver's actual SPI sequence, including the final clear.
 * Reference values from the V15/V16 settings in isod89/sloop-fm1#269.
 */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static const uint8_t commands[] = {
    0x01,0, 0x11,0, 0x3a,1,0x55, 0x36,1,0, 0x21,0, 0x13,0,
#ifndef TATER_LCD_RESET
    0xb2,5,12,12,12,0,51, 0xb7,1,86, 0xbb,1,24, 0xc0,1,44,
    0xc2,1,1, 0xc3,1,31, 0xc4,1,32, 0xc6,1,15, 0xd0,2,166,161,
    0xe0,14,208,13,20,11,11,7,58,68,80,8,19,19,45,50,
    0xe1,14,208,13,20,11,11,7,58,68,80,8,19,19,45,50,
#endif
    0x2a,4,0,0,0,239, 0x2b,4,0,0,0,239, 0x2c,0, 0x29,0
};
static unsigned pos, bytes, clear, cmd, pending;
static const uint8_t *dma;
static void fm1_lcd_hw_init(void) {}
static void fm1_lcd_deselect(void) {}
static void fm1_lcd_baud(unsigned baud) { assert(baud == 4); }
static void fm1_lcd_wait(void)
{
    if (!dma) return;
    if (cmd == 0x2c) {
        for (unsigned i=0; i<pending; i++) assert(!dma[i]);
        clear += pending;
    } else {
        assert(pending == bytes && pos + bytes <= sizeof commands);
        assert(!memcmp(dma, commands + pos, bytes));
        pos += bytes;
        bytes = 0;
    }
    dma = NULL;
}
static void fm1_lcd_send_cmd(uint8_t c)
{
    assert(!dma && !bytes && pos+2 <= sizeof commands);
    assert(c == commands[pos]);
    if (c == 0x29) assert(clear == 240*240*2);
    cmd = c;
    bytes = commands[pos+1];
    pos += 2;
}
static void fm1_lcd_send_data(const void *src, uint32_t size)
{
    assert(!dma && size && (bytes || cmd == 0x2c));
    dma = src;
    pending = size;
}
#define UI_SMALL
#include "lcd.c"

int main(void)
{
    lcd_init();
    assert(!dma && !bytes && pos == sizeof commands);
    puts("LCD startup commands, data and clear passed.");
    return 0;
}

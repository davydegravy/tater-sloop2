/* SPDX-License-Identifier: GPL-3.0-only
 * Draw the shipping frame and glyph routines into SLOOP's two LCD bands. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void lcd_sync(void) {}
static void lcd_blit(uint32_t x, uint32_t y, uint32_t w, uint32_t h, const uint16_t *pixels) {}
#define __attribute__(x)
#include "gfx.c"
#undef __attribute__
static uint32_t st_crc32(const void *data, uint32_t size) { abort(); }
#include "scene.h"

#define TATER_PAPER RGB(0xff,0xcb,0xa4)
#define TATER_INK   RGB(0x96,0x00,0x00)
static const uint8_t *tater_data;
static struct { uint32_t buttons, notes; } fm1_in;
static uint32_t tater_owned, tater_owned_keys;
static unsigned tater_panel_button(unsigned id) { return id; }
static int scene_encoder = -1, scene_fill;
static int tater_scene_dial_fill(unsigned encoder)
{
    return encoder == (unsigned)scene_encoder ? scene_fill : 0;
}
static unsigned tc_u16(const uint8_t *p) { return p[0] | (unsigned)p[1] << 8; }
#include "tater_font.h"
#include "tater_scene.h"

int main(int argc, char **argv)
{
    assert(argc == 4 || argc == 6);
    uint8_t font[65536+8] = {0}, scene[1024];
    FILE *fp = fopen(argv[1], "rb");
    assert(fp && fread(font+8, 1, sizeof font-8, fp) > 8 && feof(fp));
    fclose(fp);
    memcpy(font, "T2C2", 4);
    if (argc == 6) {
        font[3] = '3';
        scene_encoder = atoi(argv[4]);
        scene_fill = atoi(argv[5]);
        assert(scene_encoder >= 0 && scene_encoder < 7 && abs(scene_fill) <= 255);
    }
    font[4] = 8;
    tater_data = font;
    fp = fopen(argv[2], "rb");
    assert(fp);
    size_t n = fread(scene, 1, sizeof scene, fp);
    assert(feof(fp) && n && tater_scene_ok(scene, n));
    fclose(fp);
    int held = atoi(argv[3]);
    if (held >= 14) fm1_in.notes = 1u << (held-14);
    else if (held >= 0) fm1_in.buttons = 1u << held;
    for (int y=0; y<240; y+=120) {
        cv_begin(240, 120, TATER_PAPER);
        cv_oy = -y;
        tater_scene_draw(scene, n);
        for (unsigned i=0; i<cv_w*cv_h; i++) {
            unsigned c = swap16(cv_px[i]);
            putchar(c & 255);
            putchar(c >> 8);
        }
    }
    return ferror(stdout);
}

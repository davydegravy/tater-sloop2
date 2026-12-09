/* SPDX-License-Identifier: GPL-3.0-only
 * Build with the prepared fit's src/ and hal/ and the generated stock font. */
#include "host_lcd.h"
#define UI_SMALL
#include "lcd.c"
#define __attribute__(x)
#include "gfx.c"
#undef __attribute__
static uint32_t st_crc32(const void *p, uint32_t n) { (void)p; (void)n; abort(); }

#include "tater_input.h"
static uint16_t welcome[SIDE][SIDE];
enum { B_OCTDN, B_OCTUP };
static struct { uint8_t btn[2]; } panel = {{4, 9}}; /* Deliberately remapped. */
static struct { int force; } ui;
#include "tater_sloop.h"

/* The top of a stock blit can be hidden while its lower source rows remain
 * visible on the NOTES page. Check the row offset as well as the coverage. */
static void check_edge_strips(void)
{
    const uint32_t y = 30, h = 10, w = 2;
    const uint16_t sentinel = 0x1234;
    uint16_t pixels[20];
    for (unsigned i=0; i<w*h; ++i) pixels[i] = swap16(100 + i);
    for (unsigned edge=0; edge<2; ++edge) {
        tater_overlay_top = edge ? 35 : 0;
        tater_overlay_end = edge ? 240 : 35;
        tater_cover_page = 0;
        lcd_fill(0, y-1, w, h+2, sentinel);
        tater_cover_page = tater_visible = 1;
        tater_dirty_bands = 0;
        lcd_blit(0,y,w,h,pixels);
        lcd_sync();
        for (unsigned row=0; row<h; ++row)
            for (unsigned col=0; col<w; ++col) {
                int visible = edge ? y+row<35 : y+row>=35;
                assert(display[y+row][col] == (visible ? 100+row*w+col : sentinel));
            }
        assert(display[y-1][0] == sentinel && display[y+h][0] == sentinel);
        lcd_fill(0,y,w,h,C_BLACK);
        lcd_sync();
        for (unsigned row=0; row<h; ++row)
            assert(display[y+row][0] == ((edge ? y+row<35 : y+row>=35) ? C_BLACK : sentinel));
        assert(!tater_dirty_bands);
    }
}

/* Independent text reference and raw RGB565 capture for the source-photo check. */
static void check_text(int y, const felucca_font_t *font, const char *expected)
{
    cv_begin(240,font->h,TATER_PAPER);
    cv_text((240-text_w(font,expected))/2,0,font,expected,TATER_INK);
    for (unsigned row=0; row<font->h; ++row)
        for (unsigned x=0; x<240; ++x)
            assert(display[y+row][x] == swap16(cv_px[240*row+x]));
}

static void capture(const char *name)
{
    FILE *f=fopen(name,"wb");
    assert(f && fwrite(display,sizeof display,1,f)==1 && !fclose(f));
}

int main(int argc, char **argv)
{
    unsigned left = 1u << panel.btn[B_OCTDN], right = 1u << panel.btn[B_OCTUP];
    pal_bg = RGB(32, 64, 96);
    sloop_splash();
    lcd_sync();
    check_text(4,&FONT_L,"Tater");
    check_text(155,&FONT_S,"for Sloop 2.8.5");
    check_text(208,&FONT_S,"based on Felucca");
    if (argc==3) capture(argv[1]);
    memcpy(welcome,display,sizeof display);
    card_bands=0;
    tater_open();
    assert(tater_take_button(right, 0) && !tater_answer); /* Before the first paint. */
    tater_after_draw();
    lcd_sync();
    assert(card_bands == 2 && tater_armed == (left | right));
    assert(tater_take_button(right, 1) && !tater_answer);
    assert(!memcmp(welcome,display,180*sizeof display[0])); /* Same brand before a pack exists. */
    if (argc==3) capture(argv[2]);
    memcpy(welcome, display, sizeof display);
    assert(tater_point_buttons == (left | right));
    assert(display[0][0] == TATER_PAPER && display[188][218] == TATER_INK);
    assert(display[188][24] == TATER_INK && display[216][228] == TATER_PAPER);
    tater_before_draw();
    lcd_fill(0, 10, 240, 180, C_BLACK);
    cv_begin(240, 120, C_BLACK);
    cv_blit(0, 120);
    lcd_sync();
    assert(!memcmp(display, welcome, sizeof display)); /* Even during the stock draw. */
    tater_after_draw();
    lcd_sync();
    assert(card_bands == 2);
    for (unsigned y = 0; y < 180; y++)
        for (unsigned x = 0; x < 8; x++)
            assert(display[y][x] == TATER_PAPER && display[y][239 - x] == TATER_PAPER);
    /* Native input handlers can also write after a frame has finished. */
    unsigned before_input = windows;
    lcd_fill(15, 73, 20, 4, C_BLACK);
    cv_begin(240, 120, C_BLACK);
    cv_blit(0, 0);
    lcd_sync();
    assert(windows == before_input);
    assert(!tater_dirty_bands && !memcmp(display, welcome, sizeof display));
    tater_after_draw();
    lcd_sync();
    assert(card_bands == 2);

    /* Inject an explicit out-of-band write to exercise repaint recovery. */
    tater_cover_page = 0;
    lcd_fill(15, 73, 20, 4, C_BLACK);
    tater_cover_page = tater_visible;
    tater_after_draw();
    lcd_sync();
    assert(card_bands == 3 && !memcmp(display, welcome, sizeof display));
    tater_cover_page = 0;
    lcd_fill(15, 119, 20, 2, C_BLACK);
    tater_cover_page = tater_visible;
    tater_after_draw();
    lcd_sync();
    assert(card_bands == 5 && !memcmp(display, welcome, sizeof display));
    tater_after_draw();
    lcd_sync();
    assert(card_bands == 5); /* No stock damage since the last repaint. */

    assert(!tater_take_button(left, 1)); /* Forward a pre-card down's release. */
    assert(tater_take_button(right, 0) && tater_answer == right);
    tater_before_draw();
    tater_after_draw();
    lcd_sync();
    assert(tater_view == TATER_NO_COURSE && tater_armed == left);
    assert(display[188][218] == TATER_PAPER && display[188][24] == TATER_INK);
    assert(tater_take_button(right, 1));
    assert(tater_take_button(left, 0));
    tater_before_draw();
    lcd_sync();
    assert(ui.force && tater_view == TATER_CLOSED);
    assert(tater_source_buttons(0) == left && tater_take_button(left, 1));
    assert(!tater_source_buttons(0) && !tater_take_button(left, 0));
    for (unsigned y = 0; y < 240; y++)
        for (unsigned x = 0; x < 240; x++)
            assert(display[y][x] == C_BLACK);
    check_edge_strips();
    puts("Start card and clipped edge strips: two-band paint, damage, early and remapped presses, empty course, themed dismissal passed.");
    return 0;
}

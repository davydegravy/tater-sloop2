/* SPDX-License-Identifier: GPL-3.0-only
 * Included after SLOOP's input, display, panel and UI in its single unit. */
#include "tater_start_card.h"

#define TATER_PAPER RGB(0xff, 0xcb, 0xa4)
#define TATER_INK   RGB(0x96, 0x00, 0x00)
static enum tater_start_view tater_view;
static uint8_t tater_arm_after_paint;

UI_SMALL static void tater_center_line(int y, int large, const char *text)
{
    const felucca_font_t *font = large ? &FONT_L : &FONT_S;
    if (y + cv_oy < (int)cv_h && y + cv_oy + font->h > 0)
        cv_text((240 - text_w(font, text)) / 2, y, font, text, TATER_INK);
}

UI_SMALL static void tater_choice(int right, const char *control, const char *label)
{
    int x = right ? 124 : 8;
    if (cv_oy == 0)
        return;
    cv_rect(x, 184, 108, 48, TATER_INK);
    cv_rect(x + 2, 186, 104, 44, TATER_PAPER);
    cv_text(x + (108 - text_w(&FONT_S, control)) / 2, 189, &FONT_S, control, TATER_INK);
    cv_text(x + (108 - text_w(&FONT_S, label)) / 2, 209, &FONT_S, label, TATER_INK);
}

UI_SMALL static void tater_open(void)
{
    uint32_t mask = (1u << panel.btn[B_OCTDN]) | (1u << panel.btn[B_OCTUP]);
#ifdef TATER_COURSE_H
    tater_find_course();
#endif
    tater_capture = mask;
    tater_point_buttons = mask;
    tater_view = TATER_WELCOME;
    tater_visible = tater_arm_after_paint = 1;
    tater_dirty_bands = 3;
}

UI_SMALL static void tater_before_draw(void)
{
    uint32_t answer = tater_answer;
    tater_cover_page = tater_visible; /* While ui_draw runs, the full card covers all page writes. */
    if (!answer)
        return;
    tater_answer = 0; /* The interrupt disarmed the prompt when it posted this choice. */
    if (answer & (1u << panel.btn[B_OCTDN])) {
        tater_capture = 0; /* A held button stays in tater_owned until released. */
        tater_cover_page = tater_visible = 0;
        tater_view = TATER_CLOSED;
        lcd_fill(0, 0, 240, 240, C_BLACK);
        ui.force = 1;
    } else {
        tater_view = TATER_NO_COURSE;
        tater_point_buttons = 1u << panel.btn[B_OCTDN];
        tater_arm_after_paint = 1;
        tater_dirty_bands = 3;
    }
}

UI_SMALL static void tater_after_draw(void)
{
    static const char *const warning[3] = {
        "Save your song in SLOOP's", "editor. Lessons may replace", "your loop and sections A-D."
    };
    uint8_t bands = tater_dirty_bands;
    tater_cover_page = 0; /* Other consumers, including the card itself, may use the LCD. */
    if (!tater_visible || !bands)
        return;
    for (int band = 0; band < 2; band++) {
        if (!(bands & (1u << band)))
            continue;
        cv_begin(240, 120, TATER_PAPER);
        cv_oy = -120 * band;
        tater_start_card(tater_view, "Built on SLOOP 2.8.5", warning);
        cv_oy = 0;
        cv_blit(0, 120 * band);
    }
    tater_dirty_bands = 0; /* Our own LCD windows have just repainted these rows. */
    if (tater_arm_after_paint) {
        lcd_sync();
        tater_arm_after_paint = 0;
        tater_armed = tater_point_buttons;
    }
}

#ifdef TATER_COURSE_H
static void tater_detached(void) { if (tater_visible) tater_dirty_bands=3; }
static void tater_mounted(void) { if (tater_visible) tater_dirty_bands=3; }
static void tater_guide(unsigned op,const uint8_t *a,unsigned n)
{
    (void)a;
    if (op==1 && !n) {
        ed_b(0); ed_b(0); ed_b(0); ed_b(0); ed_b(tater_view);
        for (unsigned i=0;i<6;i++) ed_b(0);
    } else ed_b(1);
}
#endif

/* SPDX-License-Identifier: GPL-3.0-only
 * TATER. The fit supplies the drawing functions and instrument-specific copy. */
#ifndef TATER_START_CARD_H
#define TATER_START_CARD_H

enum tater_start_view { TATER_CLOSED, TATER_WELCOME, TATER_NO_COURSE, TATER_STEP, TATER_DONE, TATER_SETUP_ERROR, TATER_LESSON_SELECT, TATER_OVERVIEW, TATER_LESSON_OPENING, TATER_LAST_LESSON };

static void tater_center_line(int y, int large, const char *text);
static void tater_choice(int right, const char *label);

static void tater_start_card(enum tater_start_view view, const char *title, const char *subtitle)
{
    if (view == TATER_NO_COURSE) {
        tater_center_line(97, 0, "No lessons loaded.");
        tater_choice(0, "Just play");
        return;
    }
    tater_center_line(75, 1, title);
    tater_center_line(117, 0, subtitle);
    tater_choice(0, "Just play");
    tater_choice(1, "Start lesson");
}

#endif

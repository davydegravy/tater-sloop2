/* SPDX-License-Identifier: GPL-3.0-only
 * TATER. The fit supplies the drawing functions and instrument-specific copy. */
#ifndef TATER_START_CARD_H
#define TATER_START_CARD_H

enum tater_start_view { TATER_CLOSED, TATER_WELCOME, TATER_NO_COURSE, TATER_STEP, TATER_DONE, TATER_SETUP_ERROR };

static void tater_center_line(int y, int large, const char *text);
static void tater_choice(int right, const char *control, const char *label);

static void tater_start_card(enum tater_start_view view, const char *instrument,
                             const char *const warning[3])
{
    tater_center_line(8, 1, "TATER");
    tater_center_line(46, 0, instrument);
    tater_center_line(64, 0, "From Teachie Beachie");
    tater_center_line(97, 0, view == TATER_NO_COURSE ? "No lessons loaded." : "Ready for a lesson?");
    for (int line = 0; line < 3; line++)
        tater_center_line(124 + 16 * line, 0, warning[line]);
    tater_choice(0, "[OCT-]", "Just play");
    if (view == TATER_WELCOME)
        tater_choice(1, "[OCT+]", "Start");
}

#endif

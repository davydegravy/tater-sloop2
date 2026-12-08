/* SPDX-License-Identifier: GPL-3.0-only
 * Read SLOOP's live piano-roll column and the same pattern used by step entry.
 * Layer, menu, hold, record and note-sheet views supersede the normal page. */
#ifndef TATER_DIAL_H
#define TATER_DIAL_H
enum { TATER_PAGE_NOTES = 1, TATER_KNOB1 = 2 };

/* Called after the portable grammar has checked each field's size. */
static int tater_supports_behavior(const uint8_t *b)
{
    if (!hb_external(b)) return 1;
    if (b[1] != TATER_PAGE_NOTES) return 0;
    if (b[0] == HB_PAGE) return 1;
    return b[5] == TATER_KNOB1 && b[6] >= 1 && b[6] <= NSTEP &&
           (b[0] != HB_DIAL_NOTES || b[7] == 0); /* The authored bass part. */
}

static hb_observation tater_dial_read(const uint8_t *behavior)
{
    hb_observation observed = {0, HB_NO_VALUE, 0};
    if (!on_notes_page() || ui.menu || ui.sheet || ui.layer != LY_PLAY ||
        ui.hold_kind || rec_wait || ft_on) return observed;
    observed.page = TATER_PAGE_NOTES;
    unsigned op = hb_kind(behavior);
    unsigned track = op == HB_DIAL_NOTES ? behavior[7] : song.sel;
    if (track >= NPART) return observed;
    const track_t *part = &trk[track];
    unsigned length = trk_len(part);
    for (unsigned i = 0; i < 16 && i < length; i++) {
        const step_t *step = &part->step[i];
        if (step_on(step) && !step_pure_cont(step)) observed.notes |= 1u << i;
    }
    /* The first column is ui.cursor + 1. ui.note_k selects which pitch of
     * that box is edited, so a turn within a chord can leave NOTE unchanged. */
    int dial = op == HB_DIAL || op == HB_DIAL_NOTES;
    if (track == song.sel && ui.cursor < length && (!dial || behavior[5] == TATER_KNOB1))
        observed.value = ui.cursor + 1u;
    return observed;
}
#endif

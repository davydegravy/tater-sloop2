/* SPDX-License-Identifier: GPL-3.0-only
 * TPC4 predicates read the same working tracks, saved sections, controls and
 * messages SLOOP uses. The caller validates each record before exposing it here.
 * A fresh step has one latch per clause; none of these reads edits the song. */
#ifndef TATER_COURSE_STATE_H
#define TATER_COURSE_STATE_H
#include "course4_words.h"

static uint16_t tc4_pressed, tc4_twice;
static uint8_t tc4_turned, tc4_played;

/* Borrow the audio engine's punch request only while the panel and MIDI are
 * idle. A real activation of even the same effect transfers ownership. */
static int tc4_demo_punch_start(unsigned fx, uint32_t *owner)
{
    uint32_t flags = irq_save();
    int available = punch.req < 0;
    if (available) {
        *owner = tater_punch_event;
        punch.req = (int8_t)fx;
    }
    irq_restore(flags);
    return available;
}

static void tc4_demo_punch_stop(uint32_t owner)
{
    uint32_t flags = irq_save();
    if (owner == tater_punch_event) punch.req = -1;
    irq_restore(flags);
}

static void tc4_state_begin(void)
{
    tc4_pressed = tc4_twice = tc4_turned = tc4_played = 0;
}

static void tc4_state_event(unsigned id, int edge)
{
    if (id >= 41 && id < 48 && edge) tc4_turned |= 1u << (id - 41);
    else if (edge > 0 && id < 14) {
        tc4_twice |= tc4_pressed & (1u << id);
        tc4_pressed |= 1u << id;
    } else if (edge > 0 && id >= 14 && id < 41 && tc4_played < 255) tc4_played++;
}

/* TPC4 symbolic page -> tagged SLOOP 2.8.5 PAGES index. The second engine
 * page, e.g. FLT on ANALOG, has CUT in column 1. LFO DEST has FLT in column 2.
 * STEPS, KIT and DRUM SOUND are three subpages of the same stock screen.
 * -1 means there is no ordinary parameter page with that meaning. */
static int tc4_page_index(unsigned id)
{
    static const int8_t page[] = {
        37, 38, 14, 15, 17, 0, 1, 5, 38, 19, 36, 2, 12, 32, 4, 20, 18,
        33, 10, 38, 13, 23, 24, 34, 3, 8, 9, 7, 29, 26, 27, 36, 28, 11,
        -1, 35, -1, -1, -1, -1, -1, -1, -1, -1, 30
    };
    return id < sizeof page ? page[id] : -1;
}

static int tc4_page_is(unsigned id)
{
    if (id == 45) return !ui.menu && !ui.hold_kind && ui.layer == LY_SONG;
    if (ui.home || ui.menu || ui.sheet || ui.hold_kind || ui.layer != LY_PLAY || vis_shown())
        return 0;
    if ((rec_wait || ft_on) && !on_song_page()) return id == 34;
    if (tc4_page_index(id) != ui.page) return 0;
    if (on_drum_page()) return song.sel == TRK_DRUM &&
        ((id == 1 && drum_page == 0) || (id == 8 && drum_page == 1) || (id == 19 && drum_page == 2));
    return page_shown(cur_page());
}

/* A box can hold several independent onsets or notes held over from the
 * previous box. A held pitch is never another onset. Stored tracks share the
 * same step format as working tracks, including the drum bitset. */
static unsigned tc4_onsets(const step_t *s)
{
    return step_on(s) && s->n <= 4 ? ((1u << s->n) - 1u) & ~(s->flags / SF_CONT0) : 0;
}

static unsigned tc4_note_mask(unsigned track, unsigned note)
{
    unsigned mask = 0;
    if (track >= NTRK) return 0;
    const track_t *t = &trk[track];
    for (unsigned i = 0; i < 16 && i < trk_len(t); i++) {
        int has = 0;
        if (track == TRK_DRUM) {
            has = note == 255 ? dstep_mask(&t->dstep[i]) != 0 :
                note < DRUM_LANES && dstep_has(&t->dstep[i], note);
        } else {
            const step_t *s = &t->step[i];
            unsigned on = tc4_onsets(s);
            for (unsigned k = 0; on; k++, on >>= 1)
                if ((on & 1u) && (note == 255 || s->note[k] == note)) has = 1;
        }
        if (has) mask |= 1u << i;
    }
    return mask;
}

static int tc4_any_onsets(unsigned track, const step_t *step, unsigned length)
{
    for (unsigned i = 0; i < length; i++)
        if (track == TRK_DRUM ? dstep_mask((const dstep_t *)&step[i]) : tc4_onsets(&step[i])) return 1;
    return 0;
}

static int tc4_saved_notes(unsigned track, unsigned section)
{
    const proj_trk_t *part = &proj_slot[section].t[track];
    return tc4_any_onsets(track, part->step, clamp(part->p[P_SLEN], 1, NSTEP));
}

static unsigned tc4_note_stat(unsigned track, unsigned what)
{
    const track_t *t = &trk[track];
    unsigned result = what == CN_SOFTEST ? 127 : 0;
    for (unsigned i = 0; i < trk_len(t); i++) {
        const step_t *s = &t->step[i];
        unsigned on = track == TRK_DRUM ? dstep_mask(&t->dstep[i]) : tc4_onsets(s);
        for (unsigned k = 0; on; on >>= 1, k++) {
            if (!(on & 1u)) continue;
            unsigned vel = track == TRK_DRUM ? lvl_vel(dstep_lvl(&t->dstep[i], k), 100) :
                lvl_vel((s->lvl >> (2*k)) & 3u, (s->flags & SF_ACCENT) ? 127u : s->vel ? s->vel : 96u);
            switch (what) {
            case CN_NOTES: result++; break;
            case CN_LONGEST: {
                /* Each pitch in a chord can continue independently. */
                unsigned n = track == TRK_DRUM ? 1 : span_len(t, i, &s->note[k], 1);
                if (10*n > result) result = 10*n;
                break;
            }
            case CN_SOFTEST: if (vel < result) result = vel; break;
            case CN_LOUDEST: if (vel > result) result = vel; break;
            case CN_HARD: result += vel > 115; break;
            case CN_SOFT: result += vel < 65; break;
            case CN_FILLS: result += step_fill(t, i) == FC_FILL; break;
            }
        }
    }
    return result;
}

static int tc4_filter_pct(int v)
{
    /* params.c F_FILT: LP and HP have different full-scale endpoints. */
    return v < 0 ? -((-v * 100 + 32) / 64) : (v * 100 + 31) / 63;
}

static int tc4_param_property(unsigned track, unsigned prop)
{
    static const uint8_t params[] = {
        P_LEVEL,P_PAN,P_CHOR,P_DLY,P_REV,P_TFLT,P_SLEN,P_SSWING,P_QUANT,P_SGATE,
        P_SCALE,P_CHORD,P_AMODE,P_ARATE,P_AOCT
    };
    if (prop >= sizeof params) return 0;
    const int16_t *p = trk[track].p;
    int v = p[params[prop]];
    if (track == TRK_DRUM) {
        if (prop == CP_LEVEL) v = song.g[G_DRLVL];
        if (prop == CP_DELAY) v = song.g[G_DRDLY];
        if (prop == CP_REVERB) v = song.g[G_DRREV];
    }
    if (prop == CP_LEVEL) return p[P_MUTE] ? 0 : v * 100 / 127;
    if ((prop >= CP_CHORUS && prop <= CP_REVERB) || prop == CP_GATE) return (v * 100 + 63) / 127;
    return prop == CP_FILTER ? tc4_filter_pct(v) : v;
}

static int tc4_param_value(unsigned track, unsigned prop)
{
    static const uint8_t params[] = {
        P_E0,P_E1,P_E2,P_E3,P_E4,P_E5,P_E6,P_E7,P_ATK,P_DEC,P_SUS,P_REL,
        P_ED_FLT,P_ED_PIT,P_ED_SHP,P_ED_FX,P_LRATE,P_LWAVE,P_LPHASE,P_LFADE,
        P_LD_PIT,P_LD_FLT,P_LD_SHP,P_LD_AMP,P_LSYNC,P_LTRIG,P_LPOL,P_ESYNC,
        P_VOICE,P_GLIDE,P_GLMODE,P_PRIO,P_ALLOC,P_DETUNE,P_FTYPE,P_DIST,
        P_ITYPE,P_IA,P_IB,P_IC,P_IMIX,P_SLCR
    };
    return prop < sizeof params ? trk[track].p[params[prop]] : 0;
}

UI_SMALL static int tc4_numeric(const uint8_t *c)
{
    unsigned what = c[1], track = c[2];
    if (track >= NTRK) return 0;
    switch (what) {
    case CN_TEMPO: return song.g[G_BPM];
    case CN_SWING: return song.g[G_SWING];
    case CN_MFILT: return tc4_filter_pct(song.g[G_FILT]);
    case CN_DUST: case CN_DUCK: return (song.g[what == CN_DUST ? G_DUST : G_DUCK]*100 + 63)/127;
    case CN_TRK: return tc4_param_property(track, c[3]);
    case CN_VALUE: return tc4_param_value(track, c[3]);
    case CN_LINES: return arrangement.count;
    case CN_RECORDED: return tater_recorded_take & 255u;
    case CN_PLAYED: return tc4_played;
    case CN_TRACKS: {
        unsigned found = 0;
        /* Which parts play in the learner's working loop. The lesson can
         * supply other whole-song sections without populating that loop. */
        for (unsigned t = 0; t < NTRK; t++) found += tc4_any_onsets(t,trk[t].step,trk_len(&trk[t]));
        return found;
    }
    case CN_PATTERNS: {
        unsigned found = 0, ready = arrangement_ready();
        for (unsigned s = 0; s < ARR_SCENES; s++) {
            if (!(ready & (1u << s))) continue;
            for (unsigned t = 0; t < NTRK; t++) {
                if (tc4_saved_notes(t,s)) { found++; break; }
            }
        }
        return found;
    }
    default: return tc4_note_stat(track,what);
    }
}

/* A user slot, a different engine's preset of the same number, and a drum kit
 * are distinct sound choices. */
static int tc4_sound(unsigned t)
{
    return t == TRK_DRUM ? (int)drum_kit() :
        (int)trk[t].eng_req << 16 | (int)trk[t].user << 8 | trk[t].preset;
}

static int tc4_state_latch(const uint8_t *c)
{
    if (c[0] == CC_ECHO_THROW) return (int)tater_echo_throws;
    if (c[0] == CC_PUNCHON || c[0] == CC_PUNCH_FX) return (int)tater_punch_event;
    if (c[0] == CC_NUM && c[1] == CN_RECORDED) return (int)tater_recorded_take;
    if (c[0] == CC_NUM && c[4] == CM_CHANGED) return tc4_numeric(c);
    if (c[0] == CC_SOUNDCHG) return tc4_sound(c[1]);
    if (c[0] == CC_SAYS || c[0] == CC_SAYSONLY || c[0] == CC_SECTION_SAVED) return tater_toast_epoch;
    return 0;
}

static int tc4_message(const char *text, int exact)
{
    if (exact) return str_eq(ui.msg,text);
    unsigned n = str_len(text);
    for (const char *at = ui.msg; *at; at++) {
        unsigned i = 0;
        while (i < n && at[i] == text[i]) i++;
        if (i == n) return 1;
    }
    return 0;
}

/* The native NOTES page displays position and length numerically. LEN is
 * blank on a rest. A layer or the note sheet changes the dial's role. */
static int tc4_dial_value(unsigned encoder)
{
    if (!tc4_page_is(23) || song.sel == TRK_DRUM || ui.cursor >= trk_len(TSEL)) return -1;
    if (encoder == 2) return ui.cursor + 1u;
    if (encoder == 4 && step_on(&TSEL->step[ui.cursor])) return (int)note_span(TSEL,ui.cursor);
    return -1;
}

UI_SMALL static int tc4_test_condition(const uint8_t *c, int *latch)
{
    switch (c[0]) {
    case CC_PLAYING: return song.playing != 0;
    case CC_STOPPED: return !song.playing;
    case CC_RECORDING: return song.rec != 0 || ft_on;
    case CC_NOTREC: return !song.rec && !ft_on && !rec_wait && !ci_on;
    case CC_ARMED: return rec_wait || ci_on;
    case CC_SONGPLAY: return arrangement_clock.running;
    case CC_SONGREC: return srec == 2;
    case CC_FILLON: return fill_held || fill_bar_on;
    case CC_ECHO_THROW: return (uint32_t)*latch != tater_echo_throws;
    case CC_PUNCHON: case CC_PUNCH_FX: {
        unsigned fired = tater_punch_event;
        return (unsigned)*latch != fired && (c[0] == CC_PUNCHON || c[1] == (fired & 255u));
    }
    case CC_NOMUTE:
        for (unsigned t = 0; t < NTRK; t++) if (trk[t].p[P_MUTE]) return 0;
        return 1;
    case CC_NOSOLO: return !song.solo;
    case CC_TRACKIS: return song.sel == c[1];
    case CC_PAGEIS: return tc4_page_is(c[1]);
    case CC_MUTED: return (trk[c[1]].p[P_MUTE] != 0) == c[2];
    case CC_SOLOED: return ((song.solo >> c[1]) & 1u) == c[2];
    case CC_HAS: case CC_HASNO: {
        unsigned want = c[3] | (unsigned)c[4] << 8;
        unsigned have = tc4_note_mask(c[1], c[2]) & want;
        return c[0] == CC_HAS ? have == want : !have;
    }
    case CC_EMPTY: return !tc4_any_onsets(c[1], trk[c[1]].step, trk_len(&trk[c[1]]));
    case CC_NUM: {
        if (c[1] == CN_RECORDED && (unsigned)*latch == tater_recorded_take) return 0;
        int v = tc4_numeric(c), target = (int16_t)(c[5] | (unsigned)c[6] << 8);
        switch (c[4]) {
        case CM_ABOVE: return v > target;
        case CM_BELOW: return v < target;
        case CM_IS: return v == target;
        case CM_IS_NOT: return v != target;
        case CM_AT_LEAST: return v >= target;
        case CM_AT_MOST: return v <= target;
        case CM_CHANGED: return v != *latch;
        default: return 0;
        }
    }
    case CC_SOUNDCHG: return tc4_sound(c[1]) != *latch;
    case CC_SOUNDIS: {
        char name[24];
        if (c[1] == TRK_DRUM) str_cpy(name,DRUM_KIT_NAMES[drum_kit()],sizeof name);
        else trk_short_name(c[1],name);
        return str_eq(name,(const char *)c+3) != c[2];
    }
    case CC_INSERT: return (trk[c[1]].p[P_ITYPE] == c[2]) != c[3];
    case CC_ONPAT: {
        int section = arrangement_clock.running ? arrangement.entry[arrangement_clock.index].scene : live_sec;
        return section == c[2] && (live_req < 0 || live_req == c[2]);
    }
    case CC_PATHAS: return (project_used(c[2]) && tc4_saved_notes(c[1],c[2])) == c[3];
    case CC_SAYS: case CC_SAYSONLY: case CC_SECTION_SAVED:
        if (*latch >= 0 && *latch != tater_toast_epoch) {
            int matched = c[0] == CC_SECTION_SAVED ?
                !memcmp(ui.msg,"SAVED ",6) && ui.msg[6] >= 'A' && ui.msg[6] <= 'D' && !ui.msg[7] :
                tc4_message((const char *)c+1,c[0] == CC_SAYSONLY);
            if (matched) *latch = -1;
        }
        return *latch < 0;
    case CC_PRESSED: return (tc4_pressed >> c[1]) & 1u;
    case CC_TWICE: return (tc4_twice >> c[1]) & 1u;
    case CC_TURNED: return (tc4_turned >> c[1]) & 1u;
    case CC_LINEPAT: return c[1] < arrangement.count && arrangement.entry[c[1]].scene == c[2];
    case CC_LINEBARS: return c[1] < arrangement.count && arrangement.entry[c[1]].bars == c[2];
    case CC_PICKED: return drum_lane == c[1];
    case CC_DIAL: return tc4_dial_value(c[1]) == c[2];
    case CC_LAYER:
        /* Stored button IDs start at OCT-, OCT+, FX, SEL, ... (calibration
         * only changes matrix wiring). A held layer alone is never locked. */
        return (ly_lock != LY_PLAY && LAYER_BTN[ly_lock] == (c[1]+12u) % NB) == c[2];
    case CC_LIVE_SECTION: return live_sec == c[1] && (live_req < 0 || live_req == c[1]);
    case CC_CHAIN:
        if (chain_n != c[1]) return 0;
        for (unsigned i = 0; i < c[1]; i++) if (chain_sec[i] != c[2+i]) return 0;
        return 1;
    case CC_FAVORITE: return song.sel == c[1] && song.sel != TRK_DRUM && fav_has(fav_key());
    case CC_ENTRY: return tc4_page_is(10) && song_cursor == c[1];
    case CC_SONGMODE: return arrangement_enabled == c[1];
    case CC_DRUMLEVEL: {
        unsigned boxes = c[3] | (unsigned)c[4] << 8;
        for (unsigned i = 0; boxes; boxes >>= 1, i++) {
            const dstep_t *s = &TDRUM->dstep[i];
            if ((boxes & 1u) && (i >= trk_len(TDRUM) || !dstep_has(s,c[1]) || dstep_lvl(s,c[1]) != c[2]))
                return 0;
        }
        return 1;
    }
    default: return 0;
    }
}
#endif

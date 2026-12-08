/* SPDX-License-Identifier: GPL-3.0-only
 * Action bytes: kind (bit 7 captures piano keys), argument, note interval in
 * tens of milliseconds, demonstration length, echo length, then both key lists. */
#ifndef TATER_SEQUENCE_H
#define TATER_SEQUENCE_H
#include <stdint.h>

enum {
    HB_AUTO, HB_NEXT, HB_ECHO, HB_PLAYING, HB_STOPPED,
    HB_BARS, HB_DELAY, HB_ANY, HB_SETUP, HB_SILENT = 128
};
typedef struct { uint8_t echo, down, hit; } hb_input;

static unsigned hb_kind(const uint8_t *b) { return b[0] & 127u; }

static int hb_valid(const uint8_t *b, unsigned n)
{
    if (n < 5 || n != 5u + b[3] + b[4] || (!!b[2] != !!b[3])) return 0;
    unsigned op = hb_kind(b);
    if (op > HB_SETUP || (op == HB_ECHO) != !!b[4]) return 0;
    if ((op == HB_BARS || op == HB_DELAY) ? !b[1] :
        op == HB_ANY ? b[1] >= 27 : b[1] != 0) return 0;
    for (unsigned i = 5; i < n; i++) if (b[i] >= 27) return 0;
    return 1;
}

static unsigned hb_duration(const uint8_t *b)
{
    return 10u * b[2] * b[3];
}

/* Echoes advance on the correct down edge. An incorrect key leaves the
 * next expected key lit. A choice requires a new down and its own release. */
static void hb_event(hb_input *in, const uint8_t *b, unsigned id,
                     int edge, unsigned elapsed_ms)
{
    if (elapsed_ms < hb_duration(b)) return;
    switch (hb_kind(b)) {
    case HB_NEXT:
        if (id == 1) {
            if (edge < 0 && in->down) in->hit = 1;
            in->down = edge > 0;
        }
        break;
    case HB_ECHO:
        if (edge > 0 && in->echo < b[4] && id == 14u + b[5u + b[3] + in->echo])
            in->echo++;
        break;
    case HB_ANY:
        if (edge > 0 && id >= 14 && id < 41) in->hit = 1;
        break;
    }
}

static int hb_ready(const hb_input *in, const uint8_t *b, unsigned elapsed_ms,
                    unsigned musical_q8, int playing)
{
    if (elapsed_ms < hb_duration(b)) return 0;
    switch (hb_kind(b)) {
    case HB_NEXT: case HB_ANY: return in->hit;
    case HB_ECHO:    return in->echo == b[4];
    case HB_PLAYING: return playing;
    case HB_STOPPED: return !playing;
    case HB_BARS:    return musical_q8 >= b[1] * 4u * 256u;
    case HB_DELAY:   return elapsed_ms - hb_duration(b) >= b[1] * 100u;
    default:         return 1;
    }
}
#endif

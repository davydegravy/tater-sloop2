/* SPDX-License-Identifier: GPL-3.0-only
 * Action bytes: kind (bit 7 captures piano keys), argument, note interval in
 * tens of milliseconds, demonstration length, echo length, then both key lists. */
#ifndef TATER_SEQUENCE_H
#define TATER_SEQUENCE_H
#include <stdint.h>

enum {
    HB_AUTO, HB_NEXT, HB_ECHO, HB_PLAYING, HB_STOPPED,
    HB_BARS, HB_DELAY, HB_ANY, HB_SETUP, HB_PAGE, HB_DIAL, HB_DIAL_NOTES,
    HB_SILENT = 128, HB_NO_VALUE = 127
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

/* C3 adds a fit page, a physical encoder, its target reading, and for a
 * note-writing step a track, suggested piano key and required note boxes.
 * Earlier formats keep their original validator and meaning of SETUP. */
static int hb_valid3(const uint8_t *b, unsigned n)
{
    if (n < 5) return 0;
    if (b[0] == HB_SETUP && b[1] == 1)
        return n == 5 && !b[2] && !b[3] && !b[4];
    if (b[0] < HB_PAGE || b[0] > HB_DIAL_NOTES) return hb_valid(b,n);
    if (!b[1] || b[1] >= HB_NO_VALUE || b[3] || b[4]) return 0;
    if (b[0] == HB_PAGE) return n == 5 && b[2] <= 14;
    if (n < 7 || b[2] || b[5] >= 7 || b[6] >= HB_NO_VALUE) return 0;
    if (b[0] == HB_DIAL) return n == 7;
    if (n != 11 || b[7] >= 127 || b[8] >= 27 || !b[6] || b[6] > 16) return 0;
    return ((b[9] | (unsigned)b[10]<<8) >> (b[6]-1)) & 1u;
}

typedef struct { unsigned page, value, notes; } hb_observation;

static int hb_external(const uint8_t *b)
{
    return hb_kind(b) >= HB_PAGE;
}

static unsigned hb_required_notes(const uint8_t *b)
{
    return b[9] | (unsigned)b[10]<<8;
}

static int hb_observed_ready(const uint8_t *b, hb_observation obs)
{
    if (obs.page != b[1]) return 0;
    if (b[0] == HB_PAGE) return 1;
    if (obs.value == HB_NO_VALUE) return 0;
    if (b[0] == HB_DIAL) return obs.value == b[6];
    /* Releasing a key can already have moved the cursor to the next box.
     * The written note survives the cursor movement. */
    unsigned required = hb_required_notes(b);
    return (obs.notes & required) == required;
}

/* The sign is the side of the frame that fills: positive from the left,
 * negative from the right. Only equality may fill the last pixel. */
static int hb_dial_fill(unsigned start, unsigned now, unsigned target)
{
    if (start == HB_NO_VALUE || now == HB_NO_VALUE) return 0;
    unsigned span = start > target ? start-target : target-start;
    unsigned left = now > target ? now-target : target-now;
    unsigned fill = !left ? 255 : left >= span ? 0 : 255u*(span-left)/span;
    return now > target || (now == target && start > target) ? -(int)fill : (int)fill;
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

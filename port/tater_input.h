/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_SLOOP_INPUT_H
#define TATER_SLOOP_INPUT_H

#include <stdint.h>

/* Main publishes capture and armed. The scan interrupt accepts the first
 * answer to a visible card. A captured down keeps its matching up. */
static volatile uint32_t tater_capture, tater_armed, tater_answer, tater_owned;

static inline uint32_t tater_source_buttons(uint32_t forwarded)
{
    return forwarded | tater_owned;
}

static inline int tater_take_button(uint32_t bit, uint32_t was_down)
{
    if (was_down) {
        if (!(tater_owned & bit))
            return 0;
        tater_owned &= ~bit;
        return 1;
    }
    if (!(tater_capture & bit))
        return 0;
    tater_owned |= bit;
    if (tater_armed & bit) {
        tater_armed = 0;
        tater_answer = bit;
    }
    return 1;
}


/* The interrupt writes one small event at a time. Foreground readers copy
 * events under a short interrupt guard and interpret them after the guard. */
#define TATER_SEQ_MASK 0x1fffffu
#define TATER_HISTORY 16u
typedef struct { uint32_t revision, ms; uint8_t id; int8_t change; } tater_event;
static volatile uint32_t fm1_ms, tater_music_units, tater_demo_light, tater_arrangement_ends, tater_song_origin;
static uint32_t tater_demo_keys(void);
static volatile tater_event tater_events[TATER_HISTORY];
static volatile uint32_t tater_seq, tater_revision;
static volatile uint8_t tater_listening;
static volatile uint32_t tater_capture_keys, tater_owned_keys, tater_capture_enc;
static uint32_t tater_press_rev[41];
static uint8_t tater_button_id[14], tater_encoder_id[7];
static int8_t tater_encoder_dir[7];

static void tater_record_event(uint32_t revision,unsigned id,int change)
{
    uint32_t seq=(tater_seq+1u)&TATER_SEQ_MASK;
    volatile tater_event *e=&tater_events[seq%TATER_HISTORY];
    e->revision=revision; e->ms=fm1_ms; e->id=(uint8_t)id; e->change=(int8_t)change;
    tater_seq=seq;
}
static inline int tater_input_edge(unsigned raw,uint32_t bit,unsigned was_down)
{
    if (tater_listening) {
        unsigned id=raw<14?tater_button_id[raw]:raw;
        if (!was_down) tater_press_rev[raw]=tater_revision;
        tater_record_event(was_down?tater_press_rev[raw]:tater_revision,id,was_down?-1:1);
    } else if (!was_down) {
        tater_press_rev[raw]=0;
    }
    if (raw<14) return tater_take_button(bit,was_down);
    if (!was_down && (tater_capture_keys&bit)) tater_owned_keys|=bit;
    if (!(tater_owned_keys&bit)) return 0;
    if (was_down) tater_owned_keys&=~bit;
    return 1;
}
static inline int tater_input_turn(unsigned raw,int steps)
{
    if (steps && tater_listening)
        tater_record_event(tater_revision,41u+tater_encoder_id[raw],steps*tater_encoder_dir[raw]);
    return (tater_capture_enc&(1u<<raw))?0:steps;
}
#endif

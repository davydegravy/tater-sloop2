/* SPDX-License-Identifier: GPL-3.0-only
 * Native regression test for the firmware's timing and input boundaries. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include "../../player/sequence.h"

enum { B_OCTUP, B_PLAY, BEAT_U = 44100 * 60, TATER_SEQ_MASK = (1u << 21) - 1 };
static const struct { unsigned btn[2]; } panel = {{1, 12}};
static struct { unsigned playing, sel; } song;
enum { LY_PLAY, LY_FX, NPART=3, NSTEP=64 };
static struct { unsigned menu, sheet, layer, hold_kind, cursor, note_k; } ui;
static unsigned rec_wait, ft_on, notes_page;
typedef struct { unsigned note, n, continued; } step_t;
typedef struct { step_t step[64]; unsigned length; } track_t;
static track_t trk[NPART];
static int on_notes_page(void) { return notes_page; }
static unsigned trk_len(const track_t *t) { return t->length; }
static unsigned step_on(const step_t *s) { return s->note && s->n; }
static int step_pure_cont(const step_t *s) { return step_on(s) && s->continued == (1u<<s->n)-1; }
static unsigned tater_panel_button(unsigned i) { return i; }
static uint32_t tater_capture, tater_capture_keys, tater_capture_enc;
static uint32_t tater_demo_light, tater_revision;
enum { FM1_NCOL = 12, LIGHTS_HIGH = 3 };
static uint8_t led_pos[41];
static uint32_t fm1_ms, tater_music_units;
static uint8_t response[16];
static unsigned used;
static unsigned irq_save(void) { return 0; }
static void irq_restore(unsigned f) { (void)f; }
static void ed_b(uint32_t n) { assert(used < sizeof response); response[used++] = n & 127; }
static void tater_ed21(uint32_t n) { ed_b(n); ed_b(n >> 7); ed_b(n >> 14); }

#include "../tater_lights.h"
/* This fixture exercises the legacy C2/C3 performer. */
static int tater4_dial_fill(unsigned encoder) { (void)encoder; return 0; }
#include "../tater_perform.h"

static void demo_and_echo(void)
{
    const uint8_t phrase[] = {HB_ECHO, 0, 7, 3, 3, 16, 19, 23, 16, 19, 23};
    const uint32_t t0 = UINT32_MAX - 100;
    assert(hb_valid(phrase,sizeof phrase));
    tater_perform_stop();
    fm1_ms = t0;
    tater_perform_begin(phrase);
    for (unsigned dt = 0; dt < 210; dt++) {
        fm1_ms = t0 + dt;
        uint32_t want = dt % 70 < 49 ? 1u << phrase[5 + dt / 70] : 0;
        assert(tater_demo_keys() == want);
    }
    tater_perform_event(14+16,1,t0+209);
    fm1_ms = t0 + 210;
    assert(tater_demo_keys() == 0 && !tater_perform_tick() && tater_point_keys == (1u<<16));
    tater_perform_event(14+16,-1,t0+210);
    tater_perform_event(14+23,1,t0+210);
    assert(!tater_perform_tick() && tater_point_keys == (1u<<16));
    tater_perform_event(14+16,1,t0+210);
    assert(!tater_perform_tick() && tater_point_keys == (1u<<19));
    tater_perform_event(14+19,1,t0+230);
    tater_perform_gap();
    assert(!tater_perform_tick() && tater_point_keys == (1u<<16));
    for (unsigned i=0;i<3;i++) tater_perform_event(14+phrase[8+i],1,t0+240+i);
    assert(tater_perform_tick());

    tater_perform_begin(phrase);
    assert(tater_demo_keys() == (1u<<16));
    tater_perform_stop();
    assert(tater_demo_keys() == 0);
}

static void four_bars(void)
{
    const uint8_t bars[] = {HB_BARS,4,0,0,0};
    uint32_t start = UINT32_MAX - 3000;
    tater_music_units = start;
    tater_perform_begin(bars);
    song.playing = 0;
    fm1_ms += 10000;
    assert(!tater_perform_tick());
    song.playing = 1;
    tater_music_units = start + (uint32_t)(16 * BEAT_U - 1);
    assert(!tater_perform_tick() && tater_musical_q8() == 4095);
    tater_music_units++;
    assert(tater_perform_tick() && tater_musical_q8() == 4096);
    /* An abandoned computer-led lesson remains ready after the raw counter
     * turns over a second time. Repeated prompts only query the elapsed time. */
    tater_music_units = start + 1;
    tater_revision = 9; used = 0;
    tater_perform_observe();
    assert(used == 10 && response[0] == 9 && response[3] == 1);
    assert((response[4] | response[5]<<7 | response[6]<<14) == 4096);
}

static void choices_and_silence(void)
{
    const uint8_t next[] = {HB_NEXT,0,0,0,0}, silence[] = {HB_ANY|HB_SILENT,11,0,0,0};
    tater_perform_capture(next); tater_perform_begin(next);
    assert(tater_capture == (1u<<1) && !tater_capture_keys);
    tater_perform_event(1,-1,fm1_ms);
    assert(!tater_perform_tick());
    tater_perform_event(1,1,fm1_ms);
    assert(!tater_perform_tick());
    tater_perform_event(1,-1,fm1_ms);
    assert(tater_perform_tick());
    tater_perform_capture(silence); tater_perform_begin(silence);
    assert(!tater_capture && tater_capture_keys == (1u<<27)-1u);
    tater_perform_event(14+11,-1,fm1_ms);
    assert(!tater_perform_tick() && tater_point_keys == (1u<<11));
    tater_perform_event(14+5,1,fm1_ms);
    assert(tater_perform_tick());
}

static void strip_lights(void)
{
    uint8_t bright[FM1_NCOL] = {0}, dim[FM1_NCOL] = {0};
    unsigned play = panel.btn[B_PLAY];
    led_pos[play] = (2u << 3) | 1u;
    led_pos[14+16] = (2u << 3) | 3u;
    for (unsigned setting=0; setting<=LIGHTS_HIGH; setting++) {
        tater_visible=0; assert(tater_lights_level(setting)==setting);
        tater_visible=1; assert(tater_lights_level(setting)==LIGHTS_HIGH);
    }
    tater_overlay_top = 205;
    tater_point_buttons = 1u << play;
    tater_point_keys = 0; tater_demo_light = 1u << 16;
    for (unsigned bright_pulse=0; bright_pulse<2; bright_pulse++) {
        fm1_ms = bright_pulse ? 0 : 250;
        bright[2] = dim[2] = 0x1e;
        tater_panel_lights(bright,dim);
        /* The demo key stays solid. During the dark part of the cue, PLAY
         * relinquishes both foreground layers so its normal label is visible. */
        assert(bright[2] == (bright_pulse ? 0x1e : 0x1c));
        assert(dim[2] == 0x14);
    }
    tater_point_buttons = tater_demo_light = 0;
    bright[2]=0x12; dim[2]=0x04;
    tater_panel_lights(bright,dim);
    assert(bright[2]==0x12 && dim[2]==0x04);
    tater_overlay_top = 0;
    tater_panel_lights(bright,dim);
    assert(!bright[2] && !dim[2]); /* A full card drops only foreground indications. */
    tater_visible = 0; bright[2] = 0x12; dim[2] = 0x04;
    tater_panel_lights(bright,dim);
    assert(bright[2]==0x12 && dim[2]==0x04);
}

static void note_dial(void)
{
    const uint8_t page[] = {HB_PAGE,1,12,0,0};
    const uint8_t numeric[] = {HB_DIAL,1,0,0,0,2,4};
    const uint8_t write[] = {HB_DIAL_NOTES,1,0,0,0,2,4,0,4,9,0};
    assert(hb_valid3(page,sizeof page) && hb_valid3(numeric,sizeof numeric) && hb_valid3(write,sizeof write));
    assert(tater_supports_behavior(page) && tater_supports_behavior(numeric) && tater_supports_behavior(write));
    uint8_t unsupported[sizeof write];
    for (unsigned k=0;k<sizeof write;k++) unsupported[k]=write[k];
    unsupported[7]=1; assert(!tater_supports_behavior(unsupported));
    unsupported[7]=0; unsupported[5]=3; assert(!tater_supports_behavior(unsupported));
    unsupported[5]=2; unsupported[1]=2; assert(!tater_supports_behavior(unsupported));
    assert(!hb_valid(page,sizeof page) && !hb_valid(numeric,sizeof numeric));
    assert(!hb_valid3(write,sizeof write - 1));
    tater_perform_stop();
    tater_perform_capture(page); tater_perform_begin(page);
    assert(tater_point_buttons == (1u<<11) && !tater_perform_tick());
    notes_page=1; trk[0].length=16;
    assert(tater_perform_tick());
    tater_perform_stop(); tater_perform_capture(write);
    trk[0].step[0] = (step_t){1,1,0}; /* An actual note at box 1. */
    ui.cursor=1; tater_perform_begin(write);
    assert(!tater_perform_tick() && tater_scene_dial_fill(2)==0);
    ui.cursor=2; assert(!tater_perform_tick() && tater_scene_dial_fill(2)==127);
    ui.note_k=1; assert(!tater_perform_tick() && tater_scene_dial_fill(2)==127);
    ui.cursor=3; assert(!tater_perform_tick() && tater_scene_dial_fill(2)==255 && tater_point_keys==(1u<<4));
    ui.cursor=4; assert(!tater_perform_tick() && tater_scene_dial_fill(2)==-127 && !tater_point_keys);
    ui.sheet=1; assert(!tater_perform_tick() && !tater_scene_dial_fill(2) && !tater_point_keys);
    ui.sheet=0; ui.cursor=3;
    trk[0].step[3] = (step_t){0,1,0}; /* A tie or empty step is insufficient. */
    assert(!tater_perform_tick() && tater_point_keys==(1u<<4));
    trk[0].step[3] = (step_t){1,2,3}; /* Both pitches continue from earlier boxes. */
    assert(!tater_perform_tick() && tater_point_keys==(1u<<4));
    trk[0].step[3] = (step_t){1,2,1}; ui.cursor=4; /* One new onset; key-up auto-advanced. */
    ui.layer=LY_FX; assert(!tater_perform_tick() && !tater_point_keys);
    ui.layer=LY_PLAY; song.sel=1; assert(!tater_perform_tick() && !tater_point_keys);
    song.sel=0; assert(tater_perform_tick() && !tater_point_keys);
    used=0; tater_perform_dial_observe();
    assert(used==8 && response[3]==1 && response[4]==5 && response[5]==9);
    tater_perform_stop(); tater_perform_begin(numeric); /* Approach from step 5. */
    assert(!tater_perform_tick() && tater_scene_dial_fill(2)==0);
    ui.cursor=3; assert(tater_perform_tick() && tater_scene_dial_fill(2)==-255);
    assert(tater_scene_dial_fill(3)==0);
}

int main(void)
{
    demo_and_echo(); four_bars(); choices_and_silence(); strip_lights(); note_dial();
    puts("Passed note gates, early/wrong echoes, clock wrap, four bars, captures, release ownership, strip lights and the visible NOTE dial.");
    return 0;
}

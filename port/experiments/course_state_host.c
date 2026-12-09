/* SPDX-License-Identifier: GPL-3.0-only
 * Link the predicates against SLOOP's stock host UI/sequencer/project harness
 * with port/course-state.patch applied. No USB or hardware device is opened. */
#include "fm1_flash_id.h"
#include "editor_host.c"
#include "tater_course_state.h"

#define CHECK(...) tc4_test_condition((const uint8_t[]){__VA_ARGS__}, &baseline)
#define INITIAL(...) tc4_state_latch((const uint8_t[]){__VA_ARGS__})
#define NUM(k,t,p,cmp,v) CC_NUM,k,t,p,cmp,(uint8_t)(v),(uint8_t)((unsigned)(v)>>8)

static void scan_layer_buttons(uint32_t buttons)
{
    uint32_t pressed=buttons & ~fm1_in.buttons;
    fm1_in.buttons=buttons;
    fm1_ms++;
    layers_input(0,&pressed,0);
}
static void check_echo_throw(void)
{
    uint32_t fx=1u<<panel.btn[B_FX], plus=1u<<panel.btn[B_OCTUP], minus=1u<<panel.btn[B_OCTDN];
    int baseline=INITIAL(CC_ECHO_THROW);
    thr_ed=2;                        /* the editor can echo independently of the panel */
    scan_layer_buttons(plus);
    scan_layer_buttons(0);
    scan_layer_buttons(fx);
    scan_layer_buttons(fx|minus);
    assert(thr_req==1 && !CHECK(CC_ECHO_THROW));
    scan_layer_buttons(0);
    scan_layer_buttons(plus);
    scan_layer_buttons(plus|fx);
    assert(thr_req==2 && CHECK(CC_ECHO_THROW));
    baseline=INITIAL(CC_ECHO_THROW); /* continuing to hold cannot finish a new step */
    scan_layer_buttons(plus|fx);
    scan_layer_buttons(fx);
    assert(!CHECK(CC_ECHO_THROW));
    scan_layer_buttons(fx|plus);
    scan_layer_buttons(0);
    assert(thr_req==0 && CHECK(CC_ECHO_THROW)); /* threw and released between guide ticks */
    thr_ed=0;
}
int main(void)
{
    int baseline = 0;
    host_tracks_init();
    panel = PANEL_DEFAULT;
    layers_init();
    check_echo_throw();
    song.sel = 1;
    fav_toggle(1);
    assert(CHECK(CC_FAVORITE,1) && !CHECK(CC_FAVORITE,0));
    fav_toggle(0);
    assert(!CHECK(CC_FAVORITE,1));
    song.sel = 0;
    tc4_state_begin();
    assert(CHECK(CC_STOPPED) && !CHECK(CC_PLAYING));
    rec_wait = 1;
    assert(CHECK(CC_ARMED) && !CHECK(CC_NOTREC) && !CHECK(CC_RECORDING));
    rec_wait = 0;
    song.rec = 2;
    assert(CHECK(CC_RECORDING));
    song.rec = 0;

    /* Match each adapter page against its actual target page record.
     * A live page/layer must agree, even when another native view inherits
     * the underlying page's cursor. */
    static const struct { unsigned id; const char *native; } pages[] = {
        {0,"TRACKS"},{1,"DRUMS"},{3,"EDIT 2"},{5,"ENV"},{7,"FX"},{10,"SONG"},
        {11,"LFO"},{12,"SEL"},{13,"ARP"},{14,"LFO DEST"},{18,"DLY"},{23,"NOTES"},
        {25,"INSERT"},{31,"SONG"},{32,"PRESETS"},{35,"PATTERN"},{44,"SECTION"}
    };
    for (unsigned i=0; i<sizeof pages/sizeof pages[0]; i++)
        assert(!strcmp(PAGES[tc4_page_index(pages[i].id)].title, pages[i].native));
    ui.page = tc4_page_index(23);
    ui.cursor = 1;
    assert(CHECK(CC_PAGEIS,23) && CHECK(CC_DIAL,2,2) && !CHECK(CC_DIAL,2,1));
    ui.sheet = 1;
    assert(!CHECK(CC_PAGEIS,23) && !CHECK(CC_DIAL,2,2));
    ui.sheet = 0;

    track_t *t=&trk[0];
    t->step[0]=(step_t){.note={60,64},.n=2,.time=ST_NOTE,.vel=100};
    t->step[1]=(step_t){.note={60,67},.n=2,.time=ST_NOTE,.flags=SF_CONT(0),.vel=100};
    t->step[2]=(step_t){.time=ST_TIE};
    assert(tc4_note_mask(0,60)==1 && tc4_note_mask(0,64)==1 && tc4_note_mask(0,67)==2);
    assert(tc4_note_mask(0,255)==3 && CHECK(NUM(CN_NOTES,0,0,CM_IS,3)));
    assert(CHECK(NUM(CN_LONGEST,0,0,CM_IS,30)));
    ui.cursor=1;
    assert(CHECK(CC_DIAL,4,2));
    ui.cursor=3;
    assert(!CHECK(CC_DIAL,4,0));

    dstep_set(&TDRUM->dstep[0],0,LV_NORM,0);
    dstep_set(&TDRUM->dstep[3],4,LV_SOFT,0);
    assert(CHECK(CC_HAS,3,0,1,0) && !CHECK(CC_HAS,3,4,1,0));
    assert(!CHECK(CC_DRUMLEVEL,4,LV_HARD,8,0));
    dstep_set(&TDRUM->dstep[3],4,LV_HARD,0);
    assert(CHECK(CC_DRUMLEVEL,4,LV_HARD,8,0) && CHECK(NUM(CN_HARD,3,0,CM_IS,1)));
    assert(!CHECK(CC_DRUMLEVEL,4,LV_HARD,136,0));
    assert(CHECK(CC_HASNO,3,0,8,0) && CHECK(NUM(CN_NOTES,3,0,CM_IS,2)));
    drum_lane=4;
    assert(CHECK(CC_PICKED,4));
    assert(CHECK(NUM(CN_TRACKS,0,0,CM_IS,2)));
    section_store(1);
    assert(CHECK(CC_PATHAS,3,1,1) && CHECK(CC_LIVE_SECTION,1));
    assert(CHECK(NUM(CN_PATTERNS,0,0,CM_IS,1)));
    dstep_clr(&TDRUM->dstep[3],4);
    assert(!CHECK(CC_HAS,3,4,8,0) && CHECK(CC_PATHAS,3,1,1));
    live_req=0;
    assert(!CHECK(CC_LIVE_SECTION,1));
    chain_n=3; chain_sec[0]=0; chain_sec[1]=1; chain_sec[2]=2;
    assert(CHECK(CC_CHAIN,3,0,1,2) && !CHECK(CC_CHAIN,3,2,1,0));
    assert(!CHECK(CC_CHAIN,0));
    chain_n=0;
    assert(CHECK(CC_CHAIN,0));

    assert(CHECK(CC_NOMUTE) && CHECK(CC_NOSOLO));
    trk[2].p[P_MUTE]=1; song.solo=8;
    assert(!CHECK(CC_NOMUTE) && CHECK(CC_MUTED,2,1) && CHECK(CC_SOLOED,3,1));
    song.g[G_FILT]=-64;
    assert(CHECK(NUM(CN_MFILT,0,0,CM_IS,-100)));
    song.g[G_FILT]=63;
    assert(CHECK(NUM(CN_MFILT,0,0,CM_IS,100)));
    trk[1].p[P_QUANT]=1; trk[1].p[P_SCALE]=2; trk[1].p[P_ARATE]=3;
    assert(CHECK(NUM(CN_TRK,1,CP_QUANT,CM_IS,1)) && CHECK(NUM(CN_TRK,1,CP_SCALE,CM_IS,2)));
    assert(CHECK(NUM(CN_TRK,1,CP_ARP_RATE,CM_IS,3)));
    baseline=INITIAL(NUM(CN_VALUE,2,16,CM_CHANGED,0));
    assert(!CHECK(NUM(CN_VALUE,2,16,CM_CHANGED,0)));
    trk[2].p[P_LRATE]++;
    assert(CHECK(NUM(CN_VALUE,2,16,CM_CHANGED,0)));
    baseline=INITIAL(CC_PUNCH_FX,11);
    midi_fx(53+punch_key_of_fx(6),1);
    assert(!CHECK(CC_PUNCH_FX,11) && CHECK(CC_PUNCHON));
    baseline=INITIAL(CC_PUNCH_FX,6);
    assert(!CHECK(CC_PUNCH_FX,6));  /* the same held effect across steps */
    midi_fx(53+punch_key_of_fx(6),0);
    midi_fx(53+punch_key_of_fx(11),1);
    midi_fx(53+punch_key_of_fx(11),0);
    assert(CHECK(CC_PUNCH_FX,11));  /* a real activation between UI frames */
    baseline=INITIAL(CC_PUNCH_FX,5);
    ly_lock=LY_FX;
    key_down(punch_key_of_fx(5));
    assert(CHECK(CC_PUNCH_FX,5) && !CHECK(CC_PUNCH_FX,6));
    key_up(punch_key_of_fx(5));
    /* The time-limited Show me uses SLOOP's real audio punch. Compare
     * dry, wet and released samples and exercise ownership across takeovers. */
    uint32_t owner;
    const int32_t sample=9411;
    song.g[G_BPM]=120;
    for (unsigned stage=0;stage<3;stage++) {
        if (stage==1) assert(tc4_demo_punch_start(PX_CRUSH,&owner));
        if (stage==2) tc4_demo_punch_stop(owner);
        int32_t left[CTL],right[CTL];
        for (unsigned block=0;block<32;block++) {
            for (unsigned i=0;i<CTL;i++) { left[i]=sample; right[i]=-sample; }
            punch_process(left,right,CTL);
        }
        assert(stage==1 ? (left[CTL-1]<sample-500 && right[CTL-1]>-sample+500)
                        : (left[CTL-1]==sample && right[CTL-1]==-sample));
    }
    assert(!CHECK(CC_PUNCH_FX,PX_CRUSH));
    midi_fx(53+punch_key_of_fx(PX_ECHO),1);
    assert(!tc4_demo_punch_start(PX_CRUSH,&owner) && punch.req==PX_ECHO);
    midi_fx(53+punch_key_of_fx(PX_ECHO),0);
    assert(tc4_demo_punch_start(PX_CRUSH,&owner));
    midi_fx(53+punch_key_of_fx(PX_CRUSH),1);
    tc4_demo_punch_stop(owner);
    assert(punch.req==PX_CRUSH);
    midi_fx(53+punch_key_of_fx(PX_CRUSH),0);
    assert(tc4_demo_punch_start(PX_CRUSH,&owner));
    key_down(punch_key_of_fx(PX_LPF));
    tc4_demo_punch_stop(owner);
    assert(punch.req==PX_LPF);
    key_up(punch_key_of_fx(PX_LPF));
    assert(punch.req==-1);
    ly_lock=LY_PLAY; ui.layer=LY_FX;
    assert(!CHECK(CC_LAYER,2,1) && CHECK(CC_LAYER,2,0));
    ly_lock=LY_FX;
    assert(CHECK(CC_LAYER,2,1));
    ui.layer=LY_SONG;
    assert(CHECK(CC_PAGEIS,45) && !CHECK(CC_PAGEIS,23));
    ly_lock=ui.layer=LY_PLAY;
    ui.page=tc4_page_index(10); song_cursor=2;
    arrangement.count=3; arrangement.entry[2]=(arr_entry_t){2,8};
    assert(CHECK(CC_ENTRY,2) && CHECK(CC_LINEPAT,2,2) && CHECK(CC_LINEBARS,2,8));
    arrangement_enabled=1;
    assert(CHECK(CC_SONGMODE,1) && !CHECK(CC_SONGPLAY));
    arrangement_clock.running=1;
    assert(CHECK(CC_SONGPLAY));
    baseline=INITIAL(NUM(CN_RECORDED,0,0,CM_AT_LEAST,3));
    assert(!CHECK(NUM(CN_RECORDED,0,0,CM_AT_LEAST,3)));
    srec=2; srec_n=3;
    for (unsigned j=0;j<3;j++) srec_e[j]=(arr_entry_t){j,1};
    srec_finish();
    assert(CHECK(NUM(CN_RECORDED,0,0,CM_AT_LEAST,3)));
    baseline=INITIAL(NUM(CN_RECORDED,0,0,CM_AT_LEAST,3));
    assert(!CHECK(NUM(CN_RECORDED,0,0,CM_AT_LEAST,3)));

    const uint8_t toast[]={CC_SAYSONLY,'S','A','V','E','D',' ','B',0};
    ui_say("SAVED ","B");
    baseline=tc4_state_latch(toast);
    assert(!tc4_test_condition(toast,&baseline));
    ui_say("AGAIN: ","B");
    assert(!tc4_test_condition(toast,&baseline));
    ui_say("SAVED ","B");
    assert(tc4_test_condition(toast,&baseline));
    ui_message("ELSEWHERE");
    assert(tc4_test_condition(toast,&baseline));
    baseline=INITIAL(CC_SECTION_SAVED);
    ui_message("SONG SAVED");
    assert(!CHECK(CC_SECTION_SAVED));
    ui_message("AGAIN: A");
    assert(!CHECK(CC_SECTION_SAVED));
    ui_message("SAVED (RAM)");
    assert(!CHECK(CC_SECTION_SAVED));
    ui_say("SAVED ","D");
    assert(CHECK(CC_SECTION_SAVED));
    tc4_state_event(2,1); tc4_state_event(2,-1); tc4_state_event(2,1);
    tc4_state_event(14,1); tc4_state_event(14,-1); tc4_state_event(43,-1);
    assert(CHECK(CC_TWICE,2) && CHECK(CC_TURNED,2) && CHECK(NUM(CN_PLAYED,0,0,CM_IS,1)));
    tc4_state_begin();
    assert(!CHECK(CC_PRESSED,2) && !CHECK(CC_TURNED,2) && CHECK(NUM(CN_PLAYED,0,0,CM_IS,0)));
    puts("All course state checks passed.");
    return 0;
}

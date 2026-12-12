/* SPDX-License-Identifier: GPL-3.0-only
 * Shared gesture matcher with the SLOOP panel, committed course and editor. */
#include "tater_gesture.h"
static uint8_t tater_mode, tater_lesson_no, tater_step_no, tater_host_course_done;
static uint8_t tater_host_step[221];
static const uint8_t *tater_prompt;
static uint32_t tater_read_seq;
static tc_gesture tater_gesture;
static uint8_t tater_after_gap, tater_setup_pending;
static const uint8_t *tater_scene;
static unsigned tater_scene_size;
static uint32_t tater_prev_buttons, tater_prev_keys;

#include "tater_house.h"

static unsigned tater_panel_button(unsigned id)
{
    return panel.btn[(id+12u)%14u];
}
static unsigned tater_panel_encoder(unsigned id)
{
    static const uint8_t role[]={EN_SELECT,EN_ALGO,EN_K1,EN_K2,EN_K3,EN_K4,EN_PRESET};
    return role[id];
}
static void tater_map_panel(void)
{
    for (unsigned i=0;i<14;i++) tater_button_id[tater_panel_button(i)]=(uint8_t)i;
    for (unsigned i=0;i<7;i++) {
        unsigned role=tater_panel_encoder(i), raw=panel.enc[role];
        tater_encoder_id[raw]=(uint8_t)i;
        tater_encoder_dir[raw]=panel.dir[role];
    }
}
static int tater4_dial_fill(unsigned encoder);
#include "tater_perform.h"
#include "tater_course_run.h"

static int tater4_dial_fill(unsigned encoder)
{
    return tater4.step ? tater4.fill[encoder] : 0;
}
/* Erase only newly exposed stock pixels. The shared clipper keeps an
 * overlapping strip intact until the fully composed replacement is ready. */
static void tater_reveal(unsigned top,unsigned end,unsigned width)
{
    if (top>=end) return;
    if (!tater_visible || top<tater_overlay_top || end>tater_overlay_end || width>tater_overlay_width) {
        lcd_fill(0,top,width,end-top,C_BLACK);
        ui.force=1;
    }
}
static void tater4_geometry(void)
{
    unsigned top=tater_overlay_top,end=tater_overlay_end,width=tater_overlay_width;
    tater_overlay_top=tc_scene_top(tater_scene);
    tater_overlay_end=tc_scene_end(tater_scene);
    tater_overlay_width=tc_scene_width(tater_scene);
    if (tater4.notice==C4_WRONG_LANE) { tater_overlay_top=0; tater_overlay_end=58; }
    if (tater_visible) tater_reveal(top,end,width);
    tater_dirty_bands=3;
}

UI_SMALL static void tater_install_record(enum tater_start_view view,const uint8_t *record,const uint8_t *rich,const uint8_t *course4)
{
    uint32_t buttons=0,keys=0,enc=0;
    unsigned old_top=tater_visible?tater_overlay_top:240u;
    unsigned old_end=tater_visible?tater_overlay_end:240u;
    unsigned old_width=tater_overlay_width;
    tater4_stop_punch();
    tater4_steady_keys=0;
    tater4.step=0;
    tater_perform_stop();
    tater_behavior=0;
    tater_setup_pending=0;
    if (rich) {
        tater_behavior=rich+3;
        unsigned scene_size=tc_u16(rich)-3-rich[2];
        if (scene_size) {
            tater_scene=tater_behavior+rich[2];
            tater_scene_size=scene_size;
        }
        tater_setup_pending=hb_kind(tater_behavior)==HB_SETUP;
    } else if (!course4) {
        tater_scene=0;
        tater_scene_size=0;
    }
    tater_point_buttons=tater_point_keys=0;
    if (record && view==TATER_STEP) {
        for (unsigned i=0;i<record[2];i++) {
            unsigned id=record[4+3*i];
            if (id<14) buttons|=1u<<tater_panel_button(id);
            else if (id<41) keys|=1u<<(id-14);
            else enc|=1u<<panel.enc[tater_panel_encoder(id-41)];
        }
        tater_point_buttons=buttons;
        tater_point_keys=keys;
        if (!(record[1]&1)) buttons=keys=enc=0;
    } else if (!rich && !course4 && view!=TATER_CLOSED) {
        buttons=(1u<<panel.btn[B_OCTUP])|(1u<<panel.btn[B_OCTDN]);
        /* Between CLAIM and the first host card, only Just play can leave host control. */
        if (view==TATER_NO_COURSE || view==TATER_SETUP_ERROR || (view==TATER_WELCOME && tater_mode==2))
            tater_point_buttons=1u<<panel.btn[B_OCTDN];
        else if (view!=TATER_LAST_LESSON)
            tater_point_buttons=buttons;
    }
    fm1_irq_off();
    tater_listening=0;
    tater_armed=tater_answer=0;
    tater_capture=buttons;
    tater_capture_keys=keys;
    tater_capture_enc=enc;
    if (rich) tater_perform_capture(tater_behavior);
    tater_revision=(tater_revision+1)&TATER_SEQ_MASK;
    if (!tater_revision) tater_revision=1;
    tater_read_seq=tater_seq;
    fm1_irq_on();
    tater_gesture=(tc_gesture){0};
    tater_after_gap=0;
    tater_prompt=record;
    if (course4) tater4_prepare(course4);
    tater_overlay_top=tc_scene_top(tater_scene);
    tater_overlay_end=tc_scene_end(tater_scene);
    tater_overlay_width=tc_scene_width(tater_scene);
    tater_view=view;
    tater_cover_page=tater_visible=tater_arm_after_paint=(view!=TATER_CLOSED);
    tater_dirty_bands=tater_visible?3:0;
    tater_reveal(old_top,old_end,old_width);
}
static void tater_install(enum tater_start_view view,const uint8_t *record,const uint8_t *rich)
{
    tater_install_record(view,record,rich,0);
}
static void tater_install_view(enum tater_start_view view,const uint8_t *record)
{
    tater_install(view,record,0);
}

UI_SMALL static void tater_local_step(unsigned lesson,unsigned step)
{
    unsigned rich=tater_data[3]!='1';
    const uint8_t *l=rich?tc2_lesson(tater_data,lesson):tc_lesson(tater_data,lesson);
    tater_mode=1;
    tater_lesson_no=(uint8_t)lesson;
    if (step>l[1]) {
        if (tater_data[3]=='4' && song.playing) transport_req=2;
        tater_step_no=0;
        tater_install_view(TATER_DONE,0);
        return;
    }
    tater_step_no=(uint8_t)step;
    if (tater_data[3]=='4') tater_install_record(TATER_STEP,0,0,tc2_step(l,step));
    else if (rich) tater_install(TATER_STEP,0,tc2_step(l,step));
    else tater_install_view(TATER_STEP,tc_step(l,step));
    if (step==1) tater_remember(lesson);
}
#include "collection_menu.h"
static tc_menu browse;

/* Each page change rearms the octave buttons and discards old turn events.
 * Only a lesson start commits progress or runs a setup. */
UI_SMALL static void tater4_menu(enum tater_start_view view,unsigned number)
{
    tater_mode=1; tater_lesson_no=(uint8_t)number; tater_step_no=0;
    tater_install_view(view,0);
    if (view==TATER_LESSON_SELECT) {
        tater_capture_enc=1u<<panel.enc[EN_SELECT];
        if (tater_bank()) tater_capture_enc|=(1u<<panel.enc[EN_K1])|(1u<<panel.enc[EN_K2]);
    }
}
UI_SMALL static void tater4_select_turns(void)
{
    uint32_t end=tater_seq;
    if (((end-tater_read_seq)&TATER_SEQ_MASK)>TATER_HISTORY) tater_read_seq=end;
    while (tater_read_seq!=end) {
        tater_read_seq=(tater_read_seq+1u)&TATER_SEQ_MASK;
        uint32_t flags=irq_save();
        tater_event e=tater_events[tater_read_seq%TATER_HISTORY];
        irq_restore(flags);
        if (e.revision!=tater_revision) continue;
        const uint8_t *bank=tater_bank();
        if (bank) {
            if (e.id==41) tc_menu_turn(&browse,e.change);
            else if ((e.id==43 || e.id==44) && browse.page==TC_MENU_LESSONS && !browse.tab)
                browse.index=tc_bank_jump(bank,tater_data[6],tater_lesson_no,e.id-43,e.change)-1;
            else continue;
            tater_lesson_no=tc_menu_lesson(&browse,tater_lesson_no);
        } else if (e.id==41) tater_lesson_no=(uint8_t)clamp(tater_lesson_no+e.change,1,tater_data[6]);
        else continue;
        tater_dirty_bands=3;
    }
}
static uint32_t tater_distance(uint32_t end,uint32_t start)
{
    return (end-start)&TATER_SEQ_MASK;
}
static void tater_tick_lesson(void)
{
    if (tater_setup_pending) {
        unsigned off=tc2_song_offset(tater_data);
        unsigned end=tc_u32(smp_user_xip(tater_mount)+24);
        int status=tater_song_load(tater_data+off,end-off,2,tater_behavior[1]);
        if (!status) return;
        if (status<0) {
            tater_install_view(TATER_SETUP_ERROR,0);
            return;
        }
        tater_setup_pending=0;
        tater_dirty_bands=3;
    }
    if (!tater_listening || (tater_mode!=1 && !tater_behavior && !tater4.step)) return;
    if ((tater_behavior || tater4.step) && tater_scene) {
        unsigned buttons=fm1_in.buttons|tater_owned, keys=fm1_in.notes|tater_owned_keys;
        if (((buttons^tater_prev_buttons)&tater_scene_buttons) ||
            ((keys^tater_prev_keys)&tater_scene_keys)) tater_dirty_bands=3;
        tater_prev_buttons=buttons;
        tater_prev_keys=keys;
    }
    if (tater_after_gap) {
        if ((fm1_in.buttons|tater_owned|fm1_in.notes|tater_owned_keys)==0) {
            tater_read_seq=tater_seq;
            tater_after_gap=0;
        }
        return;
    }
    while (tater_read_seq!=tater_seq) {
        fm1_irq_off();
        if (tater_distance(tater_seq,tater_read_seq)>TATER_HISTORY) {
            tater_read_seq=tater_seq;
            fm1_irq_on();
            tater_gesture=(tc_gesture){0};
            if (tater_behavior) tater_perform_gap();
            if (tater4.step) { tater4.answer_down=tater4.action=tater4.turn=0; tc4_state_begin(); }
            tater_after_gap=1;
            return;
        }
        tater_read_seq=(tater_read_seq+1)&TATER_SEQ_MASK;
        tater_event e=tater_events[tater_read_seq%TATER_HISTORY];
        fm1_irq_on();
        if (e.revision!=tater_revision) continue;
        if (tater4.step) tater4_event(e.id,e.change,e.ms);
        else if (tater_behavior) {
            tater_perform_event(e.id,e.change,e.ms);
        } else if (tc_feed(&tater_gesture,tater_prompt,e.id,e.change)) {
            tater_local_step(tater_lesson_no,tater_step_no+1u);
            return;
        }
    }
    if (tater4.step) tater4_tick();
    else if (tater_behavior && tater_perform_tick() && tater_mode==1)
        tater_local_step(tater_lesson_no,tater_step_no+1u);
}
/* A computer can send its own arbitrary cards. Offer on-device Replay/Next
 * only when it finished the same mounted course that provides those lessons. */
static int tater_full_course_menu(void)
{
    return tater_data && tater_data[3]=='4' &&
           (tater_mode!=2 || (tater_view==TATER_DONE && tater_host_course_done));
}

UI_SMALL static void tater_view_answer(uint32_t answer)
{
    int left=(answer&(1u<<panel.btn[B_OCTDN]))!=0;
    if (tater_full_course_menu()) {
        const uint8_t *bank=tater_bank();
        if (bank) {
            if ((tater_view==TATER_WELCOME && !left) || (tater_view==TATER_LESSON_OPENING && left)) {
                tc_menu_init(&browse);
                tater4_menu(TATER_LESSON_SELECT,tater_lesson_no?tater_lesson_no:tater_last_lesson?tater_last_lesson:1);
                return;
            }
            if (tater_view==TATER_LESSON_SELECT &&
                !tc_menu_press(&browse,bank,tater_data[6],tater_lesson_no,left)) {
                tater4_menu(TATER_LESSON_SELECT,tc_menu_lesson(&browse,tater_lesson_no));
                return;
            }
        }
        switch (tater_view) {
        case TATER_WELCOME:
            if (!left) {
                tater4_menu(TATER_OVERVIEW,tater_last_lesson?tater_last_lesson:1);
                return;
            }
            break;
        case TATER_OVERVIEW:
            tater4_menu(left?TATER_LESSON_SELECT:TATER_LESSON_OPENING,tater_lesson_no);
            return;
        case TATER_LESSON_OPENING:
            if (left) tater4_menu(TATER_LESSON_SELECT,tater_lesson_no);
            else tater_local_step(tater_lesson_no,1);
            return;
        case TATER_LESSON_SELECT:
            if (!left) { tater_local_step(tater_lesson_no,1); return; }
            tater_detached();
            return;
        case TATER_DONE:
            if (left) tater_local_step(tater_lesson_no,1);
            else if (tater_lesson_no<tater_data[6]) tater4_menu(TATER_LESSON_OPENING,tater_lesson_no+1);
            else tater4_menu(TATER_LAST_LESSON,tater_lesson_no);
            return;
        default: break;
        }
    }
    if (left) {
        tater_mode=tater_lesson_no=tater_step_no=0;
        tater_install_view(TATER_CLOSED,0);
    } else if (tater_view==TATER_DONE) {
        if (tater_mode==1 && tater_data && tater_lesson_no<tater_data[6]) tater_local_step(tater_lesson_no+1,1);
        else tater_detached();
    } else if (tater_data) tater_local_step(tater_last_lesson?tater_last_lesson:1,1);
    else tater_install_view(TATER_NO_COURSE,0);
}
static void tater_detached(void)
{
    tater_mode=tater_lesson_no=tater_step_no=0;
    if (tater_visible) tater_install_view(TATER_WELCOME,0);
}
static void tater_mounted(void)
{
    if (tater_visible) tater_install_view(TATER_WELCOME,0);
}
static void tater_ed21(uint32_t n) { ed_b(n); ed_b(n>>7); ed_b(n>>14); }
static unsigned tater_get21(const uint8_t *a) { return a[0]|a[1]<<7|a[2]<<14; }
static void tater_read_events(unsigned cursor,int timed)
{
    unsigned end=tater_seq, n=tater_distance(end,cursor);
    if (n>TATER_HISTORY) { ed_b(6); tater_ed21(end); return; }
    unsigned start=ed_n;
    ed_b(0); tater_ed21(end);
    while (cursor!=end) {
        fm1_irq_off();
        if (tater_distance(tater_seq,cursor)>TATER_HISTORY) {
            fm1_irq_on(); ed_n=start; ed_b(6); tater_ed21(tater_seq); return;
        }
        cursor=(cursor+1)&TATER_SEQ_MASK;
        tater_event e=tater_events[cursor%TATER_HISTORY];
        fm1_irq_on();
        tater_ed21(e.revision); ed_b(e.id); ed_b(64+e.change);
        if (timed) {
            uint32_t elapsed=e.revision==tater_revision ? e.ms-tater_perform_start_ms : 0;
            tater_ed21(elapsed<TATER_SEQ_MASK?elapsed:TATER_SEQ_MASK);
        }
    }
}
static void tater_guide(unsigned op,const uint8_t *a,unsigned n)
{
    if (op==1 && !n) {
        ed_b(0); ed_b(tater_mode); ed_b(tater_lesson_no); ed_b(tater_step_no); ed_b(tater_view);
        tater_ed21(tater_revision); tater_ed21(tater_seq);
    } else if ((op==7 || op==13) && n==3) tater_read_events(tater_get21(a),op==13);
    else if (op==10 && !n && tater_data && tater_data[3]!='1') {
        uint32_t crc=tc_u32(smp_user_xip(tater_mount)+20);
        ed_b(0);
        for (unsigned i=0;i<5;i++,crc>>=7) ed_b(crc);
    } else if (op==11 && n==5 && tater_mode==2 && tater_get21(a)==tater_revision &&
               tater_data && tater_data[3]!='1' && a[3] && a[3]<=tater_data[6]) {
        const uint8_t *lesson=tc2_lesson(tater_data,a[3]);
        if (!a[4] || a[4]>lesson[1]) { ed_b(1); return; }
        tater_lesson_no=a[3]; tater_step_no=a[4];
        if (tater_data[3]=='4') tater_install_record(TATER_STEP,0,0,tc2_step(lesson,a[4]));
        else tater_install(TATER_STEP,0,tc2_step(lesson,a[4]));
        ed_b(0);
    } else if (op==16 && n==3 && tater_get21(a)==tater_revision && tater4.step) {
        ed_b(0); tater_ed21(tater_revision); ed_b(tater_listening); ed_b(tater4.phase);
        ed_b(tater4.next); ed_b(tater4.echo); ed_b(tater4.action); ed_b(tater4.notice);
    } else if (op==15 && n==3 && tater_get21(a)==tater_revision && tater_behavior && hb_external(tater_behavior)) {
        if (!tater_listening) { ed_b(3); return; }
        ed_b(0); tater_perform_dial_observe();
    } else if (op==12 && n==3 && tater_get21(a)==tater_revision && tater_behavior) {
        if (!tater_listening) { ed_b(3); return; }
        ed_b(0); tater_perform_observe();
    }
    else if (op==8 && n==13 && a[0]==1 && !memcmp(a+1,tater_fit,12)) {
        tater_lesson_no=tater_step_no=0; tater_mode=2;
        tater_install_view(TATER_WELCOME,0); ed_b(0);
    } else if (op==9 && !n && tater_mode==2) {
        tater_lesson_no=tater_step_no=tater_mode=0;
        tater_install_view(TATER_WELCOME,0); ed_b(0);
    } else if (op==6 && n>=5 && tater_mode==2 && tater_get21(a)==tater_revision && a[3]) {
        if (!a[4]) {
            if (n!=5) { ed_b(1); return; }
            tater_host_course_done=tater4.step && a[3]==tater_lesson_no;
            tater_install_view(TATER_DONE,0);
        } else {
            unsigned size=ed_unpack7(a+5,n-5,ed_smp_buf,sizeof tater_host_step);
            if (!size || n-5!=size+(size+6)/7 || size!=1u+ed_smp_buf[0] || !tc_step_ok(ed_smp_buf,size)) {
                ed_b(2); return;
            }
            memcpy(tater_host_step,ed_smp_buf,size);
            tater_install_view(TATER_STEP,tater_host_step);
        }
        tater_lesson_no=a[3]; tater_step_no=a[4]; ed_b(0);
    } else ed_b(1);
}

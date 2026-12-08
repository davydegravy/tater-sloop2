/* SPDX-License-Identifier: GPL-3.0-only
 * Shared gesture matcher with the SLOOP panel, committed course and editor. */
#include "tater_gesture.h"
static uint8_t tater_mode, tater_lesson_no, tater_step_no;
static uint8_t tater_host_step[221];
static const uint8_t *tater_prompt;
static uint32_t tater_read_seq;
static tc_gesture tater_gesture;
static uint8_t tater_after_gap;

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
static void tater_install_view(enum tater_start_view view,const uint8_t *record)
{
    uint32_t buttons=0,keys=0,enc=0;
    tater_point_buttons=tater_point_keys=0;
    if (view==TATER_STEP) {
        for (unsigned i=0;i<record[2];i++) {
            unsigned id=record[4+3*i];
            if (id<14) buttons|=1u<<tater_panel_button(id);
            else if (id<41) keys|=1u<<(id-14);
            else enc|=1u<<panel.enc[tater_panel_encoder(id-41)];
        }
        tater_point_buttons=buttons;
        tater_point_keys=keys;
        if (!(record[1]&1)) buttons=keys=enc=0;
    } else if (view!=TATER_CLOSED) {
        buttons=(1u<<panel.btn[B_OCTUP])|(1u<<panel.btn[B_OCTDN]);
        /* Between CLAIM and the first host card, only Just play can leave host control. */
        if (view==TATER_NO_COURSE || (view==TATER_WELCOME && tater_mode==2))
            tater_point_buttons=1u<<panel.btn[B_OCTDN];
        else
            tater_point_buttons=buttons;
    }
    fm1_irq_off();
    tater_listening=0;
    tater_armed=tater_answer=0;
    tater_capture=buttons;
    tater_capture_keys=keys;
    tater_capture_enc=enc;
    tater_revision=(tater_revision+1)&TATER_SEQ_MASK;
    if (!tater_revision) tater_revision=1;
    tater_read_seq=tater_seq;
    fm1_irq_on();
    tater_gesture=(tc_gesture){0};
    tater_after_gap=0;
    tater_prompt=record;
    tater_view=view;
    tater_visible=tater_arm_after_paint=(view!=TATER_CLOSED);
    tater_dirty_bands=tater_visible?3:0;
    if (!tater_visible) {
        tater_cover_page=0;
        lcd_fill(0,0,240,240,C_BLACK);
        ui.force=1;
    }
}
static void tater_local_step(unsigned lesson,unsigned step)
{
    const uint8_t *l=tc_lesson(tater_data,lesson);
    tater_mode=1;
    tater_lesson_no=(uint8_t)lesson;
    if (step>l[1]) {
        tater_step_no=0;
        tater_install_view(TATER_DONE,0);
        return;
    }
    tater_step_no=(uint8_t)step;
    tater_install_view(TATER_STEP,tc_step(l,step));
    if (step==1) tater_remember(lesson);
}
static uint32_t tater_distance(uint32_t end,uint32_t start)
{
    return (end-start)&TATER_SEQ_MASK;
}
static void tater_tick_lesson(void)
{
    if (tater_mode!=1 || !tater_listening) return;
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
            tater_after_gap=1;
            return;
        }
        tater_read_seq=(tater_read_seq+1)&TATER_SEQ_MASK;
        tater_event e=tater_events[tater_read_seq%TATER_HISTORY];
        fm1_irq_on();
        if (e.revision==tater_revision && tc_feed(&tater_gesture,tater_prompt,e.id,e.change)) {
            tater_local_step(tater_lesson_no,tater_step_no+1u);
            return;
        }
    }
}
static void tater_view_answer(uint32_t answer)
{
    if (answer&(1u<<panel.btn[B_OCTDN])) {
        tater_mode=tater_lesson_no=tater_step_no=0;
        tater_install_view(TATER_CLOSED,0);
    } else if (tater_view==TATER_DONE) {
        if (tater_mode==1 && tater_data && tater_lesson_no<tater_data[6])
            tater_local_step(tater_lesson_no+1,1);
        else {
            tater_mode=tater_lesson_no=tater_step_no=0;
            tater_install_view(TATER_WELCOME,0);
        }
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
static void tater_read_events(unsigned cursor)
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
    }
}
static void tater_guide(unsigned op,const uint8_t *a,unsigned n)
{
    if (op==1 && !n) {
        ed_b(0); ed_b(tater_mode); ed_b(tater_lesson_no); ed_b(tater_step_no); ed_b(tater_view);
        tater_ed21(tater_revision); tater_ed21(tater_seq);
    } else if (op==7 && n==3) tater_read_events(tater_get21(a));
    else if (op==8 && n==13 && a[0]==1 && !memcmp(a+1,tater_fit,12)) {
        tater_lesson_no=tater_step_no=0; tater_mode=2;
        tater_install_view(TATER_WELCOME,0); ed_b(0);
    } else if (op==9 && !n && tater_mode==2) {
        tater_lesson_no=tater_step_no=tater_mode=0;
        tater_install_view(TATER_WELCOME,0); ed_b(0);
    } else if (op==6 && n>=5 && tater_mode==2 && tater_get21(a)==tater_revision && a[3]) {
        if (!a[4]) {
            if (n!=5) { ed_b(1); return; }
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

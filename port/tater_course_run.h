/* SPDX-License-Identifier: GPL-3.0-only
 * Execute a validated, author-packed lesson. Both players use the real panel
 * inputs and SLOOP state. In host mode the last phase waits for PRESENT. */
#ifndef TATER_COURSE_RUN_H
#define TATER_COURSE_RUN_H
#include "tater_course_state.h"
#include "tater_course_setup.h"

enum tc4_phase { C4_SETUP, C4_PLAY, C4_ECHO, C4_DO, C4_CHOICE, C4_WAIT,
                 C4_EFFECT, C4_MESSAGE, C4_HELP, C4_READY, C4_PUNCH_DEMO };
enum tc4_notice { C4_NORMAL, C4_WRONG_LANE, C4_NOT_YET, C4_STUCK, C4_YES, C4_NO, C4_MOVE_ON };

static struct {
    const uint8_t *step, *actions, *effect, *end, *setup, *setup_end;
    uint32_t since, music, arrangement_ends, hint_at, page_since, key_since, oct_since;
    int latch[8], start_value[8], clicks[7], fill[7], note_start, drum_start;
    unsigned n_actions, action, phase, hint, notice, answer_down, next, echo, wrong_lane;
    unsigned target_key, held_buttons, held_keys, demo_owned;
    uint32_t demo_owner;
    int turn, reply;
} tater4;

static void tater_local_step(unsigned lesson,unsigned step);
static void tater_install_view(enum tater_start_view view,const uint8_t *record);
static void tater4_select(unsigned lesson);
static void tater4_geometry(void);
static const uint8_t *tater4_field(unsigned tag, unsigned *size)
{
    return tc4_field(tater4.step,tag,0,size);
}
static int tater4_has(unsigned tag)
{
    unsigned n;
    return tater4_field(tag,&n)!=0;
}
static void tater4_show(const uint8_t *scene, unsigned size, unsigned notice)
{
    if (tater_scene==scene && tater4.notice==notice) return;
    tater_scene=scene;
    tater_scene_size=size;
    tater4.notice=notice;
    tater4_geometry();
}
static void tater4_primary(void)
{
    unsigned n;
    const uint8_t *scene=tater4_field(CT_TEXT,&n);
    if (scene) tater4_show(scene,n,C4_NORMAL);
}
static uint32_t tater4_choice_mask(void)
{
    /* The free-composition reminder leaves stock octave controls available
     * until the learner stops on SONG, where OCT+ becomes Finish. */
    if (tater4.step[2]==CK_STRIP_CORNER && (song.playing || !tc4_page_is(10))) return 0;
    uint32_t mask=0;
    for (unsigned side=0;side<2;side++)
        if (tater4.phase==C4_HELP || tater4_has(CT_LEFT+side))
            mask|=1u<<tater_panel_button(side);
    return mask;
}
static void tater4_phase(unsigned phase)
{
    tater4.phase=phase;
    tater4.since=fm1_ms;
    tater4.music=tater_music_units;
    tater4.arrangement_ends=tater_arrangement_ends;
    tater4.answer_down=0;
    tater_capture=0;
    tater_point_buttons=tater_point_keys=tater4_steady_keys=0;
    if (phase==C4_CHOICE || phase==C4_HELP)
        tater_capture=tater_point_buttons=tater4_choice_mask();
}
static void tater4_wait(void)
{
    tater4_phase(tater4_has(CT_WAIT) || tater4.step[2]==CK_REPLY ? C4_WAIT : C4_READY);
}
static void tater4_stop_punch(void)
{
    if (tater4.demo_owned) tc4_demo_punch_stop(tater4.demo_owner);
    tater4.demo_owned=0;
}
static void tater4_after_echo(void)
{
    if (tater4_has(CT_LEFT) || tater4_has(CT_RIGHT)) tater4_phase(C4_CHOICE);
    else if (tater4.actions || tater4_has(CT_UNTIL)) tater4_phase(C4_DO);
    else tater4_wait();
}
static void tater4_after_play(void)
{
    if (tater4_has(CT_ECHO)) tater4_phase(C4_ECHO);
    else tater4_after_echo();
}
static void tater4_begin(void)
{
    unsigned n;
    const uint8_t *p=tater4_field(CT_UNTIL,&n);
    for (unsigned i=0;p && n && i<8;i++) {
        tater4.latch[i]=tc4_state_latch(p+1);
        if (p[1]==CC_NUM) tater4.start_value[i]=tc4_numeric(p+1);
        unsigned size=*p+1u; p+=size; n-=size;
    }
    tater4.note_start=ui.cursor+1;
    tater4.drum_start=drum_cursor+1;
    tater4.key_since=fm1_ms;
    tater4.hint_at=fm1_ms+25000;
    p=tater4_field(CT_PLAY,&n);
    if (tater4.step[2]==CK_SETUP) {
        tater4.setup=tater4_field(CT_SETUP,&n);
        tater4.setup_end=tater4.setup+n;
        tater4_phase(C4_SETUP);
    } else if (p && n>1) {
        tater4_phase(C4_PLAY);
        uint32_t flags=irq_save();
        tater_demo_next=p+1; tater_demo_remaining=n-1;
        tater_demo_gate=7u*p[0]; tater_demo_gap=3u*p[0];
        tater_demo_deadline=fm1_ms;
        irq_restore(flags);
    } else tater4_after_play();
}
static int tater4_confirm_loads(void)
{
    return tater4.step && (tater4.step[3]&CF_CONFIRM_LOADS);
}
static void tater4_prepare(const uint8_t *record)
{
    if (sec_armed>4) sec_armed=0;       /* Recall confirmation belongs to this step. */
    memset(&tater4,0,sizeof tater4);
    tater4.step=record;
    tater4.next=tater_step_no+1u;
    tater4.target_key=255;
    tater4.actions=tater4_field(CT_DO,&tater4.n_actions);
    tater4.n_actions/=3;
    unsigned n;
    const uint8_t *scene=tater4_field(CT_TEXT,&n);
    if (scene) { tater_scene=scene; tater_scene_size=n; }
    tc4_state_begin();
    tater_capture_keys=tater4_has(CT_SILENT)?(1u<<27)-1u:0;
    /* Capture answer keys before painting the new card. The first fresh
     * down/up after the display is armed completes the learner's choice. */
    tater_capture=tater4_choice_mask();
}
static unsigned tater4_conditions(uint32_t *missing,int *lane,uint32_t *melodic)
{
    unsigned n,ok=1;
    const uint8_t *p=tater4_field(CT_UNTIL,&n);
    *missing=*melodic=0; *lane=-1;
    for (unsigned i=0;p && n && i<8;i++) {
        const uint8_t *op=p+1;
        if (!tc4_test_condition(op,&tater4.latch[i])) ok=0;
        if (op[0]==CC_HAS) {
            unsigned lack=tc_u16(op+3) & ~tc4_note_mask(op[1],op[2]);
            if (op[1]==TRK_DRUM) { *missing|=lack; if (op[2]<16) *lane=op[2]; }
            else if (op[1]==song.sel) *melodic|=lack;
        }
        unsigned size=*p+1u; p+=size; n-=size;
    }
    return ok;
}
static void tater4_point(const uint8_t *op)
{
    unsigned kind=op[0],id=op[1];
    if (kind==CD_PRESS || kind==CD_HOLD) tater_point_buttons|=1u<<tater_panel_button(id);
    if (kind==CD_TAP || kind==CD_LONG || kind==CD_KHOLD || (kind==CD_ANY && id<27))
        tater_point_keys|=1u<<id;
}
static void tater4_lights(uint32_t missing,int lane,uint32_t melodic)
{
    static const uint8_t white[]={0,2,4,6,7,9,11,12,14,16,18,19,21,23,24,26};
    unsigned n;
    tater_point_keys=0;
    if (tater4.phase==C4_CHOICE) {
        tater_capture=tater4_choice_mask();
        tater4.answer_down &= (tater_capture?3u:0u);
    }
    tater_point_buttons=tater_capture;
    int until=tater4_has(CT_UNTIL);
    if (tater4.phase==C4_DO)
        for (unsigned i=0;i<tater4.n_actions;i++) {
            const uint8_t *op=tater4.actions+3*i;
            if (until || i==tater4.action || (i<tater4.action && op[0]==CD_HOLD)) tater4_point(op);
        }
    unsigned dn;
    const uint8_t *dial=tater4_field(CT_DIAL,&dn);
    if (dial && tc4_dial_value(dial[0])!=dial[1]) tater_point_keys=0;
    else if (melodic && (!on_notes_page() || ui.cursor>=16 || !(melodic & (1u<<ui.cursor)))) tater_point_keys=0;
    if (missing) {
        tater_point_keys=0;
        for (unsigned i=0;i<16;i++) if (missing & (1u<<i)) tater_point_keys|=1u<<white[i];
    }
    if (lane>=0 && pen_lane!=(unsigned)lane && on_drum_page() && !drum_page) {
        tater_point_keys=1u<<drum_black_key(lane);
        if (tater4.wrong_lane!=pen_lane+1u) {
            tater4.wrong_lane=pen_lane+1u;
            tater4_show(0,0,C4_WRONG_LANE);
        }
    } else if (tater4.wrong_lane) {
        tater4.wrong_lane=0; tater4_primary();
    }
    const uint8_t *p=tater4_field(CT_FOLLOW,&n);
    if (p && n) tater_point_keys|=1u<<p[(song.playing?clk_beat/4:0)%n];
    p=tater4_field(CT_LIGHTS,&n);
    uint32_t steady=0;
    for (unsigned i=0;i<n;i++) steady|=1u<<p[i];
    tater4_steady_keys=steady;
    /* On GRID the STEP frame points to the first unfinished hit. The LEVEL
     * frame reads that hit alone, after the learner selects its box and lane. */
    unsigned until_size;
    const uint8_t *until_field=tater4_field(CT_UNTIL,&until_size);
    int drum_box=0, level_fill=0;
    if (until_field && until_field[1]==CC_DRUMLEVEL) {
        const uint8_t *c=until_field+1;
        unsigned boxes=tc_u16(c+3);
        for (unsigned i=0;i<16;i++) {
            if (!(boxes & (1u<<i))) continue;
            const dstep_t *hit=&TDRUM->dstep[i];
            if (dstep_has(hit,c[1]) && dstep_lvl(hit,c[1])==c[2]) continue;
            drum_box=i+1;
            if (tc4_page_is(1) && drum_cursor==i && drum_lane==c[1] && dstep_has(hit,c[1]))
                level_fill=hb_dial_fill(1,lvl_rank(dstep_lvl(hit,c[1])),lvl_rank(c[2]));
            break;
        }
    }
    for (unsigned e=0;e<7;e++) {
        int goal=0;
        for (unsigned i=0;i<tater4.n_actions;i++) {
            const uint8_t *op=tater4.actions+3*i;
            if (op[0]==CD_TURN && op[1]==e) goal+=(int8_t)op[2];
        }
        int fill=goal?clamp(tater4.clicks[e]*255/goal,0,255)*(goal<0?-1:1):0;
        if (goal) {
            unsigned nn; const uint8_t *q=tater4_field(CT_UNTIL,&nn);
            for (unsigned i=0;q && nn && i<8;i++) {
                const uint8_t *c=q+1;
                if (c[0]==CC_NUM && c[1]<=CN_VALUE && c[4]!=CM_CHANGED && c[4]!=CM_IS_NOT) {
                    int target=(int16_t)tc_u16(c+5)+(c[4]==CM_ABOVE)-(c[4]==CM_BELOW);
                    int start=tater4.start_value[i], difference=target-start;
                    if (difference) {
                        int value=tc4_numeric(c);
                        fill=(difference<0?-1:1)*clamp((value-start)*255/difference,0,255);
                    }
                    break;
                }
                unsigned size=*q+1u; q+=size; nn-=size;
            }
        }
        if (melodic && e==2 && on_notes_page()) {
            unsigned box=1;
            while (!(melodic & (1u<<(box-1)))) box++;
            fill=hb_dial_fill(tater4.note_start,ui.cursor+1,box);
        }
        if (!dial) {
            unsigned nn;
            const uint8_t *q=tater4_field(CT_UNTIL,&nn);
            if (q && q[1]==CC_DIAL && q[2]==e) {
                int value=tc4_dial_value(e);
                fill=value<0?0:hb_dial_fill(tater4.note_start,(unsigned)value,q[3]);
            }
        } else if (dial[0]==e) {
            int value=tc4_dial_value(e);
            fill=value<0?0:hb_dial_fill(tater4.note_start,(unsigned)value,dial[1]);
        }
        if (drum_box && e==3) fill=tc4_page_is(1)?hb_dial_fill(tater4.drum_start,drum_cursor+1,drum_box):0;
        if (drum_box && e==5) fill=level_fill;
        if (fill!=tater4.fill[e]) { tater4.fill[e]=fill; tater_dirty_bands=3; }
    }
}
static void tater4_result(int right)
{
    unsigned n; const uint8_t *scene=tater4_field(right?CT_RIGHTTXT:CT_WRONGTXT,&n);
    tater4_phase(C4_MESSAGE);
    tater4_show(scene,n,scene?C4_NORMAL:right?C4_YES:C4_NO);
}
static void tater4_answer(unsigned side)
{
    uint32_t missing,melodic; int lane;
    if (!tater4_conditions(&missing,&lane,&melodic)) {
        unsigned n; const uint8_t *s=tater4_field(CT_HINT,&n);
        tater4_show(s,n,s?C4_NORMAL:C4_NOT_YET);
        tater4.since=fm1_ms;
        return;
    }
    unsigned n;
    const uint8_t *p=tater4_field(CT_LEFT+side,&n);
    if (!p) return;
    tater4.end=p+n;
    while (*p++) {}
    tater4.effect=p;
    tater4_phase(C4_EFFECT);
}
/* Classify every clause before offering Show me. A mixed step gets Move on
 * without partially editing the learner's loop. */
static int tater4_fix(int apply)
{
    unsigned n;
    const uint8_t *p=tater4_field(CT_UNTIL,&n);
    const uint8_t *first=p;
    if (!p || !n) return 0;
    while (n) {
        const uint8_t *c=p+1;
        uint8_t op[7]={0};
        switch(c[0]) {
        case CC_HAS: {
            unsigned lack=tc_u16(c+3)&~tc4_note_mask(c[1],c[2]);
            op[0]=CS_ADD; op[1]=c[1];
            op[2]=c[2]==255?(c[1]==TRK_DRUM?drum_lane:(uint8_t)last_note):c[2]; op[3]=100;
            op[5]=(uint8_t)lack; op[6]=(uint8_t)(lack>>8); break;
        }
        case CC_PLAYING: op[0]=CS_PLAY; break;
        case CC_STOPPED: op[0]=CS_STOP; break;
        case CC_TRACKIS: op[0]=CS_TRACK; op[1]=c[1]; break;
        case CC_PAGEIS: {
            int idx=tc4_page_index(c[1]);
            if (idx<0 || !page_shown(&PAGES[idx]) ||
                (PAGES[idx].scope==SC_DRUM && song.sel!=TRK_DRUM)) return 0;
            op[0]=CS_PAGE; op[1]=c[1]; break;
        }
        case CC_NOMUTE: op[0]=CS_UNMUTE; break;
        case CC_NOSOLO: if (apply) song.solo=0; break;
        case CC_PICKED: op[0]=CS_PICK; op[1]=c[1]; break;
        case CC_PUNCH_FX:
            if (p!=first || n!=*p+1u) return 0;
            if (!apply) return 1;
            tater4.effect=c+1;
            tater4_phase(C4_PUNCH_DEMO);
            tater4_primary();
            return 1;
        default: return 0;
        }
        if (apply && op[0]) tc4_setup_op(op);
        unsigned k=*p+1u; p+=k; n-=k;
    }
    if (apply) {
        tater4_phase(C4_DO);
        tater4_primary();
        tater4.hint_at=fm1_ms+25000;
    }
    return 1;
}
static void tater4_event(unsigned id,int edge,unsigned ms)
{
    tc4_state_event(id,edge);
    if (tater4.phase==C4_DO && edge<0 && id<41) {
        unsigned mask=id<14?tater4.held_buttons:tater4.held_keys;
        unsigned bit=1u<<(id<14?id:id-14);
        if ((mask&bit) && tater4.action<tater4.n_actions &&
            tater4.actions[tater4.action*3]!=CD_LETGO) {
            tater4.action=tater4.turn=tater4.held_buttons=tater4.held_keys=0;
        }
    }
    if (id>=41) tater4.clicks[id-41]=clamp(tater4.clicks[id-41]+edge,-255,255);
    if (tater4.phase==C4_ECHO && id>=14 && id<41 && edge>0) {
        unsigned n;
        const uint8_t *echo=tater4_field(CT_ECHO,&n);
        if (echo[tater4.echo]==id-14 && ++tater4.echo==n) tater4_after_echo();
    } else if ((tater4.phase==C4_CHOICE || tater4.phase==C4_HELP) && id<2) {
        if (!(tater_capture & (1u<<tater_panel_button(id)))) return;
        if (edge>0) tater4.answer_down|=1u<<id;
        else if (tater4.answer_down & (1u<<id)) {
            tater4.answer_down=0;
            if (tater4.phase==C4_CHOICE) tater4_answer(id);
            else if (id && tater4.notice==C4_MOVE_ON) { tater4_primary(); tater4_wait(); }
            else if (id && tater4_fix(0)) tater4_fix(1);
            else if (id) tater4_show(0,0,C4_MOVE_ON);
            else { tater4.hint=0; tater4.hint_at=ms+25000; tater4_primary(); tater4_phase(C4_DO); }
        }
    } else if (tater4.phase==C4_DO && tater4.action<tater4.n_actions) {
        const uint8_t *op=tater4.actions+3*tater4.action;
        unsigned page_size;
        const uint8_t *page=tater4_field(CT_PAGE,&page_size);
        if (page && !tc4_page_is(*page)) return;
        int hit=0;
        if (op[0]==CD_TURN && id==41u+op[1]) {
            int sign=(int8_t)op[2]<0?-1:1;
            tater4.turn=clamp(tater4.turn+sign*edge,0,255);
            hit=tater4.turn>=sign*(int8_t)op[2];
        } else if (op[0]==CD_PRESS || op[0]==CD_HOLD) hit=id==op[1] && edge>0;
        else if (op[0]==CD_ANY) hit=id>=14 && id<41 && edge>0;
        else if (op[0]==CD_LETGO) hit=id<41 && edge<0;
        else if (id==14u+op[1] && edge>0) {
            hit=op[0]==CD_TAP || op[0]==CD_KHOLD;
            if (op[0]==CD_LONG) { tater4.target_key=op[1]; tater4.key_since=ms; }
        }
        if (hit) {
            if (op[0]==CD_HOLD) tater4.held_buttons|=1u<<op[1];
            if (op[0]==CD_KHOLD) tater4.held_keys|=1u<<op[1];
            if (op[0]==CD_LETGO) tater4.held_buttons=tater4.held_keys=0;
            tater4.action++; tater4.turn=0; tater4.key_since=ms;
        }
    }
}
static void tater4_tick(void)
{
    unsigned n;
    const uint8_t *p;
    unsigned elapsed=fm1_ms-tater4.since;
    switch (tater4.phase) {
    case C4_SETUP: case C4_EFFECT:
        if (tater4.setup && tater4.setup<tater4.setup_end) {
            int done=tc4_setup_op(tater4.setup+1);
            if (done<0) { tater_install_view(TATER_SETUP_ERROR,0); return; }
            if (done) tater4.setup+=1u+*tater4.setup;
            return;
        }
        if (tater4.phase==C4_EFFECT && tater4.effect<tater4.end) {
            p=tater4.effect+1; tater4.effect+=1u+*tater4.effect;
            switch (*p) {
            case CE_GOTO: tater4.next=p[1]+1u; break;
            case CE_RIGHT: tater4.reply=1; break;
            case CE_WRONG: tater4.reply=2; break;
            case CE_SETUP: tater4.setup=p+1; tater4.setup_end=tater4.effect; break;
            }
        } else if (tater4.reply) tater4_result(tater4.reply==1);
        else tater4_wait();
        break;
    case C4_PLAY:
        if (!tater_demo_remaining && !tater_demo_light) tater4_after_play();
        break;
    case C4_PUNCH_DEMO:
        if (!tater4.demo_owned) {
            if (tc4_demo_punch_start(*tater4.effect,&tater4.demo_owner)) {
                tater4.demo_owned=1;
                tater4.since=fm1_ms;
                tater_point_keys=1u<<punch_key_of_fx(*tater4.effect);
            }
        } else if (elapsed>=650) {
            tater4_stop_punch();
            tater4_wait();
        }
        break;
    case C4_ECHO:
        p=tater4_field(CT_ECHO,&n); tater_point_keys=1u<<p[tater4.echo]; break;
    case C4_CHOICE: case C4_DO: {
        uint32_t missing, melodic; int lane;
        int ok=tater4_conditions(&missing,&lane,&melodic);
        tater4_lights(missing,lane,melodic);
        if (tater4.phase==C4_CHOICE) {
            if (elapsed>=6000 && !tater4.wrong_lane) tater4_primary();
            break;
        }
        if (tater4.action<tater4.n_actions) {
            const uint8_t *op=tater4.actions+3*tater4.action;
            unsigned held=fm1_in.notes|tater_owned_keys;
            if ((op[0]==CD_LONG && tater4.target_key==op[1] && (held&(1u<<op[1])) && fm1_ms-tater4.key_since>=500) ||
                (op[0]==CD_PAUSE && fm1_ms-tater4.key_since>=tc_u16(op+1)*10u) ||
                (op[0]==CD_HOLD && ((fm1_in.buttons|tater_owned)&(1u<<tater_panel_button(op[1]))))) {
                if (op[0]==CD_HOLD) tater4.held_buttons|=1u<<op[1];
                tater4.action++; tater4.key_since=fm1_ms; tater4.target_key=255;
            } else if (op[0]==CD_LONG && !(held&(1u<<op[1]))) tater4.target_key=255;
        }
        if (tater4_has(CT_UNTIL)?ok:tater4.action==tater4.n_actions) { tater4_wait(); break; }
        p=tater4_field(CT_PAGE,&n);
        uint8_t pg[]={CC_PAGEIS,p?*p:0};
        int initial=0;
        if (p && !tc4_test_condition(pg,&initial) && !(fm1_in.buttons|tater_owned)) {
            if (!tater4.page_since) tater4.page_since=fm1_ms;
            else if (fm1_ms-tater4.page_since>2500) {
                pg[0]=CS_PAGE; tc4_setup_op(pg); tater4.page_since=0;
            }
        } else tater4.page_since=0;
        if ((int32_t)(fm1_ms-tater4.hint_at)>=0 && !tater4.wrong_lane) {
            p=tc4_field(tater4.step,CT_HINT,tater4.hint,&n);
            if (p) {
                tater4_show(p,n,C4_NORMAL); tater4.hint++;
                tater4.hint_at=fm1_ms+25000;
            } else if (fm1_ms-tater4.hint_at>=20000) {
                tater4_phase(C4_HELP); tater4_show(0,0,tater4_fix(0)?C4_STUCK:C4_MOVE_ON);
            }
        }
        break;
    }
    case C4_WAIT: {
        p=tater4_field(CT_WAIT,&n);
        unsigned v=p?tc_u16(p+1):12;
        int done;
        if (!p || *p==CW_SECOND) done=elapsed>=100u*v;
        else if (*p==CW_UNTIL) done=(tater_music_units-tater_song_origin)/(4u*BEAT_U)>=v;
        else if (*p==CW_SONG_END) done=tater_arrangement_ends!=tater4.arrangement_ends;
        else done=(tater_music_units-tater4.music)/(BEAT_U/10u)>=v*(*p==CW_BAR?4u:1u);
        if (done) tater4_phase(C4_READY);
        break;
    }
    case C4_MESSAGE:
        if (elapsed>=(tater4.reply==1?1400u:3000u)) tater4_wait();
        break;
    case C4_READY:
        if (tater_mode==1) tater_local_step(tater_lesson_no,tater4.next);
        break;
    }
}
#endif

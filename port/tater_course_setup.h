/* SPDX-License-Identifier: GPL-3.0-only
 * Foreground setup operations for a validated TPC4 course. apply returns
 * -1 on failure, 0 while a stock transport request settles, 1 on completion.
 * Only song loading resets the working loop. Later actions edit it in place. */
#ifndef TATER_COURSE_SETUP_H
#define TATER_COURSE_SETUP_H
#include "course4_words.h"

static uint8_t tc4_work_clip;

static const uint8_t *tc4_score(unsigned *length)
{
    const uint8_t *bank=tater_bank();
    if (bank) return tc_bank_item(bank,tater_data[6],tater_lesson_no,length);
    unsigned start=tc2_song_offset(tater_data);
    *length=tc_u32(smp_user_xip(tater_mount)+24)-start;
    return tater_data+start;
}

/* Reconstruct an original lesson section into the stock autosave scratch.
 * Saved A–D can then diverge from that original without changing future clips.
 * The immutable slot's spans and section checksums were validated at mount. */
UI_SMALL static int tc4_clip(unsigned code)
{
    if (!tater_data || tater_mount < 0 || code >= 20) return 0;
    unsigned n;
    const uint8_t *score=tc4_score(&n);
    if (!tater_song_sections(score+sizeof arrangement,n-sizeof arrangement,-1-(int)(code&3u))) return 0;
    if (code>=4) {
        unsigned start=((code>>2)-1u)*16u;
        for (unsigned k=0;k<NTRK;k++) {
            proj_trk_t *t=&autosave_buf.t[k];
            if (start+16u>(unsigned)t->p[P_SLEN]) return 0;
            t->p[P_SLEN]=16;
            if (start) {  /* starts are multiples of 16, so both ranges are disjoint. */
                memcpy(t->step,t->step+start,16*sizeof t->step[0]);
                memcpy(t->mf,t->mf+start,16);
            }
            memset(t->step+16,0,(NSTEP-16)*sizeof t->step[0]);
            if (k!=TRK_DRUM)
                for (unsigned i=16;i<NSTEP;i++) t->step[i].time=ST_REST;
            memset(t->mf+16,0,NSTEP-16);
            for (unsigned i=0;i<NLOCK;i++) {
                plock_t *l=&t->lock[i];
                if (l->step>=start && l->step<start+16) l->step-=(uint8_t)start;
                else *l=(plock_t){.step=LOCK_FREE};
            }
        }
        autosave_buf.sum=proj_sum(&autosave_buf);
    }
    return 1;
}

static int tc4_stopped(void)
{
    fm1_irq_off();
    int busy=song.playing || transport_req || ft_on || ci_on || rec_wait || song.rec;
    if (busy) transport_req=2;
    fm1_irq_on();
    return !busy;
}

static int tc4_setup_page(unsigned page)
{
    int idx=tc4_page_index(page);
    if (idx<0 || (unsigned)idx>=NPAGES) return -1;
    ui.menu=ui.sheet=vis_on=ui.home=0;
    layer_unlock();
    const page_t *pg=&PAGES[idx];
    if (pg->scope==SC_DRUM || pg->scope==SC_TRK || pg->scope==SC_SONG) {
        if (pg->scope==SC_DRUM) {
            if (song.sel!=TRK_DRUM) return -1;
            drum_page=page==19 ? 2 : page==8;
        }
        studio_open(pg->scope);
    } else {
        if (!page_shown(pg)) return -1;
        ui.page=ui.fam_last[pg->fam]=(uint8_t)idx;
        page_entered();
    }
    return 1;
}

UI_SMALL static int tc4_setup_op(const uint8_t *op)
{
    const uint8_t *a=op+1;
    switch (op[0]) {
    case CS_NEW: case CS_FRESH_SONG:
        if (!tc4_stopped()) return 0;
        if (op[0]==CS_FRESH_SONG) {
            /* The learner explicitly chose an empty song. An empty native object
             * prevents both the live keys and the SONG editor from reloading it. */
            for (unsigned s=0;s<4;s++)
                if (project_used(s) && project_restore(s,0,0)) return -1;
            arr_defaults(&arrangement);
            arrangement.count=song_dirty=1;
            song_cursor=0;
            live_sec=live_req=-1;
        }
        project_new();                  /* CS_NEW alone keeps the saved sections. */
        arrangement_enabled=srec=0;
        track_select(0);
        if (op[0]==CS_FRESH_SONG) {
            undo.valid=0;               /* NEW left the preceding song's drum track in Undo. */
            persist_flush_now();
        }
        return tc4_setup_page(0);
    case CS_SONG: {
        if (!tater_data || tater_mount<0) return -1;
        if (!tc4_stopped()) return 0;
        unsigned n;
        const uint8_t *score=tc4_score(&n);
        int rc=tater_song_load(score,n,a[0]&3u,0);
        if (rc!=1) return rc;
        tc4_work_clip=a[0];
        if (a[0]>=4) {
            if (!tc4_clip(a[0])) return -1;
            project_apply(&autosave_buf);
        }
        memset(ui.fam_last,0,sizeof ui.fam_last);
        ui.zoom=ui.sheet=0;
        cursor_set(0);
        drum_cursor=drum_lane=drum_page=song_cursor=0;
        return 1;
    }
    case CS_PATTERN:
        if (!tc4_stopped()) return 0;
        if (!tc4_clip(a[1])) return -1;
        if (memcmp(&proj_slot[a[0]],&autosave_buf,sizeof autosave_buf)) {
            memcpy(&proj_slot[a[0]],&autosave_buf,sizeof autosave_buf);
            sec_dirty|=(uint8_t)(1u<<a[0]);
        }
        return 1;
    case CS_FILLEMPTY:
        if (!tc4_clip(tc4_work_clip)) return -1;
        for (unsigned k=0;k<NTRK;k++) {
            track_t *t=&trk[k];
            const proj_trk_t *src=&autosave_buf.t[k];
            fm1_irq_off();
            if (!tc4_any_onsets(k,t->step,trk_len(t))) {
                memcpy(t->step,src->step,sizeof t->step);
                memcpy(t->lock,src->lock,sizeof t->lock);
                for (unsigned i=0;i<NSTEP;i++) {
                    t->micro[i]=(int8_t)pt_micro(src,i);
                    step_fill_set(t,i,pt_fill(src,i));
                }
                t->p[P_SLEN]=src->p[P_SLEN];
                t->seq_active=1;
            }
            fm1_irq_on();
        }
        break;
    case CS_EMPTY:
        fm1_irq_off();
        steps_clear(&trk[a[0]]);
        fm1_irq_on();
        break;
    case CS_STEPS:
        trk[a[0]].p[P_SLEN]=a[1];
        break;
    case CS_ADD: {
        unsigned mask=tc_u16(a+4);
        track_t *t=&trk[a[0]];
        fm1_irq_off();
        for (unsigned i=0;mask;mask>>=1,i++) if (mask&1u) {
            if (a[0]==TRK_DRUM) {
                unsigned level=a[2]<56 ? LV_GHOST : a[2]<88 ? LV_SOFT : a[2]<116 ? LV_NORM : LV_HARD;
                dstep_set(&t->dstep[i],a[1],level,0);
            } else {
                step_t *s=&t->step[i];
                if (!step_on(s)) *s=(step_t){.time=ST_NOTE};
                unsigned j=0;
                while (j<s->n && s->note[j]!=a[1]) j++;
                if (j==s->n && j<4) s->note[s->n++]=a[1];
                s->vel=a[2];
            }
            if (a[3]) step_fill_set(t,i,FC_FILL);
        }
        t->seq_active=1;
        fm1_irq_on();
        break;
    }
    case CS_TRACK: track_select(a[0]); break;
    case CS_PICK: drum_lane=a[0]; break;
    case CS_TEMPO: song.g[G_BPM]=(int16_t)((tc_u16(a)+5)/10); break;
    case CS_SWING: song.g[G_SWING]=a[0]; break;
    case CS_PAGE: return tc4_setup_page(a[0]);
    case CS_PLAY:
        if (transport_req) return 0;
        if (!song.playing) { transport_req=1; return 0; }
        break;
    case CS_STOP: return tc4_stopped();
    case CS_MUTE: case CS_UNMUTE:
        fm1_irq_off();
        for (unsigned k=0;k<NTRK;k++)
            if (op[0]==CS_UNMUTE || (a[0]&(1u<<k))) trk[k].p[P_MUTE]=op[0]==CS_MUTE;
        if (op[0]==CS_UNMUTE) song.solo=0;
        fm1_irq_on();
        break;
    case CS_SOLO: song.solo|=a[0]; break;
    case CS_SOUND: {
        unsigned i=0;
        while (i<NBANK && !str_eq(BANK[i].name,(const char *)(a+1))) i++;
        if (i==NBANK || preset_go_to(&trk[a[0]],i)) return -1;
        break;
    }
    case CS_LEVEL:
        if (a[0]==TRK_DRUM) song.g[G_DRLVL]=a[1];
        else trk[a[0]].p[P_LEVEL]=a[1];
        break;
    case CS_KEY:
        for (unsigned k=0;k<NPART;k++) {
            trk[k].p[P_ROOT]=a[0]; trk[k].p[P_SCALE]=a[1];
        }
        break;
    case CS_LINES: case CS_SONGLEN: case CS_ENTRY:
        if (!tc4_stopped()) return 0;
        if (op[0]==CS_ENTRY) {
            if (a[0]>=arrangement.count) return -1;
            song_cursor=a[0];
        } else {
            arrangement.count=a[0];
            if (op[0]==CS_LINES)
                for (unsigned i=0;i<a[0];i++) arrangement.entry[i]=(arr_entry_t){a[2+i],a[1]};
            if (song_cursor>=a[0]) song_cursor=(uint8_t)(a[0]-1);
            song_dirty=1;
        }
        break;
    case CS_SONGMODE: {
        unsigned on=a[0]==2 ? arr_valid(&arrangement,arrangement_ready()) : a[0];
        if (on!=arrangement_enabled && !tc4_stopped()) return 0;
        arrangement_enabled=on;
        break;
    }
    case CS_MFILT: {
        int pct=(int8_t)a[0];
        song.g[G_FILT]=(int16_t)(pct<0 ? (pct*64-50)/100 : (pct*63+50)/100);
        break;
    }
    case CS_SEND: {
        static const uint8_t send[]={P_CHOR,P_DLY,P_REV};
        if (a[0]==TRK_DRUM && a[1]) song.g[a[1]==1 ? G_DRDLY : G_DRREV]=a[2];
        else trk[a[0]].p[send[a[1]]]=a[2];
        break;
    }
    case CS_RECOFF: rec_wait=song.rec=0; break;
    default: return -1;
    }
    ui.force=1;
    return 1;
}
#endif

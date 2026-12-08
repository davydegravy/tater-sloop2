/* SPDX-License-Identifier: GPL-3.0-only
 * 2.8.5's own song order followed by four delta-coded FUN6 project images.
 * The course and editor handlers run in the main loop. Use the stock autosave
 * scratch for one decoded image; BK_LIST keeps its independent snapshot in proj_tmp. */
#ifndef TATER_HOUSE_H
#define TATER_HOUSE_H

/* mode 0 verifies the whole song, 1 publishes it, and -1-slot decodes one
 * validated section into autosave_buf for an independent course operation. */
static int tater_song_sections(const uint8_t *p, unsigned n, int mode)
{
    uint8_t *image=(uint8_t *)&autosave_buf;
    memset(image,0,sizeof autosave_buf);
    for (unsigned s=0;s<4;s++) {
        unsigned last=0;
        for (;;) {
            if (n<2) return 0;
            unsigned off=tc_u16(p);
            p+=2; n-=2;
            if (off==65535) break;
            if (n<2) return 0;
            unsigned size=tc_u16(p);
            p+=2; n-=2;
            if (off<last || !size || off+size>sizeof autosave_buf || size>n) return 0;
            last=off+size;
            memcpy(image+off,p,size);
            p+=size; n-=size;
        }
        if (mode==-(int)(s+1)) return proj_ok(&autosave_buf);
        if (mode>0) {
            if (memcmp(&proj_slot[s],image,sizeof autosave_buf)) {
                memcpy(&proj_slot[s],image,sizeof autosave_buf);
                sec_dirty |= (uint8_t)(1u<<s);
            }
        } else if (!proj_ok(&autosave_buf)) return 0;
    }
    return n==0;
}

static int tater_song_ok(const uint8_t *p,unsigned n)
{
    return n>=sizeof arrangement && arr_valid((const arr_config_t *)p,15) &&
        tater_song_sections(p+sizeof arrangement,n-sizeof arrangement,0);
}

/* Lesson 8 edits the working loop. The four stored sections remain available
 * in full. Only the first bar of the accompaniment and its automation survives. */
static void tater_bass_bar(void)
{
    fm1_irq_off();
    for (unsigned k=0;k<NTRK;k++) {
        track_t *t=&trk[k];
        unsigned first=k ? 16 : 0;
        t->p[P_SLEN]=16;
        t->p[P_MUTE]=(k==1 || k==2);
        memset(t->step+first,0,(NSTEP-first)*sizeof t->step[0]);
        if (k!=TRK_DRUM)
            for (unsigned i=first;i<NSTEP;i++) t->step[i].time=ST_REST;
        memset(t->micro+first,0,NSTEP-first);
        memset(t->fill+first/4,0,(NSTEP-first)/4);
        for (unsigned i=0;i<NLOCK;i++)
            if (t->lock[i].step>=first) t->lock[i]=(plock_t){.step=LOCK_FREE};
    }
    fm1_irq_on();
    track_select(0);
    cursor_set(0);
    /* SEQ reopens its last page. Start this exercise on NOTES, boxes 1–16,
     * even if the learner previously used PATTERN or a different zoom. */
    ui.fam_last[FAM_SEQ]=ui.zoom=ui.sheet=0;
}

/* The caller supplies a mounted, validated asset. Wait for the ordinary STOP
 * path to retire playback, recording and a queued song transition before touching
 * its section slots. -1 = rejected, 0 = wait for the next frame, 1 = loaded. */
static int tater_song_load(const uint8_t *p,unsigned n,unsigned section,unsigned setup)
{
    if (section>=4 || setup>1 || n<sizeof arrangement) return -1;
    if (transport_req==2) return 0;
    if (!tater_song_ok(p,n)) return -1;
    fm1_irq_off();
    if (song.playing || transport_req || rec_wait || song.rec || ft_on || ci_on) {
        transport_req=2;
        fm1_irq_on();
        return 0;
    }
    /* No allocation or flash write while masked. All four checksums and all
     * copy bounds were checked on the same immutable course before publishing. */
    tater_song_sections(p+sizeof arrangement,n-sizeof arrangement,1);
    if (memcmp(&arrangement,p,sizeof arrangement)) {
        memcpy(&arrangement,p,sizeof arrangement);
        song_dirty=1;
    }
    arrangement_enabled=srec=song.solo=0;
    song.octave=0;
    fm1_irq_on();
    section_load(section);
    if (setup==1) tater_bass_bar();
    ui.menu=vis_on=0;
    studio_open(SC_TRK);
    /* Stock A/B writes for sections, order and working loop. A repeat of an
     * unchanged lesson does not wear out a fresh sector for each section. */
    persist_flush_now();
    return 1;
}
#endif

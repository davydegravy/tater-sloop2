/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise the course setup dispatcher with the stock 2.8.5 sequencer,
 * project storage and audio engine. Each audio run starts from a fresh process. */
#include "fm1_flash_id.h"
#include "editor_host.c"
#include "course.h"
#include "course2.h"

static int tater_mount;
static const uint8_t *tater_data;
#include "collection.h"
static uint8_t tater_lesson_no=1;
static const uint8_t *tater_bank(void)
{
    return smp_user_xip(tater_mount)[4]==4 ? tater_data+tc2_song_offset(tater_data) : 0;
}
#include "tater_house.h"
#include "tater_course_state.h"
#include "tater_course_setup.h"

static void apply(const uint8_t *record)
{
    for (unsigned frame = 0; frame < 128; frame++) {
        int result = tc4_setup_op(record);
        if (result == 1) return;
        assert(result == 0);
        audio_blocks(24);
        fm1_ms += 16;
    }
    assert(!"setup transport did not settle");
}

#define APPLY(...) apply((const uint8_t[]){__VA_ARGS__})

/* The sender puts the first 32 bytes at the sample-slot header and the
 * remaining course at the stock sample data offset. */
static void mount_course(const char *path)
{
    FILE *input = fopen(path, "rb");
    assert(input);
    uint8_t *slot = nor + SMP_USER_OFF(0);
    assert(fread(slot, 1, 32, input) == 32 && !memcmp(slot, "T2PK", 4));
    unsigned bytes = tc_u32(slot + 16);
    assert(bytes <= SMP_USER_SIZE - SMP_USER_DATA);
    assert(fread(slot + SMP_USER_DATA, 1, bytes, input) == bytes && fgetc(input) == EOF);
    fclose(input);
    tater_data = slot + SMP_USER_DATA;
    unsigned song_off = tc2_song_offset(tater_data);
    unsigned song_end = tc_u32(slot + 24);
    assert(song_off < song_end && song_end <= bytes);
    if (tater_bank()) assert(tc_bank_ok(tater_bank(),song_end-song_off,tater_data[6],tater_song_ok));
    else assert(tater_song_ok(tater_data + song_off, song_end - song_off));
}

static void check_working_loops(void)
{
    APPLY(CS_SONG,6);                  /* first bar of C */
    APPLY(CS_EMPTY,3);
    APPLY(CS_MUTE,7);
    APPLY(CS_TRACK,0);
    APPLY(CS_PAGE,0);
    project_t original[4];
    memcpy(original, proj_slot, sizeof original);
    for (unsigned k = 0; k < NTRK; k++) {
        assert(trk[k].p[P_SLEN] == 16);
        assert(trk[k].p[P_MUTE] == (k < 3));
    }
    assert(tc4_page_is(0) && !tc4_any_onsets(3, trk[3].step, NSTEP));
    APPLY(CS_ADD,3,0,112,0,0x51,0x11);
    APPLY(CS_UNMUTE);
    APPLY(CS_PLAY);
    assert(tc4_note_mask(3,0) == 0x1151 && song.playing);
    assert(!memcmp(original, proj_slot, sizeof original));
    APPLY(CS_STOP);
    APPLY(CS_EMPTY,0);
    APPLY(CS_EMPTY,1);
    APPLY(CS_FILLEMPTY);
    assert(tc4_note_mask(3,0) == 0x1151);
    assert(tc4_any_onsets(0, trk[0].step, 16) && tc4_any_onsets(1, trk[1].step, 16));
    APPLY(CS_PATTERN,0,6);
    assert(proj_slot[0].t[0].p[P_SLEN] == 16 && proj_ok(&proj_slot[0]));
    APPLY(CS_PATTERN,3,10);           /* second bar of C into D */
    assert(proj_slot[3].t[0].p[P_SLEN] == 16 && proj_ok(&proj_slot[3]));
    assert(!memcmp(proj_slot[3].t[0].step, original[2].t[0].step + 16, 16 * sizeof(step_t)));
    APPLY(CS_SONG,2);
    APPLY(CS_EMPTY,1);
    APPLY(CS_TRACK,1);
    APPLY(CS_SOUND,1,'F','A','T',' ','L','E','A','D',0);
    assert(trk[1].eng_req == 0 && str_eq(ENGINES[0]->presets[trk[1].preset].name, "FAT LEAD"));
    APPLY(CS_PAGE,3);
    assert(tc4_page_is(3) && cur_page()->id[0] == P_E4);
    APPLY(CS_KEY,9,2);
    for (unsigned k = 0; k < NPART; k++)
        assert(trk[k].p[P_ROOT] == 9 && trk[k].p[P_SCALE] == 2);
    APPLY(CS_SONG,0);
    APPLY(CS_LINES,4,4,0,0,0,0);
    APPLY(CS_SONGLEN,1);
    APPLY(CS_ENTRY,0);
    assert(arrangement.count == 1 && arrangement.entry[3].scene == 0 && arrangement.entry[3].bars == 4);
    APPLY(CS_MFILT,(uint8_t)-70);
    assert(song.g[G_FILT] == -45);
    APPLY(CS_NEW);
    assert(!tc4_any_onsets(0, trk[0].step, NSTEP));
    assert(!memcmp(original, proj_slot, sizeof original));
}

static void check_capstone_preview(void)
{
    APPLY(CS_FRESH_SONG);
    assert(arrangement_ready()==0 && !undo.valid);
    APPLY(CS_SONGMODE,2); APPLY(CS_PLAY);
    assert(song.playing && !arrangement_enabled && !arrangement_clock.running);
    APPLY(CS_STOP);
    APPLY(CS_ADD,0,64,100,0,1,0);
    section_store(1);
    APPLY(CS_LINES,2,4,1,2);                 /* One saved section, followed by an empty one. */
    APPLY(CS_SONGMODE,2); APPLY(CS_PLAY);
    assert(song.playing && !arrangement_enabled && !arrangement_clock.running);
    APPLY(CS_STOP);
    assert(tc4_note_mask(0,64)==1 && arrangement_ready()==2 && arrangement.count==2);
    assert(arrangement.entry[0].scene==1 && arrangement.entry[1].scene==2);
    APPLY(CS_SONGLEN,1);
    APPLY(CS_SONGMODE,2); APPLY(CS_PLAY);
    assert(song.playing && arrangement_enabled && arrangement_clock.running);
    APPLY(CS_STOP);
    assert(tc4_note_mask(0,64)==1 && arrangement_ready()==2 && arrangement.count==1);
}

static void render_lesson_22(unsigned depth, const char *path)
{
    APPLY(CS_SONG,2);
    APPLY(CS_EMPTY,1);
    APPLY(CS_TRACK,0);
    APPLY(CS_SOLO,1);
    APPLY(CS_PLAY);
    assert(song.solo == 1 && trk[0].eng_req == 0);
    assert(str_eq(ENGINES[0]->presets[trk[0].preset].name, "MONO BASS"));
    trk[0].p[P_LD_FLT] = (int16_t)depth;
    FILE *output = fopen(path, "wb");
    assert(output);
    int32_t pcm[CTL * 2];
    for (unsigned k = 0; k < 4096; k++) {
        mix_block(pcm, CTL);
        assert(fwrite(pcm, sizeof pcm, 1, output) == 1);
    }
    assert(fclose(output) == 0);
}

static void tap_white(unsigned layer, unsigned number)
{
    unsigned k=0;
    while (k<27 && punch_key(k)!=(int)(number-1)) k++;
    assert(k<27);
    layer_key(layer,k,1);
    layer_key(layer,k,0);
}

static void render_live_show(int arm, const char *path)
{
    const uint8_t *step=tc2_step(tc2_lesson(tater_data,23),1);
    const uint8_t *p=step+7, *end=p+tc_u16(step+5);
    assert(step[2]==CK_SETUP && step[4]==CT_SETUP && end==step+tc_u16(step));
    while (p<end) { assert(*p && end-p>=(int)*p+1); apply(p+1); p+=1+*p; }
    assert(tc4_clip(6));  /* independently reconstruct the unedited first bar of C */
    assert(!memcmp(&proj_slot[0],&autosave_buf,sizeof autosave_buf));
    /* The learner changes a kick, saves B, then recalls it through the stock panel. */
    dstep_set(&trk[TRK_DRUM].dstep[2],0,LV_NORM,0);
    tap_white(LY_SONG,6); tap_white(LY_SONG,6);
    tap_white(LY_SONG,1); assert(live_sec==0);
    tap_white(LY_SONG,2); assert(live_sec==1);
    for (unsigned k=0;k<NTRK;k++) for (unsigned i=0;i<16;i++) {
        const proj_trk_t *a=&proj_slot[0].t[k], *b=&proj_slot[1].t[k];
        int fill=k==TRK_DRUM && (i==13 || i==15);
        assert(pt_fill(a,i)==0 && pt_fill(b,i)==(fill?FC_FILL:0));
        if (fill) {
            /* Two existing closed hats; the fill adds only the snare. */
            assert(dstep_mask(&a->dstep[i])==(1u<<4));
            assert(dstep_mask(&b->dstep[i])==((1u<<4)|(1u<<2)));
            assert(dstep_lvl(&a->dstep[i],4)==dstep_lvl(&b->dstep[i],4));
        } else if (k==TRK_DRUM && i==2) {
            assert(dstep_mask(&b->dstep[i])==(dstep_mask(&a->dstep[i])|1u));
        } else assert(!memcmp(&a->step[i],&b->step[i],sizeof(step_t)));
    }
    APPLY(CS_PLAY);
    FILE *out=fopen(path,"wb"); assert(out);
    int32_t pcm[CTL*2];
    int filled=0, returned=0;
    for (unsigned block=0;block<7000;block++) {
        if (arm && block==250) { tap_white(LY_MIX,10); assert(fill_arm); }
        mix_block(pcm,CTL);
        if (fill_bar_on) { filled=1; assert(step_plays(&trk[TRK_DRUM],13)); }
        else { assert(!step_plays(&trk[TRK_DRUM],13)); if (filled) returned=1; }
        assert(fwrite(pcm,sizeof pcm,1,out)==1);
    }
    assert(filled==arm && returned==arm && !fclose(out));
}

int main(int argc, char **argv)
{
    if (argc==3 && !strcmp(argv[2],"collection")) {
        harness_init();
        mount_course(argv[1]);
        assert(tater_bank() && tater_data[6]==2);
        for (unsigned i=0;i<3;i++) {
            tater_lesson_no=1u+(i&1);
            APPLY(CS_SONG,0);
            assert(song.g[G_BPM]==(i&1?134:100));
            assert(tc4_clip(4));
            assert(tc_u16((const uint8_t *)&autosave_buf+8)==(i&1?134:100));
        }
        return 0;
    }
    if (argc != 4 || (strcmp(argv[2],"plain23") && strcmp(argv[2],"fill23") &&
                      strcmp(argv[2], "0") && strcmp(argv[2], "63"))) {
        fprintf(stderr, "usage: setup-host PACK 0|63|plain23|fill23 OUTPUT_PCM\n");
        return 2;
    }
    harness_init();
    mount_course(argv[1]);
    if (argv[2][0]=='f' || argv[2][0]=='p') {
        render_live_show(argv[2][0]=='f',argv[3]);
        return 0;
    }
    check_working_loops();
    render_lesson_22((unsigned)atoi(argv[2]), argv[3]);
    check_capstone_preview();
    return 0;
}

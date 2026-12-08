/* SPDX-License-Identifier: GPL-3.0-only
 * Exercise the course setup dispatcher with the stock 2.8.5 sequencer,
 * project storage and audio engine. Each audio run starts from a fresh process. */
#include "fm1_flash_id.h"
#include "editor_host.c"
#include "course.h"
#include "course2.h"

static int tater_mount;
static const uint8_t *tater_data;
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
    assert(tater_song_ok(tater_data + song_off, song_end - song_off));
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

int main(int argc, char **argv)
{
    if (argc != 4 || (strcmp(argv[2], "0") && strcmp(argv[2], "63"))) {
        fprintf(stderr, "usage: setup-host PACK 0|63 OUTPUT_PCM\n");
        return 2;
    }
    harness_init();
    mount_course(argv[1]);
    check_working_loops();
    render_lesson_22((unsigned)atoi(argv[2]), argv[3]);
    return 0;
}

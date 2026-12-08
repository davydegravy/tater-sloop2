/* SPDX-License-Identifier: GPL-3.0-only
 * Lossless expansion of factory sounds and four stock DSP lookup tables. Called
 * once while both audio and the second core are stopped. No lesson data is used. */
#ifndef TATER_COURSE_ROOM_H
#define TATER_COURSE_ROOM_H

static void tater_expand_kits(void)
{
    uint8_t *arena = (uint8_t *)&DS_KITS;
    unsigned stride = sizeof DS_KITS[0].s;
    tater_unpack_art(arena, TATER_KIT_SOUNDS, sizeof TATER_KIT_SOUNDS);
    /* The LZ4 output is contiguous sound rows. Expand backwards into their
     * final stock struct slots, so overlapping source bytes are consumed first. */
    for (unsigned i = DS_NKITS; i--;) {
        dkit_t *kit = &DS_KITS[i];
        const uint8_t *src = arena + i * stride;
        uint8_t *out = (uint8_t *)&kit->s;
        for (unsigned j = stride; j--;) out[j] = src[j];
        kit->name = TATER_KIT_META[i].name;
        kit->style = TATER_KIT_META[i].style;
        kit->crush = TATER_KIT_META[i].crush;
    }
}

static void tater_expand_table(void *out, unsigned width, unsigned count,
                               const uint32_t seeds[4], const uint8_t *diff)
{
    uint32_t value = seeds[0], d1 = seeds[1], d2 = seeds[2], d3 = seeds[3];
    for (unsigned i = 0; i < count; ++i) {
        if (width == 2) ((uint16_t *)out)[i] = (uint16_t)value;
        else ((uint32_t *)out)[i] = value;
        unsigned nibble = (diff[i / 2u] >> ((i & 1u) * 4u)) & 15u;
        value += d1;
        d1 += d2;
        d2 += d3;
        d3 += (nibble ^ 8u) - 8u;  /* sign extension, arithmetic modulo 2^32 */
    }
}

#define TATER_EXPAND_TABLE(name, count) \
    tater_expand_table(name, sizeof name[0], count, TATER_##name##_SEEDS, TATER_##name##_DIFF)

static void tater_expand_stock_sounds(void)
{
    tater_expand_kits();
    TATER_EXPAND_TABLE(SINE, 257);
    for (unsigned i = 0; i <= 256; ++i) {
        int16_t sample = SINE[i];
        SINE[512 - i] = sample;
        SINE[512 + i] = (int16_t)-sample;
        SINE[1024 - i] = (int16_t)-sample;
    }
    TATER_EXPAND_TABLE(PITCH_OCT, sizeof PITCH_OCT / sizeof PITCH_OCT[0]);
    TATER_EXPAND_TABLE(TANH_Q15, sizeof TANH_Q15 / sizeof TANH_Q15[0]);
    TATER_EXPAND_TABLE(FM6_EXP2, sizeof FM6_EXP2 / sizeof FM6_EXP2[0]);
}

#undef TATER_EXPAND_TABLE
#endif

/* SPDX-License-Identifier: GPL-3.0-only
 * Directories precede the font. Each lesson has a printable title and a bounded
 * stream of (whole record length, behavior length, behavior, scene) records. */
#ifndef TATER_COURSE2_H
#define TATER_COURSE2_H
#include "sequence.h"
#include "scene.h"

static const uint8_t *tc2_lesson(const uint8_t *p, unsigned number)
{
    return p + tc_u16(p + 10 + 2*(number-1));
}

static const uint8_t *tc2_step(const uint8_t *lesson, unsigned number)
{
    const uint8_t *r=lesson+2;
    while (*r++) {}
    while (--number) r+=tc_u16(r);
    return r;
}

static unsigned tc2_song_offset(const uint8_t *p)
{
    return tc_u16(p+4)+tc_u16(p+8);
}

static int tc2_course_ok(const uint8_t *p, unsigned len, int (*fit_supports)(const uint8_t *))
{
    if (len<12 || (memcmp(p,"T2C",3) || (p[3]!='2' && p[3]!='3')) || !p[6] || p[6]>63 || p[7]) return 0;
    unsigned font=tc_u16(p+4), first=10u+2u*p[6];
    if (first>font || tc2_song_offset(p)>len || tc_u16(p+10)!=first) return 0;
    for (unsigned i=0;i<p[6];i++) {
        unsigned at=tc_u16(p+10+2*i), end=i+1u<p[6]?tc_u16(p+12+2*i):font;
        if (end>font || at+4>=end || p[at]!=i+1) return 0;
        unsigned count=p[at+1];
        if (!count || count>127 || !p[at+2]) return 0;
        at+=2;
        while (at<end && p[at]) {
            if (p[at]<32 || p[at]>126) return 0;
            at++;
        }
        if (at++==end) return 0;
        for (unsigned step=0;step<count;step++) {
            if (at+3>end) return 0;
            unsigned size=tc_u16(p+at), behavior=p[at+2];
            if (size<3u+behavior || at+size>end || !(p[3]=='3'?hb_valid3(p+at+3,behavior):hb_valid(p+at+3,behavior)) ||
                (p[3]=='3' && fit_supports && !fit_supports(p+at+3)) ||
                !tater_scene_version_ok(p+at+3+behavior,size-3-behavior,p[3]-'0')) return 0;
            at+=size;
        }
        if (at!=end) return 0;
    }
    return tc_fonts_ok(p+font,tc_u16(p+8));
}
#endif

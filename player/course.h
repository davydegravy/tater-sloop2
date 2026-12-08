/* SPDX-License-Identifier: GPL-3.0-only
 * TATER card records. Font blocks use Teachie Beachie's TPF1 layout. */
#ifndef TATER_COURSE_H
#define TATER_COURSE_H
#include <stdint.h>
static unsigned tc_u16(const uint8_t *p) { return p[0] | (unsigned)p[1] << 8; }
static uint32_t tc_u32(const uint8_t *p) { return tc_u16(p) | (uint32_t)tc_u16(p+2) << 16; }

enum { TC_PRESS=1, TC_HOLD=2, TC_TAP=3, TC_TURN=6 };
static int tc_step_ok(const uint8_t *r, unsigned available)
{
    if (available < 8 || r[0] >= available || r[1] > 1 || r[2] < 1 || r[2] > 2)
        return 0;
    unsigned text = 3u + 3u*r[2];
    if (text >= r[0] || r[r[0]] != 0) return 0;
    for (unsigned i=0; i<r[2]; i++) {
        const uint8_t *m = r+3+3*i;
        int n = (int8_t)m[2];
        if (m[0]==TC_TURN) {
            if (m[1]<41 || m[1]>47 || n==0 || n < -63 || n>63) return 0;
        } else if (n!=1 || !((m[0]==TC_TAP && m[1]>=14 && m[1]<=40) ||
                             ((m[0]==TC_HOLD || m[0]==TC_PRESS) && m[1]<14))) return 0;
    }
    if (r[2]==2 ? (r[3]!=TC_HOLD || r[6]!=TC_TURN) : r[3]==TC_HOLD) return 0;
    for (unsigned i=text;i<r[0];i++)
        if ((r[i]<32 && r[i]!='\n') || r[i]>126) return 0;
    return r[0]<=220;
}
static int tc_font_ok(const uint8_t *p, unsigned len, unsigned bpp)
{
    if (len<6 || p[0]!=95 || p[5]!=bpp || len<6u+8u*p[0]) return 0;
    unsigned bits_len=len-6u-8u*p[0];
    for (unsigned i=0;i<p[0];i++) {
        const uint8_t *g=p+6+8*i;
        if (tc_u16(g+6)+(g[0]*g[1]*bpp+7u)/8u + 1u > bits_len) return 0;
    }
    return 1;
}
static int tc_fonts_ok(const uint8_t *f, unsigned size)
{
    if (size < 8) return 0;
    unsigned middle=tc_u16(f+6);
    return !memcmp(f,"TPF1",4) && tc_u16(f+4)==8 && middle>=8 && middle<=size &&
        tc_font_ok(f+8,middle-8,3) && tc_font_ok(f+middle,size-middle,2);
}
static int tc_course_ok(const uint8_t *p, unsigned len)
{
    if (len<10 || memcmp(p,"T2C1",4) || !p[6] || p[6]>63 || p[7]) return 0;
    unsigned font=tc_u16(p+4), first=8u+2u*p[6];
    if (first>font || font+8>len || tc_u16(p+8)!=first) return 0;
    for (unsigned i=0;i<p[6];i++) {
        unsigned at=tc_u16(p+8+2*i), end=i+1u<p[6]?tc_u16(p+10+2*i):font;
        if (end>font || at+3>=end || p[at]!=i+1 || !p[at+1]) return 0;
        unsigned steps=p[at+1];
        at+=2;
        while (at<end && p[at]) {
            if (p[at]<32 || p[at]>126) return 0;
            at++;
        }
        if (at++==end) return 0;
        for (unsigned s=0;s<steps;s++) {
            if (at>=end || !tc_step_ok(p+at,end-at)) return 0;
            at+=1u+p[at];
        }
        if (at!=end && !(i+1==p[6] && at+1==end && p[at]==0)) return 0;
    }
    return tc_fonts_ok(p+font,len-font);
}
static const uint8_t *tc_lesson(const uint8_t *p,unsigned n)
{
    return p+tc_u16(p+8+2*(n-1));
}
static const uint8_t *tc_step(const uint8_t *lesson,unsigned step)
{
    const uint8_t *r=lesson+2;
    while (*r++) {}
    while (--step) r+=1u+r[0];
    return r;
}
#endif

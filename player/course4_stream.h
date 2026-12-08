/* SPDX-License-Identifier: GPL-3.0-only
 * C4 uses the same lesson offsets, titles, fonts and resource pointer as C2/C3.
 * Include after the base course reader (tc_u16, tc_fonts_ok). Input to tc4_field
 * must have passed tc4_stream_ok and the fit's step validator. */
#ifndef TATER_COURSE4_STREAM_H
#define TATER_COURSE4_STREAM_H
static int tc4_text(const uint8_t *p, const uint8_t *end)
{
    if (p==end) return 0;
    while (p<end) {
        if (*p<32 || *p>126) return 0;
        ++p;
    }
    return 1;
}

static const uint8_t *tc4_field(const uint8_t *step, unsigned tag, unsigned occurrence, unsigned *size)
{
    const uint8_t *end = step + tc_u16(step);
    for (const uint8_t *f = step + 4; f < end; f += 3 + tc_u16(f+1)) {
        if (f[0] == tag && !occurrence--) {
            *size = tc_u16(f+1);
            return f+3;
        }
    }
    *size = 0;
    return 0;
}

typedef int (*tc4_supports_fn)(unsigned tag, const uint8_t *op, unsigned size);

typedef int (*tc4_step_check_fn)(const uint8_t *,unsigned,unsigned,tc4_supports_fn);

static int tc4_stream_ok(const uint8_t *p,unsigned len,tc4_step_check_fn check,tc4_supports_fn supports)
{
    if (len<12 || memcmp(p,"T2C4",4) || !p[6] || p[6]>63 || p[7]) return 0;
    unsigned font=tc_u16(p+4), first=10+2u*p[6];
    if (first>font || tc_u16(p+10)!=first || font+tc_u16(p+8)>len) return 0;
    for (unsigned l=0;l<p[6];l++) {
        unsigned at=tc_u16(p+10+2*l), end=l+1u<p[6]?tc_u16(p+12+2*l):font;
        if (at+4>end || end>font || p[at]!=l+1u) return 0;
        unsigned count=p[at+1], title=at+2;
        if (!count || count>127) return 0;
        for (at=title;at<end && p[at];at++) {}
        if (at==end || !tc4_text(p+title,p+at)) return 0;
        at++;
        for (unsigned step=0;step<count;step++) {
            if (end-at<4) return 0;
            unsigned n=tc_u16(p+at);
            if (n>end-at || !check(p+at,n,count,supports)) return 0;
            at+=n;
        }
        if (at!=end) return 0;
    }
    return tc_fonts_ok(p+font,tc_u16(p+8));
}
#endif

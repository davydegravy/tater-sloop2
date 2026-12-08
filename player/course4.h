/* SPDX-License-Identifier: GPL-3.0-only
 * Full courses use the C2 lesson directory, font and song layout. A step
 * contains its inclusive uint16 length, kind, flags, then {tag,u16 len,data}
 * fields. All pointers returned here refer to a previously validated record. */
#ifndef TATER_COURSE4_H
#define TATER_COURSE4_H
#include "course4_words.h"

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

static int tc4_page_ok(unsigned p)
{
    return p<=35 || p==44 || p==45;
}

static int tc4_text(const uint8_t *p, const uint8_t *end)
{
    if (p==end) return 0;
    while (p<end) {
        if (*p<32 || *p>126) return 0;
        ++p;
    }
    return 1;
}

/* The compact argument schemas are shared with the sender. Every subscript
 * used by the native conditions and setups is checked before the lesson runs. */
static int tc4_op_ok(unsigned tag, const uint8_t *op, unsigned size)
{
    static const char *const setups[]={TC4_SET_ARGS}, *const conditions[]={TC4_CON_ARGS};
    if (!size || !op[0]) return 0;
    const char *shape;
    if (tag==CT_SETUP) {
        if (op[0]>=sizeof(setups)/sizeof(setups[0])) return 0;
        shape=setups[op[0]];
    } else {
        if (op[0]>=sizeof(conditions)/sizeof(conditions[0])) return 0;
        shape=conditions[op[0]];
    }
    const uint8_t *a=op+1, *end=op+size;
    for (;*shape;shape++) {
        unsigned code=(unsigned char)*shape;
        if (code=='S') return a<end && !end[-1] && tc4_text(a,end-1);
        if (code=='C' || code=='L') {
            unsigned skip=code=='C'?1u:2u;
            if ((unsigned)(end-a)<skip || a[0]>16 || a[0]!=(unsigned)(end-a)-skip ||
                (skip==2 && (!a[0] || !a[1] || a[1]>64))) return 0;
            for (a+=skip;a<end;a++) if (*a>3) return 0;
            return 1;
        }
        if (code=='N') {
            if (end-a!=6 || a[0]>CN_RECORDED || a[3]>CM_CHANGED) return 0;
            if (a[1]>(a[0]>=CN_TRK && a[0]<=CN_SOFT ? 3:0)) return 0;
            if (a[0]==CN_VALUE) return a[2]<=41 && a[2]!=32;
            return a[2]<=(a[0]==CN_TRK?CP_ARP_OCTAVE:0);
        }
        if (code=='M' || code=='H') {
            if (end-a<2 || !tc_u16(a)) return 0;
            a+=2;
            continue;
        }
        if (a==end) return 0;
        unsigned x=*a++, max=0;
        switch (code) {
        case 's': case 't': max=3; break;
        case 'b': max=1; break;
        case 'j': max=2; break;
        case 'e': max=6; break;
        case 'a': max=8; break;
        case 'p': max=11; break;
        case 'k': max=13; break;
        case 'd': case 'm': case 'l': max=15; break;
        case 'c': max=19; break;
        case 'v': max=127; break;
        case 'u': max=255; break;
        case 'P': if (!tc4_page_ok(x)) return 0; continue;
        case 'q':
            if (x!=255) max=op[1]==3 ? 15:127;
            else if (tag==CT_SETUP && op[0]==CS_ADD) return 0;
            else continue;
            break;
        case 'i': case 'n':
            if (!x) return 0;
            max=code=='i'?16:64;
            break;
        default: return 0;
        }
        if (x>max) return 0;
    }
    return a==end;
}

static int tc4_ops_ok(unsigned tag,const uint8_t *p,const uint8_t *end,tc4_supports_fn supports)
{
    if (p==end) return 0;
    while (p<end) {
        unsigned n=*p++;
        if (n>(unsigned)(end-p) || !tc4_op_ok(tag,p,n) || (supports && !supports(tag,p,n))) return 0;
        p+=n;
    }
    return 1;
}

static int tc4_answer_ok(const uint8_t *p,const uint8_t *end,unsigned count,tc4_supports_fn supports)
{
    const uint8_t *label=p;
    while (p<end && *p) ++p;
    if (p==end || !tc4_text(label,p)) return 0;
    ++p;
    while (p<end) {
        unsigned n=*p++;
        if (!n || n>(unsigned)(end-p)) return 0;
        switch (*p) {
        case CE_GOTO: if (n!=2 || p[1]>=count) return 0; break;
        case CE_RIGHT: case CE_WRONG: if (n!=1) return 0; break;
        case CE_SETUP: if (!tc4_ops_ok(CT_SETUP,p+1,p+n,supports)) return 0; break;
        default: return 0;
        }
        p+=n;
    }
    return 1;
}

static int tc4_moves_ok(const uint8_t *p,unsigned n)
{
    if (!n || n%3) return 0;
    for (;n;p+=3,n-=3) {
        unsigned op=p[0], id=p[1];
        if (op==CD_TURN) { if (id>6) return 0; }
        else if (op==CD_PAUSE) { if (!id && !p[2]) return 0; }
        else if (p[2] || !((op==CD_PRESS || op==CD_HOLD) ? id<14 :
                           (op==CD_TAP || op==CD_LONG || op==CD_KHOLD) ? id<27 :
                           op==CD_ANY ? (id<27 || id==255) :
                           (op==CD_LETGO || op==CD_IDLE) ? id==0 : op==CD_ANSWER && id<2)) return 0;
    }
    return 1;
}

static int tc4_step_ok(const uint8_t *r,unsigned size,unsigned count,tc4_supports_fn supports)
{
    if (size<4 || r[2]>CK_ECHO || r[3]>3) return 0;
    unsigned seen=0, main_tag=CT_TEXT;
    const uint8_t *field=r+4, *end=r+size;
    while (field<end) {
        if (end-field<3) return 0;
        unsigned tag=*field, n=tc_u16(field+1);
        const uint8_t *p=field+3;
        if (n>(unsigned)(end-p) || !tag || tag>CT_DIAL || (tag!=CT_HINT && (seen&(1u<<tag)))) return 0;
        field=p+n;
        seen|=1u<<tag;
        switch (tag) {
        case CT_TEXT: case CT_HINT: case CT_RIGHTTXT: case CT_WRONGTXT:
            if (!n || !tater_scene_version_ok(p,n,4)) return 0;
            break;
        case CT_LEFT: case CT_RIGHT:
            if (!tc4_answer_ok(p,field,count,supports)) return 0;
            break;
        case CT_DO: case CT_ROBOT:
            if (!tc4_moves_ok(p,n)) return 0;
            break;
        case CT_SETUP: case CT_UNTIL:
            if (!tc4_ops_ok(tag,p,field,supports)) return 0;
            break;
        case CT_PLAY:
            if (!n || !*p++) return 0;
            n--;
            /* fall through */
        case CT_ECHO: case CT_FOLLOW: case CT_LIGHTS:
            if (!n || n>255) return 0;
            while (p<field) if (*p++>=27) return 0;
            break;
        case CT_WAIT:
            if (n!=3 || *p>CW_SONG_END || ((*p<CW_UNTIL || *p==CW_SONG_END) && !!tc_u16(p+1)!=(*p<CW_UNTIL))) return 0;
            break;
        case CT_SILENT: if (n) return 0; break;
        case CT_PAGE: if (n!=1 || !tc4_page_ok(*p)) return 0; break;
        case CT_DIAL: if (n!=2 || p[0]>6 || p[1]>127) return 0; break;
        default: return 0;
        }
    }
    if (seen&(1u<<CT_DIAL)) {
        unsigned gates=(1u<<CT_PAGE)|(1u<<CT_UNTIL);
        if ((seen&gates)!=gates) return 0;
    }
    if (r[2]==CK_SETUP) main_tag=CT_SETUP;
    else if (r[2]==CK_WAIT) main_tag=CT_WAIT;
    else if (r[2]==CK_PLAY) main_tag=CT_PLAY;
    else if (r[2]==CK_ECHO) main_tag=CT_ECHO;
    return !!(seen&(1u<<main_tag));
}

static int tc4_course_ok(const uint8_t *p,unsigned len,tc4_supports_fn supports)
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
            if (n>end-at || !tc4_step_ok(p+at,n,count,supports)) return 0;
            at+=n;
        }
        if (at!=end) return 0;
    }
    return tc_fonts_ok(p+font,tc_u16(p+8));
}
#endif

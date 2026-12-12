/* SPDX-License-Identifier: GPL-3.0-only
 * Optional directory after the C4 fonts. A fit opts in through its own
 * envelope. Only call lookup helpers on the validated, immutable image.
 * All offsets are little-endian and relative to the start of the bank. */
#ifndef TATER_COLLECTION_H
#define TATER_COLLECTION_H

typedef int (*tc_bank_check)(const uint8_t *, unsigned);
static inline const uint8_t *tc_bank_row(const uint8_t *b,unsigned lesson)
{
    return b+5*lesson; /* header: T4B1 and resource count, then one-based rows */
}
static inline const char *tc_bank_label(const uint8_t *b,unsigned lesson,unsigned group)
{
    return (const char *)(b+tc_u16(tc_bank_row(b,lesson)+2*group));
}
static inline const uint8_t *tc_bank_item(const uint8_t *b,unsigned count,
                                          unsigned lesson,unsigned *size)
{
    const uint8_t *off=b+5+5*count+2*tc_bank_row(b,lesson)[4];
    *size=tc_u16(off+2)-tc_u16(off);
    return b+tc_u16(off);
}
/* Jump to the first entry of the next/previous run of a creator or course.
 * SELECT remains in the author's order. Repeated names need no sorting. */
static inline unsigned tc_bank_jump(const uint8_t *b,unsigned count,unsigned lesson,
                                    unsigned group,int change)
{
    int step=change>0?1:-1;
    while (change) {
        unsigned next=lesson;
        do {
            next+=step;
            if (!next || next>count) return lesson;
        } while (tc_bank_label(b,lesson,group)==tc_bank_label(b,next,group));
        if (step<0) while (next>1 && tc_bank_label(b,next-1,group)==tc_bank_label(b,next,group)) next--;
        lesson=next;
        change-=step;
    }
    return lesson;
}
static inline int tc_bank_ok(const uint8_t *b,unsigned n,unsigned count,tc_bank_check check)
{
    if (n<7 || n>65535 || !count || count>63 || memcmp(b,"T4B1",4)) return 0;
    unsigned items=b[4], index=5+5*count, first=index+2*(items+1);
    if (items>count || !!items!=!!check || first>=n || tc_u16(b+index+2*items)!=n) return 0;
    unsigned end=tc_u16(b+index);
    if (end<=first || end>n || b[end-1]) return 0;
    for (unsigned i=first;i<end;i++)
        if (b[i] && (b[i]<32 || b[i]>126)) return 0;
    for (unsigned l=1;l<=count;l++) {
        const uint8_t *row=tc_bank_row(b,l);
        if (items?row[4]>=items:row[4]!=255) return 0;
        for (unsigned j=0;j<4;j+=2) {
            unsigned off=tc_u16(row+j);
            if (off<first || off>=end || (off!=first && b[off-1])) return 0;
            for (unsigned k=0;b[off+k];k++) if (k>=24) return 0;
        }
    }
    for (unsigned i=1;i<=items;i++) {
        unsigned next=tc_u16(b+index+2*i);
        if (next<=end || next>n || !check(b+end,next-end)) return 0;
        end=next;
    }
    return 1;
}
#endif

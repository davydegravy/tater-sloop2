/* SPDX-License-Identifier: GPL-3.0-only
 * Slot operations run in the editor/main context. BEGIN writes an intent mark,
 * and COMMIT publishes the course by writing the validated header last. */
#include "tater_course.h"
#include "tater_course2.h"
#include "course4.h"
#include "collection.h"
static int tater_song_ok(const uint8_t *p, unsigned n);
static int tater_supports_behavior(const uint8_t *b);
static const char tater_fit[]="sloop-2.8.5";
static const uint8_t tater_intent[]="TATER:install:sloop-2.8.5";
static uint8_t tater_header[32];
static uint32_t tater_written;
static int tater_mount=-1, tater_upload=-1;
static const uint8_t *tater_data;
static uint16_t tater_progress_next;
static uint8_t tater_last_lesson;
static void tater_detached(void);
static void tater_mounted(void);
static void tater_guide(unsigned op,const uint8_t *args,unsigned size);

static const uint8_t *tater_bank(void)
{
    return tater_data && tater_mount>=0 && smp_user_xip(tater_mount)[4]==4
        ? tater_data+tc2_song_offset(tater_data) : 0;
}
UI_SMALL static int tater_header_ok(const uint8_t *h)
{
    unsigned n=tc_u32(h+16), at=tc_u32(h+24);
    return !memcmp(h,"T2PK",4) && (h[4]>=1 && h[4]<=4) && !memcmp(h+5,tater_fit,11) &&
        n<=SMP_USER_SIZE-SMP_USER_DATA && at>=10 && at<=n && n-at==1024 && tc_u32(h+28)==1024;
}
static int tater_blank(const uint8_t *p, unsigned len)
{
    while (len--) if (*p++!=255) return 0;
    return 1;
}
static unsigned tater_slot_kind(unsigned slot)
{
    const uint8_t *p=smp_user_xip(slot);
    if (tater_mount==(int)slot) return 1;
    if (!memcmp(p+256,tater_intent,sizeof tater_intent) &&
        tc_u32(p)!=SMP_USER_MAGIC) return 2; /* Includes a torn final header. */
    return tater_blank(p,SMP_USER_SIZE)?0:3;
}
UI_SMALL static int tater_valid_image(const uint8_t *h,const uint8_t *p,int installing)
{
    if (!tater_header_ok(h)) return 0;
    unsigned at=tc_u32(h+24);
    if (h[4]>=2 && p[3]!='4') return 0;
    if (p[3]!='1') {
        if (p[3]=='4') { if (!tc4_course_ok(p,at,0)) return 0; }
        else if (!tc2_course_ok(p,at,tater_supports_behavior)) return 0;
        unsigned off=tc2_song_offset(p);
        if (h[4]==4) {
            if (!tc_bank_ok(p+off,at-off,p[6],tater_song_ok)) return 0;
        } else if (!tater_song_ok(p+off,at-off)) return 0;
    } else if (!tc_course_ok(p,at)) return 0;
    if (installing)
        return tater_blank(p+at,1024) && st_crc32(p,at+1024)==tc_u32(h+20);
    uint32_t c=~st_crc32(p,at);
    for (unsigned i=0;i<1024;i++) {
        c^=255u;
        for (unsigned b=0;b<8;b++) c=(c>>1)^((0u-(c&1u))&0xedb88320u);
    }
    return ~c==tc_u32(h+20);
}
static uint8_t tater_record(unsigned lesson)
{
    for (unsigned v=15;v<256;v++) {
        unsigned n=0;
        for (unsigned b=v;b;b&=b-1) n++;
        if (n==4 && !--lesson) return (uint8_t)v;
    }
    return 255;
}
UI_SMALL static void tater_find_course(void)
{
    if (!flash_ok || tater_data) return;
    for (unsigned k=0;k<SMP_USER_SLOTS;k++) {
        const uint8_t *h=smp_user_xip(k), *data=h+SMP_USER_DATA;
        if (!tater_valid_image(h,data,0)) continue;
        tater_mount=(int)k;
        tater_data=data;
        tater_last_lesson=0;
        const uint8_t *p=data+tc_u32(h+24);
        for (tater_progress_next=0;tater_progress_next<1024;tater_progress_next++) {
            unsigned v=p[tater_progress_next];
            if (v==255) break;
            for (unsigned l=1;l<=data[6];l++)
                if (tater_record(l)==v) { tater_last_lesson=(uint8_t)l; break; }
        }
        tater_mounted();
        return;
    }
}
static void tater_remember(unsigned lesson)
{
    if (tater_mount<0 || tater_last_lesson==lesson || tater_progress_next>=1024) return;
    const uint8_t *h=smp_user_xip(tater_mount);
    uint32_t off=SMP_USER_DATA+tc_u32(h+24)+tater_progress_next;
    uint8_t rec=tater_record(lesson);
    if (fl_write(ed_smp_slot(tater_mount)+off,&rec,1)) return;
    ed_smp_inval(tater_mount);
    if (h[off]!=255) tater_progress_next++;
    if (h[off]==rec) tater_last_lesson=(uint8_t)lesson;
}
static void tater_forget_slot(unsigned k)
{
    if (tater_upload==(int)k) tater_upload=-1;
    if (tater_mount!=(int)k) return;
    tater_mount=-1;
    tater_data=0;
    tater_last_lesson=0;
    tater_detached();
}
static int tater_transfer(unsigned op,const uint8_t *a,unsigned n)
{
    if (!flash_ok || !n || a[0]>=SMP_USER_SLOTS) return 1;
    unsigned k=*a++, off=ed_smp_slot(k), took;
    n--;
    if (op==3) {
        uint8_t h[32];
        if (n!=37 || ed_unpack7(a,n,h,32)!=32 || !tater_header_ok(h)) return 2;
        if (tater_slot_kind(k)==3 || ed_smp_open[k] || (tater_upload>=0 && tater_upload!=(int)k) ||
            (tater_mount>=0 && tater_mount!=(int)k)) return 3;
        if (ed_smp_erase(k,0)) return 4;
        memcpy(ed_smp_buf,tater_intent,sizeof tater_intent);
        if (fl_write(off+256,ed_smp_buf,sizeof tater_intent)) return 4;
        ed_smp_inval(k);
        if (memcmp(smp_user_xip(k)+256,tater_intent,sizeof tater_intent)) return 4;
        memcpy(tater_header,h,32);
        tater_upload=k;
        tater_written=0;
        return 0;
    }
    if (tater_upload!=(int)k) return 3;
    unsigned size=tc_u32(tater_header+16);
    if (op==4) {
        if (n<5) return 1;
        unsigned at=a[0]|a[1]<<7|a[2]<<14;
        unsigned len=size-tater_written;
        if (len>256) len=256;
        if (!len || at!=tater_written || (at&255) || n-3!=len+(len+6)/7 ||
            ed_unpack7(a+3,n-3,ed_smp_buf,256)!=len) return 1;
        off+=SMP_USER_DATA+at;
        if (!(off&4095) && fl_erase4k_quiet(off,&took)) return 4;
        if (fl_write(off,ed_smp_buf,len)) return 4;
        tater_written+=len;
        return 0;
    }
    if (n || tater_written!=size) return 1;
    ed_smp_inval(k);
    const uint8_t *base=smp_user_xip(k);
    if (!tater_valid_image(tater_header,base+SMP_USER_DATA,1)) return 5;
    if (fl_write(ed_smp_slot(k),tater_header,32)) return 4;
    ed_smp_inval(k);
    if (memcmp(base,tater_header,32)) return 4;
    tater_upload=-1;
    tater_find_course();
    return tater_mount==(int)k?0:5;
}
static void tater_command(const uint8_t *a,unsigned n)
{
    if (!n) { ed_b(127); ed_b(1); return; }
    unsigned op=*a++; n--;
    ed_b(op);
    if (op==0 && !n) { ed_b(0); ed_b(1); ed_str(tater_fit,11); }
    else if (op==14 && !n) { ed_b(0); ed_b(1); ed_b(2); ed_b(3); ed_b(4); ed_b(0x40); ed_b(0x41); ed_b(0x42); } /* v4 selects independent lesson scores. */
    else if (op==2 && !n) {
        ed_b(flash_ok?0:4);
        if (flash_ok) for (unsigned k=0;k<SMP_USER_SLOTS;k++) ed_b(tater_slot_kind(k));
    } else if (op>=3 && op<=5) ed_b(tater_transfer(op,a,n));
    else tater_guide(op,a,n);
}

/* SPDX-License-Identifier: GPL-3.0-only
 * Host-only display design experiment for the pinned SLOOP 2.8.5 source. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void lcd_sync(void);
static void lcd_blit(uint32_t, uint32_t, uint32_t, uint32_t, const uint16_t *);
#define __attribute__(x) /* SLOOP's host font test removes target linker attributes too. */
#include "gfx.c"
#undef __attribute__
static uint32_t st_crc32(const void *p, uint32_t n) { (void)p; (void)n; abort(); }

enum { SIDE = 240 };
typedef struct { int x, y, w, h; } Rect;
static uint16_t display[SIDE][SIDE];
static const uint16_t *pending_pixels;
static Rect pending_window;
static bool monitor_stock, hit, detect_hits = true, clear_old = true;
static bool literal_black;
static int overlay_paints, overlay_bands;
static Rect visible;
static int revision;
static const uint16_t paper = RGB(255,203,164), ink = RGB(150,0,0);
static const Rect none = {0,0,0,0};
static const Rect widgets[] = {{3,4,156,32}, {14,105,186,33}, {18,201,158,29}};
static uint16_t contents[] = {0x0423, 0x374D, 0x943D};

static bool present(Rect r) { return r.w > 0 && r.h > 0; }
static bool inside(Rect r, int x, int y) {
    return x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h;
}
static bool overlap(Rect a, Rect b) {
    return present(a) && present(b) && a.x < b.x + b.w && b.x < a.x + a.w
        && a.y < b.y + b.h && b.y < a.y + a.h;
}
static bool encloses(Rect a, Rect b) {
    return present(a) && present(b) && a.x <= b.x && a.y <= b.y
        && a.x + a.w >= b.x + b.w && a.y + a.h >= b.y + b.h;
}
static bool equal(Rect a, Rect b) {
    return a.x==b.x && a.y==b.y && a.w==b.w && a.h==b.h;
}

/* Defer copying the DMA source until sync so the real cv_begin must protect it. */
static void lcd_sync(void) {
    if (!pending_pixels) return;
    Rect r = pending_window;
    for (int y=0; y<r.h; y++)
        for (int x=0; x<r.w; x++)
            display[r.y+y][r.x+x] = swap16(pending_pixels[y*r.w+x]);
    pending_pixels = NULL;
}
static void window_opened(Rect r) {
    if (detect_hits && monitor_stock && overlap(visible,r)) hit = true;
}
static void lcd_blit(uint32_t x, uint32_t y, uint32_t w, uint32_t h, const uint16_t *px) {
    lcd_sync();
    pending_window = (Rect){(int)x,(int)y,(int)w,(int)h};
    assert(x+w <= SIDE && y+h <= SIDE);
    window_opened(pending_window);
    pending_pixels = px;
}
static void solid_window(Rect r, uint16_t color) {
    lcd_sync();
    window_opened(r);
    for (int y=r.y; y<r.y+r.h; y++)
        for (int x=r.x; x<r.x+r.w; x++)
            display[y][x] = color;
}
static int glyph_y(Rect r) { return r.h==SIDE ? 113 : 4; }

/* This probe uses SLOOP's genuine native font raster and independent expected
 * pixels below. The portable packed Google Sans decoder is outside its scope. */
static void paint(Rect r) {
    overlay_paints++;
    for (int by=0; by<r.h; by+=120) {
        int height = r.h-by > 120 ? 120 : r.h-by;
        cv_begin((uint32_t)r.w,(uint32_t)height,paper);
        cv_oy = -by;
        cv_rect(0,0,2,r.h,ink);
        cv_rect(2,r.h-3,r.w-2,3,ink);
        cv_rect(r.w-8,2,5,r.h-4,revision&1 ? C_WHITE : ink);
        cv_text(14,glyph_y(r),&FONT_S,"PRESS",ink);
        cv_oy = 0;
        cv_blit((uint32_t)r.x,(uint32_t)(r.y+by));
        overlay_bands++;
    }
}
static void stock_widget(int i) {
    Rect r=widgets[i];
    if (i==0) { solid_window(r,contents[i]); return; }
    cv_begin(r.w,r.h,contents[i]);
    cv_blit(r.x,r.y);
}

/* Equivalent to pre-stock, stock, post-stock calls in the proposed normal UI frame. */
static void frame(Rect next, int next_revision, int changed_widgets) {
    Rect old=visible;
    bool geometry=!equal(old,next), changed=geometry || next_revision!=revision;
    visible=next;
    revision=next_revision;
    bool restore=present(old) && geometry && !encloses(next,old);
    if (restore && clear_old) solid_window(old,literal_black ? 0 : C_BLACK);
    hit=false;
    monitor_stock=true;
    for (int i=0; i<3; i++)
        if (restore || (changed_widgets & (1<<i))) stock_widget(i);
    monitor_stock=false;
    if (present(next) && (changed || hit)) paint(next);
}

static bool stock_font_ink(int x, int y) {
    const char *s="PRESS";
    int pen=14;
    if (y<0 || y>=FONT_S.h) return false;
    for (;*s;s++) {
        unsigned g=(unsigned)*s-FONT_S.first;
        int local=x-pen+FONT_S.pad;
        if (local>=0 && local<FONT_S.bw[g]) {
            unsigned bit=(unsigned)y*FONT_S.bw[g]+(unsigned)local;
            if ((FONT_S.data[FONT_S.off[g]+bit/8]>>(7-bit%8)) & 1u) return true;
        }
        pen+=FONT_S.adv[g];
    }
    return false;
}
/* The oracle has no bands, caches, DMA, or damage tracking. Determine every
 * physical pixel directly from the current model. */
static uint16_t expected(int x,int y) {
    if (inside(visible,x,y)) {
        x-=visible.x;
        y-=visible.y;
        if (x>=visible.w-8 && x<visible.w-3 && y>=2 && y<visible.h-2)
            return revision&1 ? C_WHITE : ink;
        if (x<2 || (x>=2 && y>=visible.h-3)) return ink;
        if (stock_font_ink(x,y-glyph_y(visible))) return ink;
        return paper;
    }
    for (int i=0;i<3;i++) if (inside(widgets[i],x,y)) return contents[i];
    return C_BLACK;
}
static int different(void) {
    int total=0;
    lcd_sync();
    for (int y=0;y<SIDE;y++)
        for (int x=0;x<SIDE;x++)
            if (display[y][x] != expected(x,y)) total++;
    return total;
}
static void check(const char *label, int expected_paints) {
    int diff=different();
    printf("%s: %d mismatches, %d lesson paints\n",label,diff,overlay_paints);
    if(diff) {
        int n=0;
        for (int y=0;y<SIDE&&n<10;y++) for (int x=0;x<SIDE&&n<10;x++)
            if (display[y][x]!=expected(x,y)) {
                printf("(%d,%d) got %04x want %04x\n",x,y,display[y][x],expected(x,y)); n++;
            }
    }
    assert(diff==0 && overlay_paints==expected_paints);
}
int main(void) {
    const Rect top={0,0,240,39}, corner={0,0,71,26}, bottom={0,189,240,51};
    const Rect full={0,0,240,240};
    /* Stock palette_set sets C_BLACK to this theme's chosen background. */
    theme_valid=theme_on=1;
    theme.bg=RGB(24,52,80);
    theme.hi=RGB(255,255,234);
    palette_set(0);
    assert(C_BLACK!=0);
    solid_window(full,C_BLACK);
    frame(none,0,7); check("stock baseline",0);
    frame(top,1,0); check("open strip",1);
    contents[2]^=0xabcd; frame(top,1,4); check("outside-only stock blit",1);
    contents[0]^=0x4321; frame(top,1,1); check("intersecting stock fill",2);
    frame(top,2,0); check("changed controls in same strip",3);
    frame(corner,2,0); check("shrink to corner",4);
    frame(bottom,2,0); check("move to bottom",5);
    contents[2]^=0xbeef; frame(bottom,2,4); check("intersecting stock blit",6);
    frame(none,2,0); check("dismiss over changed page and gaps",6);
    int before=overlay_bands;
    frame(full,3,0); check("full card across y=120",7);
    assert(overlay_bands==before+2);
    frame(none,3,0); check("dismiss full card",7);

    /* Turn off just one behavior at a time and make sure the oracle notices. */
    frame(top,4,0);
    detect_hits=false;
    contents[0]^=0x7777;
    frame(top,4,1);
    int lost=different();
    assert(lost>0);
    detect_hits=true;
    frame(none,4,0);
    frame(full,5,0);
    clear_old=false;
    frame(none,5,0);
    int stale=different();
    assert(stale>0);
    solid_window(full,C_BLACK);
    clear_old=true;
    frame(none,5,7);
    frame(bottom,6,0);
    literal_black=true;
    frame(none,6,0);
    int wrong_background=different();
    assert(wrong_background>0);
    printf("negative controls: missed damage %d, missed clear %d, hardcoded black %d mismatched pixels\n",
            lost,stale,wrong_background);
    return 0;
}

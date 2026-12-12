/* SPDX-License-Identifier: GPL-3.0-only
 * Included after SLOOP's input, display, panel and UI in its single unit. */
#include "tater_start_card.h"

#define TATER_PAPER RGB(0xff, 0xcb, 0xa4)
#define TATER_INK   RGB(0x96, 0x00, 0x00)
static enum tater_start_view tater_view;
static uint8_t tater_arm_after_paint;

#ifdef TATER_COURSE_H
#include "tater_font.h"
#endif
#include "tater_scene.h"
#ifdef TATER_COURSE_H
#include "tater_lesson.h"
#endif

UI_SMALL static void tater_center_line(int y, int large, const char *text)
{
#ifdef TATER_COURSE_H
    if (tater_data) { tater_font_line(120,y,large,text,str_len(text)); return; }
#endif
    const felucca_font_t *font = large ? &FONT_L : &FONT_S;
    if (y + cv_oy < (int)cv_h && y + cv_oy + font->h > 0)
        cv_text((240 - text_w(font, text)) / 2, y, font, text, TATER_INK);
}

#include "tater_title_bits.h"

/* The stock font uppercases letters. Bake just the title so it looks the
 * same before and after lessons are installed, including across the LCD seam. */
UI_SMALL static void tater_brand(void)
{
    for (int y=0; y<TATER_TITLE_H; ++y) {
        int py=(240-TATER_TITLE_H)/2+y;
        if (py+cv_oy<0 || py+cv_oy>=(int)cv_h) continue;
        const uint8_t *row=tater_title_bits+y*((TATER_TITLE_W+7)/8);
        for (int x=0; x<TATER_TITLE_W; ++x)
            if (row[x/8] & (128u >> (x%8)))
                cv_pset(120-TATER_TITLE_W/2+x,py,TATER_INK);
    }
}

/* The optional stock splash remains in the pinned firmware. */
#ifndef TATER_USE_STOCK_SPLASH
UI_SMALL static void sloop_splash(void)
{
    for (int top=0; top<240; top+=120) {
        cv_begin(240,120,TATER_PAPER);
        cv_oy=-top;
        tater_brand();
        cv_oy=0;
        cv_blit(0,top);
    }
}

#endif

/* Bottom answers use the same geometry as the original lesson cards. Only
 * the printed control name is framed. The caption aligns to the outer edge. */
UI_SMALL static void tater_choice(int right, const char *label)
{
    if (cv_oy == 0) return;
    const char *control = right ? "OCT+" : "OCT-";
    int name_w = text_w(&FONT_S, control), label_w = text_w(&FONT_S, label);
    int cap = FONT_S.h;
#ifdef TATER_COURSE_H
    if (tater_data) {
        const uint8_t *font = tater_font(0);
        name_w = tater_text_width(font, control, 4);
        label_w = tater_text_width(font, label, str_len(label));
        cap = font[3];
    }
#endif
    int x = right ? 220 - name_w : 12;
    int label_x = right ? 228 - label_w : 12;
    tater_frame(x, 188, name_w + 8, cap + 8, 0);
#ifdef TATER_COURSE_H
    if (tater_data) {
        tater_font_line(x + 4 + name_w / 2, 192, 0, control, 4);
        tater_font_line(label_x + label_w / 2, 216, 0, label, str_len(label));
        return;
    }
#endif
    cv_text(x + 4, 192, &FONT_S, control, TATER_INK);
    cv_text(label_x, 216, &FONT_S, label, TATER_INK);
}

UI_SMALL static void tater_open(void)
{
#ifdef TATER_COURSE_H
    tater_map_panel();
    tater_find_course();
    tater_install_view(TATER_WELCOME,0);
#else
    uint32_t mask = (1u << panel.btn[B_OCTDN]) | (1u << panel.btn[B_OCTUP]);
    tater_capture = mask;
    tater_point_buttons = mask;
    tater_view = TATER_WELCOME;
    tater_cover_page = tater_visible = tater_arm_after_paint = 1;
    tater_dirty_bands = 3;
#endif
}

UI_SMALL static void tater_before_draw(void)
{
    uint32_t answer = tater_answer;
#ifdef TATER_COURSE_H
    if (tater_view==TATER_LAST_LESSON) {
        if (!tater_arm_after_paint && fm1_ms-tater4.since>=2500u) tater_detached();
        return;
    }
    if (tater_view==TATER_LESSON_SELECT) tater4_select_turns();
    if (tater_view==TATER_STEP) {
        if (tater4.step) {
            uint32_t both=(1u<<panel.btn[B_OCTDN])|(1u<<panel.btn[B_OCTUP]);
            if (((fm1_in.buttons|tater_owned)&both)==both) {
                if (!tater4.oct_since) tater4.oct_since=fm1_ms;
                else if (fm1_ms-tater4.oct_since>=1500) {
                    if (song.playing) transport_req=2;
                    tater4_menu(TATER_LESSON_OPENING,tater_lesson_no); return;
                }
            } else tater4.oct_since=0;
        }
        tater_tick_lesson();
        return;
    }
#endif
    if (!answer)
        return;
    tater_answer = 0; /* The interrupt disarmed the prompt when it posted this choice. */
#ifdef TATER_COURSE_H
    tater_view_answer(answer);
#else
    if (answer & (1u << panel.btn[B_OCTDN])) {
        tater_capture = 0; /* A held button stays in tater_owned until released. */
        tater_cover_page = tater_visible = 0;
        tater_view = TATER_CLOSED;
        lcd_fill(0, 0, 240, 240, C_BLACK);
        ui.force = 1;
    } else {
        tater_view = TATER_NO_COURSE;
        tater_point_buttons = 1u << panel.btn[B_OCTDN];
        tater_arm_after_paint = 1;
        tater_dirty_bands = 3;
    }
#endif
}

#ifdef TATER_COURSE_H
/* The same packed font contains the two-way turn symbol used in lesson text. */
UI_SMALL static void tater_select_hint(int y)
{
    /* A space on each side supplies the frame padding. Draw the whole
     * hint with one font pass and use the loaded font for all geometry. */
    const uint8_t *font=tater_font(0);
    const char *hint="< Turn  SELECT |  >";
    int x=120-tater_text_width(font,hint,19)/2;
    tater_frame(x+tater_text_width(font,hint,7),y-4,tater_text_width(font,hint+7,10),font[3]+8,0);
    tater_center_line(y,0,hint);
}

UI_SMALL static void tater_heading(int y,const char *label)
{
    const uint8_t *font=tater_font(0);
    int width=tater_text_width(font,label,str_len(label));
    tater_center_line(y,0,label);
    cv_rect(120-width/2,y+font[3]+3,width,2,TATER_INK);
}

/* Use word boundaries for long lesson titles. One long word still fits by
 * advancing at the last glyph that fits inside the card's side margins. */
UI_SMALL static void tater_lesson_title(const char *title,int y)
{
    int collection=tater_bank()!=0;
    int large=!collection || tater_text_width(tater_font(1),title,str_len(title))<=315;
    const uint8_t *font=tater_font(large);
    while (*title && y+font[3]<(collection?156:186)) {
        unsigned n=0, space=0, width=0;
        while (title[n]) {
            width+=font[6+8*((unsigned char)title[n]-32)+4];
            if (width>212) break;
            if (title[n]==' ') space=n;
            n++;
        }
        if (title[n] && title[n]!=' ' && space) n=space;
        if (!n) n=1;
        tater_font_line(120,y,large,title,n);
        title+=n;
        while (*title==' ') title++;
        y+=large?36:24;
    }
}

/* Three visible rows. Keep the cursor in the middle while scrolling. */
UI_SMALL static void tater_browse(const uint8_t *bank)
{
    unsigned first=clamp((int)browse.index-1,0,browse.count>3?browse.count-3:0);
    tater_center_line(13,1,tc_menu_title(&browse));
    tater_select_hint(54);
    for (unsigned i=first;i<browse.count && i<first+3;i++) {
        int y=86+35*(i-first);
        const char *s=tc_menu_label(&browse,bank,i);
        if (i==browse.index) {
            for (int j=0;j<9;j++) {
                int d=(8-j)*3/4;
                cv_rect(15+j,y+6-d,1,2*d+1,TATER_INK);
            }
        }
        unsigned len=str_len(s);
        const uint8_t *font=tater_font(0);
        while (tater_text_width(font,s,len)>161) len--;
        tater_font_line(34+tater_text_width(font,s,len)/2,y,0,s,len);
        if (browse.page) {
            char total[4];
            fmt_int(total,browse.row[i].count);
            unsigned n=str_len(total);
            tater_font_line(222-(tater_text_width(font,total,n)+1)/2,y,0,total,n);
        }
    }
    tater_choice(0,browse.page?"Back":"Home");
    tater_choice(1,"Open");
}

UI_SMALL static void tater_draw_lesson(void)
{
    if (tater_view==TATER_LAST_LESSON) {
        tater_center_line(57,1,"That was");
        tater_center_line(93,1,"the last");
        tater_center_line(129,1,"lesson.");
        return;
    }
    if (tater_view==TATER_OVERVIEW) {
        if (tater_data[6]==30 && !tater_bank()) {
            tater_heading(18,"30 lessons in 4 parts");
            tater_center_line(41,0,"1-7: Your first beat");
            tater_center_line(64,0,"8-15: Notes and chords");
            tater_center_line(87,0,"16-23: Effects and sound");
            tater_center_line(110,0,"24-30: Make a song");
            tater_center_line(141,0,"Each lesson teaches");
            tater_center_line(164,0,"one part of SLOOP.");
        } else tater_center_line(76,1,"Lessons");
        tater_choice(0,"Lessons"); tater_choice(1,"Begin");
        return;
    }
    if (tater_view==TATER_LESSON_SELECT || tater_view==TATER_LESSON_OPENING || tater_view==TATER_DONE) {
        char label[24]="Lesson ";
        fmt_int(label+7,tater_lesson_no);
        if (tater_full_course_menu()) {
            const char *title=(const char *)tc2_lesson(tater_data,tater_lesson_no)+2;
            if (tater_view==TATER_DONE) {
                tater_heading(75,label);
                tater_center_line(103,1,"Done");
                if (tater_text_width(tater_font(0),title,str_len(title))<=212)
                    tater_center_line(147,0,title);
                tater_choice(0,"Replay"); tater_choice(1,"Next");
            } else {
                int list=tater_view==TATER_LESSON_SELECT;
                const uint8_t *bank=tater_bank();
                if (list && bank && browse.page!=TC_MENU_LESSONS) {
                    tater_browse(bank);
                    return;
                }
                if (list) tater_select_hint(18);
                if (bank) {
                    const char *course=tc_bank_label(bank,tater_lesson_no,1);
                    const char *author=tc_bank_label(bank,tater_lesson_no,0);
                    char line[32];
                    fmt_int(line,tater_lesson_no);
                    unsigned n=str_len(line);
                    line[n++]='.'; line[n++]=' ';
                    str_cpy(line+n,course,sizeof line-n);
                    tater_center_line(46,0,tater_text_width(tater_font(0),line,str_len(line))<=216?line:course);
                    if (*author) {
                        str_cpy(line,"by ",sizeof line);
                        str_cpy(line+3,author,sizeof line-3);
                        tater_center_line(158,0,tater_text_width(tater_font(0),line,str_len(line))<=216?line:author);
                    }
                    tater_lesson_title(title,72);
                } else {
                    tater_heading(list?52:30,label);
                    tater_lesson_title(title,list?80:60);
                }
                tater_choice(0,list?(bank?"Back":"Home"):"Lessons"); tater_choice(1,"Begin");
            }
        } else {
            tater_center_line(55,1,label);
            tater_center_line(98,1,"complete");
            tater_choice(0,"Just play");
            tater_choice(1,tater_mode==1 && tater_lesson_no<tater_data[6]?"Next lesson":"Continue");
        }
        return;
    }
    if (tater4.step && tater4.notice) {
        switch (tater4.notice) {
        case C4_WRONG_LANE:
            tater_center_line(8,0,"Another drum is picked.");
            tater_center_line(31,0,"Tap the blinking key."); break;
        case C4_STUCK: case C4_MOVE_ON:
            tater_center_line(67,0,"Need a hand?");
            tater_center_line(101,0,tater4.notice==C4_MOVE_ON?"Continue to the next step?":"I can do this step for you.");
            tater_choice(0,"Keep trying"); tater_choice(1,tater4.notice==C4_MOVE_ON?"Move on":"Show me"); break;
        case C4_NOT_YET: tater_center_line(96,1,"Not yet."); break;
        case C4_YES: tater_center_line(96,1,"Yes."); break;
        case C4_NO: tater_center_line(96,0,"Not quite."); break;
        }
        return;
    }
    if (tater_behavior || tater4.step) {
        if (tater_scene) tater_scene_draw(tater_scene,tater_scene_size);
        return;
    }
    const uint8_t *rec=tater_prompt;
    char heading[16]="Step ";
    fmt_int(heading+5,tater_step_no);
    tater_center_line(28,1,heading);
    const char *s=(const char *)rec+3+3*rec[2];
    for (int y=86;*s;y+=26) {
        unsigned len=0;
        while (s[len] && s[len]!='\n') len++;
        if (tater_data) tater_font_line(120,y,0,s,len);
        else {
            char line[32];
            unsigned n=len<sizeof(line)-1?len:sizeof(line)-1;
            memcpy(line,s,n); line[n]=0;
            tater_center_line(y,0,line);
        }
        s+=len;
        if (*s) s++;
    }
}
#endif

UI_SMALL static void tater_after_draw(void)
{
    uint8_t bands = tater_dirty_bands;
    if (!tater_visible || !bands)
        return;
    tater_cover_page = 0; /* Only the overlay's own draw may cover it. */
    for (int band = 0; band < 2; band++) {
        if (!(bands & (1u << band)))
            continue;
        unsigned end=120u*(band+1u), top=120u*band;
        if (top<tater_overlay_top) top=tater_overlay_top;
        if (end>tater_overlay_end) end=tater_overlay_end;
        if (end<=top) continue;
        cv_begin(tater_overlay_width,end-top,TATER_PAPER);
        cv_oy=-(int)top;
#ifdef TATER_COURSE_H
        if (tater_view==TATER_STEP || tater_view==TATER_DONE || tater_view>=TATER_LESSON_SELECT) tater_draw_lesson();
        else if (tater_view==TATER_SETUP_ERROR) {
            tater_center_line(75,0,"Could not load the song");
            tater_choice(0,"Just play");
        } else if (tater_view==TATER_WELCOME && tater_mode==2) {
            tater_center_line(80,0,"Computer connected");
            tater_choice(0,"Just play");
        } else
#endif
        tater_start_card(tater_view);
        cv_oy = 0;
        cv_blit(0,top);
    }
    tater_cover_page = 1; /* Protect it between frames, including stock input handling. */
    tater_dirty_bands = 0; /* Our own LCD windows have just repainted these rows. */
    if (tater_arm_after_paint) {
        lcd_sync();
        tater_arm_after_paint = 0;
#ifdef TATER_COURSE_H
        if (tater_view==TATER_LAST_LESSON) tater4.since=fm1_ms;
        else if (tater_view==TATER_STEP) {
            if (tater_setup_pending) {
                tater_arm_after_paint=1;
                return;
            }
            if (tater4.step) tater4_begin();
            else if (tater_behavior) tater_perform_begin(tater_behavior);
            tater_listening=1;
        }
        else
#endif
        {
            tater_armed = tater_point_buttons;
#ifdef TATER_COURSE_H
            if (tater_view==TATER_LESSON_SELECT) tater_listening=1;
#endif
        }
    }
}

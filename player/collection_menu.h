/* SPDX-License-Identifier: GPL-3.0-only
 * Browse a validated T4B1 bank without changing its lesson order or numbers.
 * Include collection.h first. Keep this state per player, outside the audio loop.
 * The fit owns the display, input capture, mounting and starting lessons. */
#ifndef TATER_COLLECTION_MENU_H
#define TATER_COLLECTION_MENU_H

enum { TC_MENU_ROOT, TC_MENU_COURSES, TC_MENU_CREATORS, TC_MENU_LESSONS };
typedef struct {
    uint8_t page, index, count, tab;
    uint8_t author, course;  /* first matching lesson, or 0 for no filter */
    struct { uint8_t number, count; } row[63];
} tc_menu;

static inline void tc_menu_init(tc_menu *m)
{
    m->page=m->index=m->tab=m->author=m->course=0;
    m->count=3;
}

/* The assembler interns labels. Use those identities even for nonadjacent
 * lessons by one creator. Put the uncredited group after named creators. */
static void tc_menu_list(tc_menu *m,const uint8_t *b,unsigned n,unsigned page,unsigned focus)
{
    m->page=page;
    m->index=m->count=0;
    unsigned other=0, unnamed=0;
    unsigned group=page==TC_MENU_COURSES;
    for (unsigned i=1;i<=n;i++) {
        if (m->author && tc_bank_label(b,m->author,0)!=tc_bank_label(b,i,0)) continue;
        if (m->course && tc_bank_label(b,m->course,1)!=tc_bank_label(b,i,1)) continue;
        unsigned j=m->count;
        if (page!=TC_MENU_LESSONS) {
            const char *name=tc_bank_label(b,i,group);
            if (!group && !*name) {
                if (!other) other=i;
                unnamed++;
                continue;
            }
            for (j=0;j<m->count;j++)
                if (tc_bank_label(b,m->row[j].number,group)==name) break;
        }
        if (j==m->count) {
            m->row[j].number=i;
            m->row[j].count=0;
            m->count++;
        }
        m->row[j].count++;
        if (i==focus) m->index=j;
    }
    if (other) {
        if (focus==other) m->index=m->count;
        m->row[m->count].number=other;
        m->row[m->count++].count=unnamed;
    }
}

static inline void tc_menu_turn(tc_menu *m,int change)
{
    int i=m->index+change;
    m->index=i<0?0:i>=m->count?m->count-1:i;
}

/* Return true only at a boundary: Back exits to Home, Open begins a lesson.
 * Entering a list never loads music or persists the selection. */
static int tc_menu_press(tc_menu *m,const uint8_t *b,unsigned n,unsigned focus,int back)
{
    unsigned page=m->page;
    if (back) {
        if (!page) return 1;
        if (m->course) {
            focus=m->course;
            m->course=0;
            page=TC_MENU_COURSES;
        } else if (m->author) {
            focus=m->author;
            m->author=0;
            page=TC_MENU_CREATORS;
        } else {
            m->index=m->tab;
            m->count=3;
            m->page=TC_MENU_ROOT;
            return 0;
        }
    } else if (!page) {
        m->tab=m->index;
        page=m->tab?m->tab:TC_MENU_LESSONS;
        if (m->tab) focus=0;
    } else {
        if (page==TC_MENU_LESSONS) return 1;
        unsigned selected=m->row[m->index].number;
        if (page==TC_MENU_CREATORS) {
            m->author=selected;
            tc_menu_list(m,b,n,TC_MENU_COURSES,0);
            if (m->count>1) return 0;
        } else m->course=selected;
        page=TC_MENU_LESSONS;
    }
    tc_menu_list(m,b,n,page,focus);
    return 0;
}

static inline unsigned tc_menu_lesson(const tc_menu *m,unsigned fallback)
{
    return m->page==TC_MENU_LESSONS ? m->row[m->index].number : fallback;
}

static inline const char *tc_menu_title(const tc_menu *m)
{
    static const char *const titles[]={"Lessons","Courses","Creators","Lessons"};
    return titles[m->page];
}

static inline const char *tc_menu_label(const tc_menu *m,const uint8_t *b,unsigned i)
{
    static const char *const tabs[]={"All lessons","Browse by course","Browse by creator"};
    if (!m->page) return tabs[i];
    const char *name=tc_bank_label(b,m->row[i].number,m->page==TC_MENU_COURSES);
    return *name?name:"Other lessons";
}
#endif

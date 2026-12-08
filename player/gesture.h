/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef TATER_GESTURE_H
#define TATER_GESTURE_H
typedef struct { int turns; unsigned down; } tc_gesture;
static int tc_feed(tc_gesture *g,const uint8_t *record,unsigned id,int delta)
{
    const uint8_t *m=record+3;
    if (m[0]==TC_HOLD && id==m[1]) {
        g->down=delta>0;
        g->turns=0;
        return 0;
    }
    if (m[0]==TC_HOLD) {
        if (!g->down) return 0;
        m+=3;
    }
    if (id!=m[1]) return 0;
    if (m[0]==TC_TURN) {
        int goal=(int8_t)m[2];
        g->turns += goal>0?delta:-delta;
        if (g->turns<0) g->turns=0;
        return g->turns >= (goal>0?goal:-goal);
    }
    if (delta>0) { g->down=1; return 0; }
    return g->down!=0;
}
#endif

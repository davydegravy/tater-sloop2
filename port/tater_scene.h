/* SPDX-License-Identifier: GPL-3.0-only
 * Draw a validated scene into the current full-width band of SLOOP's canvas. */
static void tater_frame(unsigned x, unsigned y, unsigned w, unsigned h, int fill)
{
    if (x>=cv_w || w>cv_w-x || w<2 || h<2) return;
    unsigned amount = fill < 0 ? -fill : fill;
    unsigned columns = w > 2 ? amount * (w-2) / 255 : 0;
    unsigned start = fill < 0 ? w-1-columns : 1;
    /* Original guide's rounded ring: once at rest, twice over a filled
     * corner, or twice over an unfilled corner when the other side fills. */
    static const uint16_t corners[3][9] = {
        {0xfe54,0xbaa8,0x9061, 0xbaa8,0xb247,0xf5d2, 0x9061,0xf5d2,0xfe54},
        {0xfe54,0xa123,0x9000, 0xa123,0xa984,0x9061, 0x9000,0x9061,0x9000},
        {0xfe54,0xa123,0x9000, 0xa123,0x98c2,0xed70, 0x9000,0xed70,0xfe54}
    };
    for (unsigned row = 0; row < h; ++row) {
        unsigned canvas_y = y + row + cv_oy;
        if (canvas_y >= cv_h) continue;
        uint16_t *dst = cv_px + canvas_y * cv_w + x;
        unsigned dy = row < h-1-row ? row : h-1-row;
        for (unsigned col = 0; col < w; ++col) {
            unsigned dx = col < w-1-col ? col : w-1-col;
            unsigned inked = amount == 255 || (col >= start && col < start + columns);
            uint16_t color;
            if (dx < 3 && dy < 3)
                color = corners[inked ? 1 : columns ? 2 : 0][dy*3+dx];
            else if (!dx || !dy)
                color = TATER_INK;
            else if (inked)
                color = (uint16_t)(TATER_PAPER + TATER_INK - swap16(dst[col]));
            else
                continue;
            dst[col] = swap16(color);
        }
    }
}

#ifdef TATER_SCENE_FORMAT_H
static unsigned tater_panel_button(unsigned id);
static int tater_scene_dial_fill(unsigned encoder);

/* Only highlighted controls painted by this scene can change during input. */
static uint32_t tater_scene_buttons, tater_scene_keys;

static void tater_scene_frame(unsigned tag, unsigned x, unsigned y, unsigned w, unsigned h)
{
    int fill = 0;
    if (tag >= TC_DIAL_FRAME) {
        fill = tater_scene_dial_fill(tag - TC_DIAL_FRAME);
    } else if (tag >= TC_CONTROL_FRAME) {
        unsigned held;
        unsigned id = tag - TC_CONTROL_FRAME;
        if (id < 14) {
            unsigned bit = 1u << tater_panel_button(id);
            tater_scene_buttons |= bit;
            held = (fm1_in.buttons | tater_owned) & bit;
        } else {
            unsigned bit = 1u << (id - 14);
            tater_scene_keys |= bit;
            held = (fm1_in.notes | tater_owned_keys) & bit;
        }
        fill = held ? 255 : 0;
    }
    tater_frame(x, y, w, h, fill);
}

static void tater_scene_draw(const uint8_t *p, unsigned size)
{
    const uint8_t *end = p + size;
    tater_scene_buttons = tater_scene_keys = 0;
    if (!size) return;
    p += tc_scene_header_size(p); /* Canvas is clipped to the overlay bounds. */
    while (p != end) {
        unsigned tag = *p++, x = *p++, y = *p++;
        if (tag < TC_RECT) {
            unsigned n = tag & 63;
            tater_font_line(x, y, tag >> 6, (const char *)p, n);
            p += n;
        } else {
            unsigned w = *p++, h = *p++;
            if (tag == TC_RECT)
                cv_rect(x, y, w, h, TATER_INK);
            else
                tater_scene_frame(tag, x, y, w, h);
        }
    }
}
#endif

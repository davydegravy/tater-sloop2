/* SPDX-License-Identifier: GPL-3.0-only
 * Render Teachie Beachie's packed Google Sans directly into SLOOP's band canvas. */
static const uint8_t *tater_font(int large)
{
    if (!tater_data) return 0;
    const uint8_t *table=tater_data+tc_u16(tater_data+4);
    return table+tc_u16(table+(large?6:4));
}
static unsigned tater_text_width(const uint8_t *font,const char *s,unsigned n)
{
    unsigned w=0;
    for (unsigned i=0;i<n;i++) w+=font[6+8*((uint8_t)s[i]-32)+4];
    return w;
}
static void tater_font_line(int center,int y,int large,const char *s,unsigned n)
{
    const uint8_t *font=tater_font(large);
    int x=center-(int)tater_text_width(font,s,n)/2;
    int bits=font[5], max=(1<<bits)-1;
    uint16_t ramp[8];
    for (int a=0;a<=max;a++) {
        int r=(31*(max-a)+18*a)/max, g=50*(max-a)/max, b=20*(max-a)/max;
        ramp[a]=(uint16_t)(r<<11|g<<5|b);
    }
    const uint8_t *data=font+6+8*font[0];
    for (unsigned i=0;i<n;i++) {
        const uint8_t *g=font+6+8*((uint8_t)s[i]-32);
        const uint8_t *p=data+tc_u16(g+6);
        int top=y+(int8_t)g[3]-font[4];
        if (top+cv_oy<(int)cv_h && top+cv_oy+g[1]>0) {
            unsigned bit=0;
            for (int yy=0;yy<g[1];yy++)
                for (int xx=0;xx<g[0];xx++,bit+=bits) {
                    unsigned at=bit>>3, v=((p[at]<<8|p[at+1])>>(16-bits-(bit&7)))&max;
                    if (v) cv_pset(x+(int8_t)g[2]+xx,top+yy,ramp[v]);
                }
        }
        x+=g[4];
    }
}

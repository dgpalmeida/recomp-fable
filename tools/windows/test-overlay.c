#include <assert.h>
#include <string.h>
#include <stdio.h>
#include "nv2a_backend.h"
typedef int GLint;
#define GL_LEQUAL 0x203
#define GL_SRC_ALPHA 0x302
#define GL_ONE_MINUS_SRC_ALPHA 0x303
#define SH_SCISSOR 0
static int wide;
static unsigned s_frame=10;
static const float *projected;
int oak_project_bounds(float *box) {
    if (!projected) return 0;
    memcpy(box, projected, 4*sizeof(float));
    return 1;
}
int oak_wide_source(void) { return wide; }
static struct { int vp[4], sc[4], cap[1]; } s_sh;
static void sh_viewport(int x,int y,int w,int h) {
    int r[] = {x,y,w,h}; memcpy(s_sh.vp,r,sizeof r);
}
static void sh_scissor(int x,int y,int w,int h) {
    int r[] = {x,y,w,h}; memcpy(s_sh.sc,r,sizeof r);
}
#include "overlay.inc"

int main(void) {
    assert(hud_corner((float[]){50,40,135,74})==1);
    assert(hud_corner((float[]){454,35,603,179})==2);
    assert(hud_corner((float[]){392,-20,652,240})==2);
    assert(hud_corner((float[]){72,368,191,452})==3);
    assert(hud_corner((float[]){100,384,245,452})==3);
    assert(hud_corner((float[]){493,371,588,451})==4);
    assert(!hud_corner((float[]){400,404,438,430}));
    assert(!hud_corner((float[]){456,300,500,330}));
    assert(hud_corner((float[]){40,360,552,430})==-2);
    assert(!hud_corner((float[]){0,0,640,480}));
    Nv2aSurface s = {.width=640,.height=480};
    Nv2aRenderState r = {.blend_enable=1,.alpha_test_enable=1};
    Nv2aPixelState p = {0};
    Nv2aProgramBatch prog = {0};
    Nv2aBatch b = {.state=&r,.pixel=&p,.program=&prog};
    p.rc.stage_program=1; p.rc.final0=12; p.rc.final1=0x1c00;
    p.stage[0].tex.color=1;
    p.stage[0].tex.width=p.stage[0].tex.height=512;
    sh_viewport(0,0,640,480);
    sh_scissor(160,20,320,80);
    assert(!font_begin(&s,&b).active);
    wide=1;
    for (int sc=0;sc<2;sc++) {
        s_sh.cap[0]=sc;
        FontView v=font_begin(&s,&b);
        assert(v.active && s_sh.vp[0]==80 && s_sh.vp[2]==480);
        assert(s_sh.sc[0]==(sc?200:160) && s_sh.sc[2]==(sc?240:320));
        font_end(&v);
        assert(!memcmp(s_sh.vp,v.vp,sizeof v.vp) && !memcmp(s_sh.sc,v.sc,sizeof v.sc));
    }
    p.stage[0].tex.color=12;
    assert(!font_begin(&s,&b).active);
    r.blend_enable=r.alpha_test_enable=0;
    r.depth_test_enable=r.depth_write=1; r.depth_func=GL_LEQUAL;
    p.stage[0].tex.width=p.stage[0].tex.height=256;
    p.stage[1].tex.width=p.stage[1].tex.height=1;
    p.rc.stage_program=33; p.rc.final0=0x080C000F; p.rc.final1=0x080C1C00;
    prog.index_count=3171;
    assert(oak_candidate(&s,&b));
    prog.index_count=432;
    assert(!oak_candidate(&s,&b));
    previous_item=(BeforePanel){s_frame-1,144,12,256,256,33,GL_LEQUAL};
    assert(oak_candidate(&s,&b));
    previous_item.frame--;
    assert(!oak_candidate(&s,&b));
    prog.index_count=564;
    previous_item=(BeforePanel){s_frame-1,188,12,256,256,33,GL_LEQUAL,0};
    assert(oak_candidate(&s,&b)==1);
    prog.index_count=777;
    p.stage[0].tex.offset=123;
    previous_item=(BeforePanel){s_frame-1,259,12,256,256,33,GL_LEQUAL,123};
    recent_panel[7]=previous_item;
    recent_panel[7].frame=7;
    item_result(7,259,123,10);
    assert(!oak_candidate(&s,&b));
    item_result(7,259,444,0);
    assert(!oak_candidate(&s,&b));
    item_result(7,259,123,0);
    assert(oak_candidate(&s,&b)==2);
    p.stage[0].tex.offset=456;
    assert(!oak_candidate(&s,&b));
    p.stage[0].tex.offset=123;
    ++s_frame;
    assert(!oak_candidate(&s,&b));
    prog.index_count=3171;
    note_geometry(&s,&b);
    assert(last_geometry.tris==1057 && last_geometry.frame==s_frame);
    r.zpass_enable=1; assert(!oak_candidate(&s,&b));
    r.zpass_enable=0; prog.index_count-=3; assert(!oak_candidate(&s,&b));
    r.depth_test_enable=r.depth_write=0;
    r.blend_enable=r.alpha_test_enable=1;
    r.blend_src=GL_SRC_ALPHA; r.blend_dst=GL_ONE_MINUS_SRC_ALPHA;
    p.stage[0].tex.color=14;
    p.stage[0].tex.width=p.stage[0].tex.height=32;
    FontView button=font_begin(&s,&b);
    assert(button.active && s_sh.vp[0]==80 && s_sh.vp[2]==480);
    assert(font_x(480,640)==440 && font_x(160,640)==200);
    font_end(&button);
    assert(s_sh.vp[0]==0 && s_sh.vp[2]==640 && hud_draws==1);
    /* A padded frame, map, small dots, compass and an unprojectable draw
       must receive identical viewport and clip offsets. */
    const float layers[][4]={{410,12,640,240},{454,35,603,179},
                             {490,100,496,106},{564,32,592,60}};
    sh_scissor(400,0,240,240);
    for(int i=0;i<4;i++) {
        projected=layers[i];
        FontView first=font_begin(&s,&b);
        assert(s_sh.vp[0]==80);
        font_end(&first);
    }
    ++s_frame;
    projected=layers[0];
    FontView quest=font_begin(&s,&b);
    assert(!quest.split && s_sh.vp[0]==80);
    font_end(&quest);
    left_enabled=1;
    for(int i=0;i<5;i++) {
        projected=i<4?layers[i]:NULL;
        FontView layer=font_begin(&s,&b);
        if (i==4) {
            assert(layer.split && !hud_pass(&layer,0) && !hud_pass(&layer,1));
            assert(hud_pass(&layer,7));
        }
        assert(layer.active==2 && s_sh.vp[0]==160 && s_sh.vp[1]==-16);
        assert(s_sh.vp[2]==480 && s_sh.sc[0]==460 && s_sh.sc[2]==180);
        font_end(&layer);
        assert(s_sh.vp[0]==0 && s_sh.sc[0]==400 && s_sh.sc[2]==240);
    }
    sh_scissor(0,0,640,480);
    FontView mixed=font_begin(&s,&b);
    assert(mixed.split && hud_pass(&mixed,0) && s_sh.sc[2]==161 && s_sh.sc[3]==103);
    assert(hud_pass(&mixed,6) && s_sh.sc[1]==240 && s_sh.sc[2]==480);
    assert(hud_pass(&mixed,7) && s_sh.sc[0]==460 && s_sh.sc[2]==180);
    font_end(&mixed);
    assert(s_sh.sc[0]==0 && s_sh.sc[2]==640);
    for(int i=0;i<2;i++){
        projected=i?(float[]){54,370,201,455}:(float[]){50,40,135,74};
        FontView piece=font_begin(&s,&b);
        font_end(&piece);
    }
    ++s_frame;
    projected=(float[]){54,40,590,455};
    FontView guild=font_begin(&s,&b);
    assert(hud_pass_count(&guild)==8);
    int area=0;
    for(int i=0;i<hud_pass_count(&guild);i++){
        assert(hud_pass(&guild,i));
        if(i<2) assert(s_sh.vp[0]==0 && s_sh.vp[1]==(i?16:-16));
        if(i==2 || i==7) assert(s_sh.vp[0]==160);
        area+=s_sh.sc[2]*s_sh.sc[3];
    }
    assert(area==480*480);
    font_end(&guild);
    r.zpass_enable=1;
    guild=font_begin(&s,&b);
    assert(!guild.split);
    font_end(&guild);
    r.zpass_enable=0;
    s_frame+=2;
    assert(!map_active());
    /* Force HUD mode and place individual slices in different corners. */
    map_enabled=1;
    left_enabled=1;
    prog.index_count=108;
    r.blend_enable=0;
    r.depth_test_enable=1;
    note_geometry(&s,&b);
    r.blend_enable=1;
    r.depth_test_enable=0;
    static const int tiles[][2]={{4,4},{32,32},{32,32},{8,32},{8,32},
                                 {32,8},{32,8},{32,32},{32,32}};
    static const float bounds[][4]={{40,30,64,54},{540,40,564,64},
                                    {42,380,66,404},{540,380,564,404}};
    for(int i=0;i<9;i++){
        projected=bounds[i%4];
        p.stage[0].tex.width=tiles[i][0];
        p.stage[0].tex.height=tiles[i][1];
        FontView panel=font_begin(&s,&b);
        assert(panel.active && !panel.split && s_sh.vp[0]==80 && s_sh.vp[1]==0);
        font_end(&panel);
    }
    assert(panel_count==9 && !panel_parts);
    assert(trace_count==1 && panel_trace[0].tris==36 && panel_trace[0].frame==s_frame);
    projected=(float[]){493,371,588,451};
    FontView bottom=font_begin(&s,&b);
    assert(s_sh.vp[0]==160 && s_sh.vp[1]==16);
    font_end(&bottom);
    projected=NULL;
    r.depth_test_enable=1; assert(!font_begin(&s,&b).active);
    r.depth_test_enable=0; wide=0; assert(!font_begin(&s,&b).active);
    puts("PASS minimap, nine panel pieces, short item trace, lower HUD, clip restore, 4:3, model, guest query guard");
}

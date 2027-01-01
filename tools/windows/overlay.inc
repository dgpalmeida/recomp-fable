/* Oakvale 16:9 trial. Use the source frame classification on the GL thread. */
extern int oak_wide_source(void);
enum { ITEM_CAPACITY=2048 };
static unsigned font_draws, hud_draws, model_draws, probe_mode[ITEM_CAPACITY];
/* Record the last opaque geometry before a panel, even on a one-frame
   acknowledgement. Bounded CPU-side records, no readbacks or file I/O. */
typedef struct { unsigned frame,tris,format,w,h,stage,depth,texture; } BeforePanel;
static BeforePanel last_geometry, panel_trace[2048];
static BeforePanel previous_item;
static BeforePanel invisible_item;
static unsigned learned_draws;
static unsigned last_panel_frame, first_panel_frame;
static int same_model(BeforePanel a,BeforePanel b)
{
    return a.tris==b.tris && a.texture==b.texture && a.format==b.format &&
        a.w==b.w && a.h==b.h && a.stage==b.stage && a.depth==b.depth;
}
/* A completed query can arrive several frames after the draw. Keep the
   original frame to ensure a hidden world mesh cannot seed a future panel. */
static BeforePanel recent_panel[32];
static void item_result(unsigned frame,unsigned tris,unsigned texture,unsigned samples)
{
    BeforePanel p=recent_panel[frame%32];
    if (!samples && texture && p.frame==frame && p.tris==tris && p.texture==texture &&
        s_frame-frame<32 && frame>=first_panel_frame && same_model(p,previous_item))
        invisible_item=p;
}
static unsigned trace_count;
static void note_geometry(const Nv2aSurface *s,const Nv2aBatch *b)
{
    if (s->width!=640 || s->height!=480 || b->state->blend_enable ||
        !b->state->depth_test_enable || b->program->index_count<30) return;
    const Nv2aPixelState *p=b->pixel;
    last_geometry=(BeforePanel){s_frame,b->program->index_count/3,p->stage[0].tex.color,
        p->stage[0].tex.width,p->stage[0].tex.height,p->rc.stage_program,b->state->depth_func,
        p->stage[0].tex.offset};
}
static void save_panels(void)
{
    unsigned n=__atomic_load_n(&trace_count,__ATOMIC_ACQUIRE);
    FILE *f=fopen("before-panel.csv","w");
    if (!f) return;
    fprintf(f,"frame,tris,format,width,height,stage,depth\n");
    for(unsigned i=0;i<n;i++){
        const BeforePanel *v=&panel_trace[i];
        fprintf(f,"%u,%u,%u,%u,%u,%u,%u\n",v->frame,v->tris,v->format,v->w,v->h,v->stage,v->depth);
    }
    fclose(f);
}
typedef struct { GLint vp[4], sc[4]; int active, split; } FontView;

static int font_x(int x, int width) { return (width + 6*x + 4)/8; }
extern int oak_project_bounds(float *box);
static unsigned anchors[4];
static unsigned map_frame, map_hits, split_count;
static unsigned panel_count, panel_frame, panel_parts;
static int panel_piece(const Nv2aPixelState *p)
{
    unsigned w=p->stage[0].tex.width,h=p->stage[0].tex.height;
    if (panel_frame!=s_frame) { panel_frame=s_frame; panel_parts=0; }
    if (p->stage[0].tex.color!=14) return 0;
    /* A confirmation panel uses a tiled fill, four edges and four corners.
       Never move one of those pieces to a HUD anchor by itself. */
    if (w==4 && h==4) {
        panel_parts=9;
        if (last_geometry.frame==s_frame && last_geometry.stage==33 &&
            last_geometry.depth==GL_LEQUAL && last_geometry.tris) {
            if (s_frame-last_panel_frame>1 || !same_model(previous_item,last_geometry)) {
                first_panel_frame=s_frame;
                invisible_item=(BeforePanel){0};
            }
            last_panel_frame=s_frame;
            previous_item=last_geometry;
            recent_panel[s_frame%32]=previous_item;
        }
        unsigned n=__atomic_load_n(&trace_count,__ATOMIC_RELAXED);
        if (last_geometry.frame==s_frame && last_geometry.tris && n<2048 &&
            (!n || panel_trace[n-1].tris!=last_geometry.tris ||
             panel_trace[n-1].format!=last_geometry.format || s_frame-panel_trace[n-1].frame>=30)){
            panel_trace[n]=last_geometry;
            __atomic_store_n(&trace_count,n+1,__ATOMIC_RELEASE);
        }
    }
    else if ((w==8 && h==32) || (w==32 && h==8)) {
        if (!panel_parts) panel_parts=8;
    } else if (!(w==32 && h==32 && panel_parts)) return 0;
    --panel_parts;
    __atomic_fetch_add(&panel_count,1,__ATOMIC_RELAXED);
    return 1;
}
static int map_enabled, left_enabled;
static unsigned left_hits;
static int map_active(void)
{
    if (map_frame != s_frame) {
        map_enabled = s_frame-map_frame == 1 && map_hits >= 3;
        left_enabled = s_frame-map_frame == 1 && left_hits==3;
        left_hits=0;
        map_frame = s_frame;
        map_hits = 0;
    }
    return map_enabled;
}
static int hud_corner(const float *b)
{
    /* Permit transparent padding beyond the screen. Position the ring by
       its centre, not the leftmost vertex of the padded sprite. */
    if (b[0]+b[2]>=860 && b[1]+b[3]<=442 && b[2]-b[0]<=320 &&
        b[3]-b[1]<=320 && b[0]>=340 && b[3]<=280) return 2;
    if (b[2] <= 214 && b[3] <= 103) return 1;
    if (b[2] <= 260 && b[0]<214 && b[1] >= 350) return 3;
    if (b[0] >= 450 && b[1] >= 350) return 4;
    /* Shared icon atlas: one draw can span the heart and both keypads. */
    if (b[0]<=1 && b[1]<=1 && b[2]>=639 && b[3]>=479) return 0;
    if (b[0]<214 && (b[1]<103 || b[3]>350) &&
        (b[2]>=450 || (b[1]<103 && b[3]>350) ||
         (b[2]>260 && b[1]>=350))) return -2;
    return 0;
}

static int hud_anchor(const Nv2aBatch *b)
{
    float box[4]={0};
    if (b->program) return oak_project_bounds(box) ? hud_corner(box) : -1;
    if (!b->full || !b->count || b->count>768) return -1;
    for (unsigned i=0; i<b->count; ++i) {
        float x=b->full[i].pos[0], y=b->full[i].pos[1];
        if (!(x>=-128 && x<=768 && y>=-128 && y<=608)) return -1;
        if (!i || x<box[0]) box[0]=x;
        if (!i || y<box[1]) box[1]=y;
        if (!i || x>box[2]) box[2]=x;
        if (!i || y>box[3]) box[3]=y;
    }
    return hud_corner(box);
}

static FontView font_begin(const Nv2aSurface *s, const Nv2aBatch *b)
{
    FontView saved = {0};
    const Nv2aPixelState *p = b->pixel;
    const Nv2aRenderState *r = b->state;
    if (s->width != 640 || s->height != 480 || !r->blend_enable ||
        !r->alpha_test_enable || s->color_masked || !oak_wide_source()) return saved;
    int text = p->rc.stage_program == 1 && p->stage[0].tex.color == 1 &&
        p->stage[0].tex.width == 512 && p->stage[0].tex.height == 512 &&
        p->rc.final0 == 12 && p->rc.final1 == 0x1c00;
    /* Keep HUD panels, inline buttons and glyphs in one coordinate space. */
    int sprite = !r->depth_test_enable && !r->depth_write && !r->stencil_enable &&
        r->blend_src == GL_SRC_ALPHA && r->blend_dst == GL_ONE_MINUS_SRC_ALPHA &&
        p->rc.stage_program == 0x21 && p->stage[1].tex.width == 1 &&
        p->stage[1].tex.height == 1 && p->rc.final0 == 0x080C000F &&
        p->rc.final1 == 0x080C1C00 && p->stage[0].tex.width <= 512 &&
        p->stage[0].tex.height <= 512;
    if (!text && !sprite) return saved;
    memcpy(saved.vp, s_sh.vp, sizeof saved.vp);
    memcpy(saved.sc, s_sh.sc, sizeof saved.sc);
    int w = saved.vp[2], x = saved.sc[0];
    saved.active = 1;
    int corner=hud_anchor(b);
    /* A shared icon batch cannot be one of the nine individual tiles. */
    if (sprite && !(corner==-2 && p->stage[0].tex.width==32 &&
                    p->stage[0].tex.height==32) && panel_piece(p)) corner=0;
    int active=map_active();
    if (sprite && (corner==1 || corner==3)) left_hits|=corner==1?1:2;
    if (corner==2 && sprite) ++map_hits;
    /* A quest card can also have a circular map and corner text. Require
       both left HUD groups before moving any part of a wide overlay. */
    if (!left_enabled || (corner==2 && !active)) corner=0;
    if (corner<0) {
        if (s_sh.cap[SH_SCISSOR]==1 && !r->zpass_enable) {
            if (left_enabled && sprite) saved.split=active?7:6;
            else if (active && corner==-1) saved.split=3;
        }
        if (saved.split) __atomic_fetch_add(&split_count,1,__ATOMIC_RELAXED);
        corner=0;
    }
    int dx=corner ? (corner%2 ? -1 : 1)*w/8 : 0;
    int dy=corner ? (corner<=2 ? -1 : 1)*saved.vp[3]/30 : 0;
    if (corner) __atomic_fetch_add(&anchors[corner-1],1,__ATOMIC_RELAXED);
    sh_viewport(saved.vp[0]+w/8+dx, saved.vp[1]+dy, w*3/4, saved.vp[3]);
    if (s_sh.cap[SH_SCISSOR] == 1) {
        saved.active = 2;
        sh_scissor(font_x(x,w)+dx, saved.sc[1]+dy, font_x(x+saved.sc[2],w)-font_x(x,w), saved.sc[3]);
    }
    __atomic_fetch_add(text ? &font_draws : &hud_draws, 1, __ATOMIC_RELAXED);
    return saved;
}

/* Partition mixed draws in source coordinates. Keep centre content fixed. */
static int hud_pass_count(const FontView *v)
{
    return v->split>=6 ? v->split+1 : v->split ? 3 : 1;
}
static int hud_pass(const FontView *v,int pass)
{
    if (!v->split) return !pass;
    int w=v->vp[2], h=v->vp[3];
    int l=v->sc[0], t=v->sc[1], r=l+v->sc[2], b=t+v->sc[3];
    int x=w*5/8, y=h/2, dx=0, dy=0;
    if (v->split>=6) {
        int xl=w*214/640, money=w*260/640, xr=w*450/640, top=h*103/480, bot=h*350/480;
        int map=v->split==7;
        int rects[][6]={
            {0,0,xl,top,-w/8,-h/30}, {0,bot,money,h,-w/8,h/30},
            {xr,bot,w,h,w/8,h/30}, {money,bot,xr,h,0,0},
            {xl,0,map?x:w,top,0,0}, {0,top,map?x:w,y,0,0},
            {0,y,w,bot,0,0}, {x,0,w,y,w/8,-h/30}
        };
        if (pass>v->split) return 0;
        int *q=rects[pass];
        if (l<q[0]) l=q[0];
        if (t<q[1]) t=q[1];
        if (r>q[2]) r=q[2];
        if (b>q[3]) b=q[3];
        dx=q[4]; dy=q[5];
    } else {
    if (pass==0) { if (b>y) b=y; if (r>x) r=x; }
    if (pass==1) { if (t<y) t=y; }
    if (pass==2) {
        if (l<x) l=x;
        if (b>y) b=y;
        dx=w/8; dy=-h/30;
    }
    }
    if (l>=r || t>=b) return 0;
    sh_viewport(v->vp[0]+w/8+dx,v->vp[1]+dy,w*3/4,h);
    sh_scissor(font_x(l,w)+dx,t+dy,font_x(r,w)-font_x(l,w),b-t);
    return 1;
}

static void font_end(const FontView *v)
{
    if (!v->active) return;
    sh_viewport(v->vp[0], v->vp[1], v->vp[2], v->vp[3]);
    if (v->active == 2) sh_scissor(v->sc[0], v->sc[1], v->sc[2], v->sc[3]);
}

/* Same material and topology seen in the five captures. Never key on a VA. */
static int oak_candidate(const Nv2aSurface *s, const Nv2aBatch *b)
{
    const Nv2aRenderState *r = b->state;
    const Nv2aPixelState *p = b->pixel;
    unsigned n=b->program->index_count;
    unsigned w=p->stage[0].tex.width, h=p->stage[0].tex.height;
    int bear=n==3171 && w==256 && h==256;
    BeforePanel current={s_frame,n/3,p->stage[0].tex.color,w,h,p->rc.stage_program,
                         r->depth_func,p->stage[0].tex.offset};
    int repeated=n%3==0 && s_frame-previous_item.frame==1 && same_model(current,previous_item);
    int known=current.format==12 && (bear || (repeated && (n==432 || n==564) &&
              w==h && (w==32 || w==64 || w==256)));
    int learned=repeated && invisible_item.texture && same_model(current,invisible_item);
    if (!(s->width == 640 && s->height == 480 &&
        p->stage[1].tex.width == 1 &&
        p->stage[1].tex.height == 1 && p->rc.stage_program == 0x21 &&
        p->rc.final0 == 0x080C000F && p->rc.final1 == 0x080C1C00 &&
        !r->blend_enable && !r->alpha_test_enable && !r->stencil_enable &&
        r->depth_test_enable && r->depth_write && r->depth_func == GL_LEQUAL &&
        !r->zpass_enable && !s->color_masked)) return 0;
    return known ? 1 : learned ? 2 : 0;
}

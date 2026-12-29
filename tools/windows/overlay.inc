/* Oakvale 16:9 trial. Use the source frame classification on the GL thread. */
extern int oak_wide_source(void);
static unsigned font_draws, hud_draws, model_draws, probe_mode[256];
typedef struct { GLint vp[4], sc[4]; int active; } FontView;

static int font_x(int x, int width) { return (width + 6*x + 4)/8; }
extern int oak_project_bounds(float *box);
static unsigned anchors[4];
static int hud_corner(const float *b)
{
    /* The minimap ring can span several regions or have no projected box.
       Keep the entire upper right on the common oak29 transform, including
       the small markers that could otherwise move independently. */
    if (b[2] <= 214 && b[3] <= 103) return 1;
    if (b[2] <= 214 && b[1] >= 350) return 3;
    if (b[0] >= 450 && b[1] >= 350) return 4;
    return 0;
}

static int hud_anchor(const Nv2aBatch *b)
{
    float box[4]={0};
    if (b->program) return oak_project_bounds(box) ? hud_corner(box) : 0;
    if (!b->full || !b->count || b->count>768) return 0;
    for (unsigned i=0; i<b->count; ++i) {
        float x=b->full[i].pos[0], y=b->full[i].pos[1];
        if (!(x>=-4 && x<=644 && y>=-4 && y<=484)) return 0;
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
    return b->program->index_count == 3171 && s->width == 640 && s->height == 480 &&
        p->stage[0].tex.color == 12 && p->stage[0].tex.width == 256 &&
        p->stage[0].tex.height == 256 && p->stage[1].tex.width == 1 &&
        p->stage[1].tex.height == 1 && p->rc.stage_program == 0x21 &&
        p->rc.final0 == 0x080C000F && p->rc.final1 == 0x080C1C00 &&
        !r->blend_enable && !r->alpha_test_enable && !r->stencil_enable &&
        r->depth_test_enable && r->depth_write && r->depth_func == GL_LEQUAL &&
        !r->zpass_enable && !s->color_masked;
}

/* Oakvale 16:9 trial. Use the source frame classification on the GL thread. */
extern int oak_wide_source(void);
static unsigned font_draws, hud_draws, model_draws, probe_mode[256];
typedef struct { GLint vp[4], sc[4]; int active; } FontView;

static int font_x(int x, int width) { return (width + 6*x + 4)/8; }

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
    sh_viewport(saved.vp[0]+w/8, saved.vp[1], w*3/4, saved.vp[3]);
    if (s_sh.cap[SH_SCISSOR] == 1) {
        saved.active = 2;
        sh_scissor(font_x(x,w), saved.sc[1], font_x(x+saved.sc[2],w)-font_x(x,w), saved.sc[3]);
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

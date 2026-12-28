/* One non-blocking sample at most every 15 frames. Do not interfere with
 * guest zpass queries. The window writes completed records only at exit. */
extern int oak_depth_requested(void);
static GLuint item_q;
static unsigned item_pending, item_last, item_count;
static struct item_sample {
    unsigned frame, tris, samples, clamp, texture, cull;
    float low, high;
} item_rows[256];

static void item_poll(void)
{
    if (!item_pending || s_frame - item_last < 3) return;
    GLuint ready = 0, count = 0;
    glGetQueryObjectuiv(item_q, GL_QUERY_RESULT_AVAILABLE, &ready);
    if (!ready) return;
    glGetQueryObjectuiv(item_q, GL_QUERY_RESULT, &count);
    unsigned i = __atomic_load_n(&item_count, __ATOMIC_RELAXED);
    item_rows[i].samples = count;
    __atomic_store_n(&item_count, i + 1, __ATOMIC_RELEASE);
    item_pending = 0;
}

static int item_begin(const Nv2aSurface *s, const Nv2aBatch *b, int clamp)
{
    const Nv2aPixelState *ps = b->pixel;
    const Nv2aRenderState *rs = b->state;
    if (item_pending || s_frame - item_last < 15 || ps->rc.stage_program != 0x21 ||
        rs->blend_enable || rs->alpha_test_enable || !rs->depth_test_enable ||
        !rs->depth_write || rs->stencil_enable || s->width != 640 || s->height != 480 ||
        ps->rc.final0 != 0x080C000F || ps->rc.final1 != 0x080C1C00 ||
        ps->stage[1].tex.width != 1 || ps->stage[1].tex.height != 1 ||
        b->program->index_count < 30) return 0;
    unsigned i = __atomic_load_n(&item_count, __ATOMIC_RELAXED);
    if (i >= 256) return 0;
    if (!item_q) glGenQueries(1, &item_q);
    if (!item_q) return 0;
    item_rows[i] = (struct item_sample){s_frame, b->program->index_count / 3, 0,
        clamp, ps->stage[0].tex.offset, rs->cull_enable, rs->depth_min, rs->depth_max};
    item_last = s_frame;
    glBeginQuery(GL_SAMPLES_PASSED, item_q);
    return 1;
}

void oak_save_samples(void)
{
    unsigned count = __atomic_load_n(&item_count, __ATOMIC_ACQUIRE);
    FILE *f = fopen("item-samples.csv", "w");
    if (!f) return;
    fprintf(f, "frame,tris,samples,clamp,texture,cull,low,high\n");
    for (unsigned i = 0; i < count; ++i) {
        const struct item_sample *v = item_rows + i;
        fprintf(f, "%u,%u,%u,%u,%08X,%u,%.9g,%.9g\n", v->frame, v->tris, v->samples,
                v->clamp, v->texture, v->cull, v->low, v->high);
    }
    fclose(f);
}

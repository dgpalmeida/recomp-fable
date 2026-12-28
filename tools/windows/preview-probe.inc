/* Render thread only. F8 captures a bounded A/B sequence, then restores
 * all flags even when the window doesn't consume a screenshot request. */
extern int preview_requested(void);
extern void preview_shot(int id);
static int preview_trace;
static void preview_step(void)
{
    static int step, run, direct, layout, invalidate;
    static const char *modes[] = {"normal", "readback", "relayout", "keep-depth"};
    if (!step) {
        if (!preview_requested()) return;
        if (s_sig_on || s_blog || s_sigdump || s_sigskip) {
            fprintf(stderr, "[PREVIEW] external tracing active, skipping\n");
            return;
        }
        if (!s_sig) s_sig = calloc(NV_GL_MAX_SIG, sizeof *s_sig);
        if (!s_sig) return;
        direct = s_rt_direct_off;
        layout = s_readback_layout_switch;
        invalidate = s_invalidate;
        run++;
    }
    if (step == 24) {
        s_rt_direct_off = direct;
        s_readback_layout_switch = layout;
        s_invalidate = invalidate;
        s_sig_on = 0;
        step = 0;
        fprintf(stderr, "[PREVIEW] %d restored frame=%u\n", run, s_frame);
        return;
    }
    int mode = step / 6;
    if (step % 6 == 0) {
        s_rt_direct_off = mode == 1 ? 1 : direct;
        s_readback_layout_switch = mode == 2 ? 1 : layout;
        s_invalidate = mode == 3 ? 0 : invalidate;
        fprintf(stderr, "[PREVIEW] %d mode=%s frame=%u\n", run, modes[mode], s_frame);
    }
    if (step % 6 == 3) {
        preview_shot(run * 10 + mode);
        preview_trace = 1;
        s_sig_on = 1;
    } else if (preview_trace) {
        preview_trace = 0;
        s_sig_on = 0;
    }
    ++step;
}

/* Standalone test of the F8 sequence without the game, WGL or a window. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#define NV_GL_MAX_SIG 8
static int s_sig_on, s_blog, s_sigdump, s_sigskip, *s_sig;
static int s_invalidate, s_rt_direct_off, s_readback_layout_switch;
static unsigned s_frame;
static int pending, shots;
int preview_requested(void) { int saved = pending; pending = 0; return saved; }
void preview_shot(int id) {
    assert(id == 10 * (1 + shots / 4) + shots % 4);
    ++shots;
}
#include "preview-probe.inc"

int main(void) {
    for (int flags = 0; flags < 8; ++flags) {
        int direct = flags & 1, layout = (flags >> 1) & 1, invalid = flags >> 2;
        s_rt_direct_off = direct;
        s_readback_layout_switch = layout;
        s_invalidate = invalid;
        pending = 1;
        for (int i = 0; i < 26; ++i, ++s_frame) {
            preview_step();
            assert(s_rt_direct_off == (direct || i / 6 == 1));
            assert(s_readback_layout_switch == (layout || i / 6 == 2));
            assert(s_invalidate == (invalid && i / 6 != 3));
            assert(s_sig_on == (i % 6 == 3));
        }
        assert(shots == 4 * (flags + 1));
    }
    pending = s_sig_on = 1;
    preview_step();
    assert(shots == 32 && s_sig_on);
    free(s_sig);
    puts("OK: 8 flag combinations, 32 shots, restored state, external trace preserved");
}

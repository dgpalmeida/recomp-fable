#ifndef FABLE_SWITCH_OUTPUT_H
#define FABLE_SWITCH_OUTPUT_H

#include "display-policy.h"
#ifndef FABLE_TEST_SWITCH
#include <switch.h>
#endif

/* Call after appletMainLoop on the applet thread. On resume or a display
 * resolution event, set refresh even if the dock state did not change.
 * The renderer owns its swapchain and reports actual drawable dimensions.
 * Never resize NWindow while buffers are in flight from this helper. */
typedef struct {
    unsigned initialized, docked, target_w, target_h, drawable_w, drawable_h;
    unsigned wide, retry;
    FableRect scene;
    FableScale scale;
} FableOutput;

static inline int fable_switch_update(FableOutput *out, unsigned width, unsigned height,
                                      int wide, int refresh)
{
    unsigned docked = appletGetOperationMode() == AppletOperationMode_Console;
    unsigned reset = refresh || !out->initialized || docked != out->docked;
    if (out->retry && !--out->retry) reset = 1;
    if (reset) {
        s32 w = 0, h = 0;
        int ok = R_SUCCEEDED(appletGetDefaultDisplayResolution(&w, &h)) && w > 0 && h > 0;
        unsigned maxw = docked ? 1920 : 1280, maxh = docked ? 1080 : 720;
        out->target_w = ok ? ((unsigned)w < maxw ? (unsigned)w : maxw) : 1280;
        out->target_h = ok ? ((unsigned)h < maxh ? (unsigned)h : maxh) : 720;
        out->retry = ok ? 0 : 120;
        out->docked = docked;
        out->initialized = 1;
    }
    if (!reset && width == out->drawable_w && height == out->drawable_h &&
        out->wide == !!wide) return 0;
    int resize = width != out->drawable_w || height != out->drawable_h;
    out->drawable_w = width;
    out->drawable_h = height;
    out->wide = !!wide;
    out->scene = fable_fit(width, height, wide);
    if (reset || resize) {
        unsigned usable_w = width < out->target_w ? width : out->target_w;
        unsigned usable_h = height < out->target_h ? height : out->target_h;
        out->scale = fable_profile(docked, fable_fit(usable_w, usable_h, 1));
    }
    return 1;
}
#endif

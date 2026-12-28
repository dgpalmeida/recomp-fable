#ifndef FABLE_DISPLAY_POLICY_H
#define FABLE_DISPLAY_POLICY_H

#include <stdint.h>

typedef struct { unsigned x, y, w, h; } FableRect;

/* Fit, never crop. The caller must supply the intended display aspect,
 * not the pixel dimensions of an anamorphic render target. */
static inline FableRect fable_fit(unsigned w, unsigned h, int wide)
{
    unsigned a = wide ? 16 : 4, b = wide ? 9 : 3;
    FableRect r = {0, 0, w, h};
    if ((uint64_t)w * b > (uint64_t)h * a)
        r.w = (unsigned)(((uint64_t)h * a + b/2) / b);
    else
        r.h = (unsigned)(((uint64_t)w * b + a/2) / a);
    r.x = (w - r.w) / 2;
    r.y = (h - r.h) / 2;
    return r;
}

/* Only classify a scene wide when the camera adjustment is compiled in.
 * XRecomp's reference defaults are 5000 triangles and two consecutive frames. */
typedef struct { unsigned wide, changed; } FableScene;
static inline int fable_scene(FableScene *s, unsigned tris, int video)
{
    unsigned next = tris >= 5000;
    if (video) { s->wide = s->changed = 0; return 0; }
    if (s->wide == next) s->changed = 0;
    else if (++s->changed >= 2) { s->wide = next; s->changed = 0; }
    return (int)s->wide;
}

/* Policy only. A backend must supply GPU timestamps, never Present/CPU
 * wall time. Keep the same 4:3 storage grid for anamorphic scenes. */
typedef struct { unsigned level, ceiling, slow, fast, hold; } FableScale;
static inline FableScale fable_profile(int docked, FableRect output)
{
    FableScale s = {0};
    unsigned limit = docked ? 4 : 2;
    while (s.ceiling < limit && 480 + 120 * (s.ceiling + 1) <= output.h &&
           640 + 160 * (s.ceiling + 1) <= output.w) ++s.ceiling;
    s.level = docked && s.ceiling > 2 ? 2 : (docked ? s.ceiling : 0);
    return s;
}

static inline int fable_scale_tick(FableScale *s, unsigned gpu_us, int suitable)
{
    if (!suitable || !gpu_us) { s->slow = s->fast = 0; return 0; }
    if (s->hold) { --s->hold; return 0; }
    s->slow = (gpu_us > 30000 && s->level) ? s->slow + 1 : 0;
    s->fast = (gpu_us < 24000 && s->level < s->ceiling) ? s->fast + 1 : 0;
    if (s->slow >= 3) --s->level;
    else if (s->fast >= 60) ++s->level;
    else return 0;
    s->slow = s->fast = 0;
    s->hold = 12;
    return 1;
}
#endif

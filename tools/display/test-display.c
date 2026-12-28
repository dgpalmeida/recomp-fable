#include "display-policy.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    FableRect portable = fable_fit(1280, 720, 1), tv = fable_fit(1920, 1080, 1);
    FableRect normal = fable_fit(1280, 720, 0), menu = fable_fit(1920, 1080, 0);
    assert(portable.w == 1280 && portable.h == 720 && normal.x == 160 && normal.w == 960);
    assert(tv.w == 1920 && tv.h == 1080 && menu.x == 240 && menu.w == 1440);
    for (unsigned w = 1; w <= 3840; w += 13)
        for (unsigned h = 1; h <= 2160; h += 7)
            for (int wide = 0; wide <= 1; ++wide) {
                FableRect r = fable_fit(w, h, wide);
                assert(r.x + r.w <= w && r.y + r.h <= h);
                assert(w - r.w - 2*r.x <= 1 && h - r.h - 2*r.y <= 1);
                assert(r.w == w || r.h == h);
            }
    FableScene c = {0};
    assert(!fable_scene(&c, 6000, 0));
    assert(fable_scene(&c, 5000, 0));
    assert(fable_scene(&c, 0, 0));
    assert(!fable_scene(&c, 1, 0));
    assert(!fable_scene(&c, 6000, 0));
    assert(!fable_scene(&c, 6000, 1));
    FableScale s = fable_profile(0, portable);
    assert(!s.level && s.ceiling == 2);
    for (int i = 0; i < 59; ++i) assert(!fable_scale_tick(&s, 22000, 1));
    assert(!fable_scale_tick(&s, 0, 0));
    for (int i = 0; i < 1000; ++i) fable_scale_tick(&s, 22000, 1);
    assert(s.level == 2);
    s = fable_profile(1, tv);
    assert(s.level == 2 && s.ceiling == 4);
    assert(!fable_scale_tick(&s, 33000, 1));
    assert(!fable_scale_tick(&s, 33000, 1));
    assert(fable_scale_tick(&s, 33000, 1) && s.level == 1);
    for (int i = 0; i < 12; ++i) assert(!fable_scale_tick(&s, 40000, 1));
    for (int i = 0; i < 1000; ++i) fable_scale_tick(&s, 41000, 1);
    assert(!s.level);
    assert(fable_profile(1, portable).ceiling == 2);
    puts("OK: fit, scene changes, scale bounds, hysteresis, cooldown, 720p TV");
}

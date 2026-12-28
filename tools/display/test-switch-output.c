#define FABLE_TEST_SWITCH
#include <assert.h>
#include <stdio.h>
typedef int s32;
enum { AppletOperationMode_Console = 1 };
#define R_SUCCEEDED(x) ((x) == 0)
static int mode, width, height, calls, failure;
static int appletGetOperationMode(void) { return mode; }
static int appletGetDefaultDisplayResolution(s32 *w, s32 *h)
{
    ++calls;
    *w = width; *h = height;
    return failure;
}
#include "switch-output.h"

int main(void)
{
    FableOutput o = {0};
    width = 1280; height = 720;
    assert(fable_switch_update(&o, 1280, 720, 0, 0));
    assert(!o.docked && o.scene.x == 160 && o.scale.level == 0);
    for (int i=0; i<600; ++i) assert(!fable_switch_update(&o, 1280, 720, 0, 0));
    assert(calls == 1);
    mode = 1; width = 1920; height = 1080;
    assert(fable_switch_update(&o, 1280, 720, 1, 0));
    assert(o.target_w == 1920 && o.scene.w == 1280 && o.scale.ceiling == 2);
    assert(fable_switch_update(&o, 1920, 1080, 1, 0));
    assert(o.scale.ceiling == 4 && o.scene.w == 1920);
    for (int i=0; i<60; ++i) fable_scale_tick(&o.scale, 20000, 1);
    assert(o.scale.level == 3);
    assert(fable_switch_update(&o, 1920, 1080, 0, 0));
    assert(o.scene.x == 240 && o.scale.level == 3);
    failure = 1;
    assert(fable_switch_update(&o, 1920, 1080, 1, 1));
    assert(o.scale.ceiling == 2 && o.retry == 120);
    failure = 0;
    for (int i=0; i<120; ++i) fable_switch_update(&o, 1920, 1080, 1, 0);
    assert(!o.retry && o.scale.ceiling == 4);
    mode = 0;
    assert(fable_switch_update(&o, 0, 0, 1, 0));
    assert(!o.scene.w && !o.scene.h && !o.scale.ceiling);
    assert(fable_switch_update(&o, 1280, 720, 1, 0));
    assert(!o.docked && o.target_w == 1280 && o.scale.level == 0);
    puts("OK: simulated libnx, dock, resize, menu, failure, retry, undock");
}

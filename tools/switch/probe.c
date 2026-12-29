/* No filesystem, graphics driver or clock overrides. Output goes to emulator log. */
#include "../display/display-policy.h"

#ifdef HOST_CHECK
#include <stdio.h>
#define LOG(s) puts(s)
#else
extern void nx_log(const char *, uint64_t);
extern uint64_t nx_info(unsigned);
extern void nx_wait(uint64_t);
#define LOG(s) nx_log(s, sizeof(s)-1)

static void info(const char *name, unsigned id)
{
    char line[64];
    unsigned i = 0;
    while (name[i] && i < 40) { line[i] = name[i]; ++i; }
    uint64_t n = nx_info(id);
    for (int j=60; j>=0; j-=4) line[i++] = "0123456789abcdef"[(n >> j) & 15];
    nx_log(line, i);
}
#endif

static volatile unsigned widths[] = {1280,1920};

int diagnose(void)
{
    int failed = 0;
    LOG("FABLE-P01 BEGIN");
    for (unsigned dock=0; dock<2; ++dock) {
        unsigned w = widths[dock], h = w*9/16;
        FableRect full = fable_fit(w,h,1), hud = fable_fit(w,h,0);
        FableScale scale = fable_profile(dock,full);
        failed |= full.w != w || full.h != h || hud.w*3 != h*4 || hud.x != w/8;
        failed |= scale.ceiling != (dock ? 4u : 2u);
        for (int i=0;i<60;i++) fable_scale_tick(&scale,18000,1);
        failed |= scale.level != (dock ? 3u : 1u);
        for (int i=0;i<15;i++) fable_scale_tick(&scale,32000,1);
        failed |= scale.level != (dock ? 2u : 0u);
    }
    FableScene scene = {0};
    failed |= fable_scene(&scene,6000,0);
    failed |= !fable_scene(&scene,6000,0);
    failed |= fable_scene(&scene,6000,1);
#ifndef HOST_CHECK
    info("FABLE-P01 memory limit bytes 0x",6);
    info("FABLE-P01 memory used bytes 0x",7);
    info("FABLE-P01 ASLR bytes 0x",13);
#endif
    if (failed) LOG("FABLE-P01 DISPLAY FAIL");
    else LOG("FABLE-P01 DISPLAY PASS");
#ifndef HOST_CHECK
    nx_wait(3000000000ULL);
#endif
    return failed;
}

#ifdef HOST_CHECK
int main(void) { return diagnose(); }
#endif

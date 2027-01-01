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

static volatile unsigned ready;
void fable_camera_ready(void) { ++ready; }

static void project(volatile float *base, uint32_t ebx)
{
#define MEMF(at) base[(at)/4]
#include "camera.inc"
#undef MEMF
}

static int camera_check(volatile float *base, uint32_t offset)
{
    volatile float *cam = base + offset/4;
    ready = 0;
    cam[0xb0/4] = 640;
    cam[0xb4/4] = 480;
    cam[0xd0/4] = 4.f/3.f;
    cam[0xd4/4] = 2;
    cam[0xd8/4] = 5;
    project(base, offset);
    project(base, offset);
    if (ready != 1 || cam[0xd0/4] != 16.f/9.f ||
        cam[0xd4/4] != 1.5f || cam[0xd8/4] != 5) return 1;
    cam[0xb0/4] = 256;
    cam[0xd0/4] = 4.f/3.f;
    project(base, offset);
    return ready != 1 || cam[0xd4/4] != 1.5f;
}

#ifndef HOST_CHECK
extern unsigned nx_heap(void **address, uint64_t bytes);
static int heap_status;
static int test_heap(int fresh)
{
    const unsigned bytes = 768u*1024*1024;
    void *memory = 0;
    uint64_t limit = nx_info(6), used = nx_info(7);
    if (!fresh || !used || limit <= used || limit-used < bytes+64u*1024*1024) {
        LOG(" FABLE-P03 HEAP SKIP ");
        return 0;
    }
    heap_status=-1;
    if (nx_heap(&memory, bytes) || !memory) {
        LOG(" FABLE-P03 HEAP FAIL ");
        return 1;
    }
    volatile uint32_t *p = memory;
    int bad = 0;
    for (unsigned i=0; i<bytes/4; i+=262144) p[i]=i^0x463032u;
    for (unsigned i=0; i<bytes/4; i+=262144) bad |= p[i]!=(i^0x463032u);
    bad |= camera_check(memory,bytes-256);
    if (nx_heap(&memory,0)) bad=1;
    if (bad) LOG(" FABLE-P03 HEAP FAIL ");
    else LOG(" FABLE-P03 HEAP PASS ");
    heap_status=bad ? -1 : 1;
    return bad;
}
#endif

int diagnose(int fresh)
{
    int failed = 0;
    LOG("FABLE-P03 BEGIN ");
    volatile float cam[128];
    int camera_bad=camera_check(cam,256);
    if (camera_bad) { LOG("FABLE-P03 CAMERA FAIL "); failed=1; }
    else LOG("FABLE-P03 CAMERA PASS ");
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
    info("FABLE-P03 memory limit bytes 0x",6);
    info("FABLE-P03 memory used bytes 0x",7);
    info("FABLE-P03 ASLR bytes 0x",13);
    failed |= test_heap(fresh);
#endif
    if (failed) LOG("FABLE-P03 END FAIL");
    else LOG("FABLE-P03 END PASS");
#ifndef HOST_CHECK
    /* Eden may truncate its file at a buffer boundary on process exit.
       Repeat the measured result, never the allocation or camera tests. */
    for (unsigned i=0;i<48;i++) {
        LOG(" FABLE-P03 SUMMARY ");
        if (camera_bad) LOG("CAMERA FAIL ");
        else LOG("CAMERA PASS ");
        if (heap_status>0) LOG("HEAP PASS ");
        else if (heap_status<0) LOG("HEAP FAIL ");
        else LOG("HEAP SKIP ");
        if (failed) LOG("END FAIL ");
        else LOG("END PASS ");
        nx_wait(100000000ULL);
    }
#endif
    return failed;
}

#ifdef HOST_CHECK
int main(void) { return diagnose(0); }
#endif

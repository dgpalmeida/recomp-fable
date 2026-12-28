/* Window thread only. No GL tracing, filesystem access or mode changes on F8. */
static struct { uint32_t pixels[640 * 480]; LONG flip; } shots[4];
static unsigned shot_count;
static DWORD last_shot;

static void snapshot_take(void)
{
    DWORD now = GetTickCount();
    if (!s_rgb || !shown || s_fb_width != 640 || s_fb_height != 480 ||
        shot_count >= 4 || (shot_count && (DWORD)(now - last_shot) < 1500))
        return;
    memcpy(shots[shot_count].pixels, s_rgb, sizeof shots[0].pixels);
    shots[shot_count++].flip = shown;
    last_shot = now;
}

static void snapshot_flush(void)
{
    if (s_fb_width != 640 || s_fb_height != 480) return;
    for (unsigned i = 0; i < shot_count; ++i) {
        char path[64];
        snprintf(path, sizeof path, "snapshot-%u-flip-%ld.bmp", i + 1, shots[i].flip);
        if (snapshot_write(path, shots[i].pixels))
            fprintf(stderr, "[PREVIEW] could not save %s\n", path);
    }
}

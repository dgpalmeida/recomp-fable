/* Window thread owns the pixels. Render thread only posts a request. */
static volatile LONG probe_request, shot_request;
int preview_requested(void) { return InterlockedExchange(&probe_request, 0) != 0; }
void preview_shot(int id)
{
    LONG previous = InterlockedExchange(&shot_request, id);
    if (previous) fprintf(stderr, "[PREVIEW] missed shot %ld\n", previous);
}

static void preview_capture(void)
{
    LONG id = InterlockedExchange(&shot_request, 0);
    if (!id) return;
    char path[64];
    snprintf(path, sizeof path, "preview-%ld-%ld.bmp", id / 10, id % 10);
    int result = xbox_FramebufferDumpBmp(path);
    fprintf(stderr, "[PREVIEW] file=%s flip=%ld status=%d\n", path, copied_flip, result);
}

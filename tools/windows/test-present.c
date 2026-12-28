/* Smoke-test the D3D11 presenter without launching the game or showing a window. */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include "gpu_present.h"

int main(void)
{
    static uint32_t pixels[640 * 480];
    HWND w = CreateWindowW(L"STATIC", L"Test", WS_POPUP, 0, 0, 640, 480,
                           NULL, NULL, NULL, NULL);
    if (!w) return 1;
    if (!gpu_present_init(w, 640, 480) || !gpu_present_active()) return 2;
    for (int i = 0; i < 6; ++i) {
        if (i == 3 && !SetWindowPos(w, NULL, 0, 0, 800, 600, SWP_NOACTIVATE | SWP_NOZORDER))
            return 3;
        pixels[i] = 0x00ffffff;
        gpu_present_frame(pixels);
        if (!gpu_present_active()) return 4;
    }
    gpu_present_shutdown();
    DestroyWindow(w);
    puts("Initialized, submitted six frames and resized the hidden window");
    return 0;
}

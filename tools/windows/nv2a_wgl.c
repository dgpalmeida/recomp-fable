/* Offscreen context owned by the pushbuffer executor. The Win32 window
 * continues to display the guest framebuffer. */
#include <windows.h>
#include <GL/glcorearb.h>
#include <GL/wglext.h>
#include <stdio.h>
#include <stdint.h>
#include "nv2a_gl_api.h"

static HWND window;
static HDC dc;
static HGLRC context;

static PROC resolve_gl(const char *name)
{
    PROC proc = wglGetProcAddress(name);
    if ((uintptr_t)proc <= 3 || (intptr_t)proc == -1)
        proc = GetProcAddress(GetModuleHandleW(L"opengl32.dll"), name);
    if (!proc) fprintf(stderr, "[WGL] Missing %s\n", name);
    return proc;
}

void nv2a_gl_context_destroy(void)
{
    if (context) {
        wglMakeCurrent(NULL, NULL);
        wglDeleteContext(context);
    }
    if (dc) ReleaseDC(window, dc);
    if (window) DestroyWindow(window);
    context = NULL;
    dc = NULL;
    window = NULL;
}

int nv2a_gl_context_create(void)
{
    PIXELFORMATDESCRIPTOR pfd = {
        .nSize = sizeof pfd, .nVersion = 1,
        .dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL,
        .iPixelType = PFD_TYPE_RGBA, .cColorBits = 32, .cDepthBits = 24
    };
    const int attrs[] = {
        WGL_CONTEXT_MAJOR_VERSION_ARB, 3, WGL_CONTEXT_MINOR_VERSION_ARB, 3,
        WGL_CONTEXT_PROFILE_MASK_ARB, WGL_CONTEXT_CORE_PROFILE_BIT_ARB, 0
    };
    window = CreateWindowW(L"STATIC", L"NV2A", WS_POPUP, 0, 0, 32, 32,
                           NULL, NULL, NULL, NULL);
    if (!window || !(dc = GetDC(window))) goto fail;
    int format = ChoosePixelFormat(dc, &pfd);
    if (!format || !SetPixelFormat(dc, format, &pfd)) goto fail;
    context = wglCreateContext(dc);
    if (!context || !wglMakeCurrent(dc, context)) goto fail;
    PFNWGLCREATECONTEXTATTRIBSARBPROC create =
        (PFNWGLCREATECONTEXTATTRIBSARBPROC)resolve_gl("wglCreateContextAttribsARB");
    if (!create) goto fail;
    HGLRC core = create(dc, NULL, attrs);
    if (!core) goto fail;
    wglMakeCurrent(NULL, NULL);
    wglDeleteContext(context);
    context = core;
    if (!wglMakeCurrent(dc, core)) goto fail;
    /* Generated from the functions used by the pinned renderer. */
    #include "wgl_load.inc"
    return 1;
fail:
    fprintf(stderr, "[WGL] Context setup failed (%lu)\n", GetLastError());
    nv2a_gl_context_destroy();
    return 0;
}

/* Compile shaders synchronously on this context for the first prototype. */
int nv2a_gl_context_lost(void) { return 0; }
int nv2a_gl_shared_context_create(void) { return 0; }
int nv2a_gl_shared_context_bind(void) { return 0; }
void nv2a_gl_shared_context_unbind(void) {}
void nv2a_gl_shared_context_destroy(void) {}
int nv2a_gl_context_share_window(char *why, size_t n)
{
    snprintf(why, n, "Win32 framebuffer readback");
    return 0;
}
int nv2a_gl_context_shared(void) { return 0; }
void nv2a_gl_context_unshare(void) {}

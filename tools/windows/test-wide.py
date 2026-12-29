"""Exercise generated camera math, buffer ownership and actual D3D11 viewports."""
import os
from pathlib import Path
import runpy
import subprocess
import tempfile
import sys

cfg = runpy.run_path(str(Path(__file__).with_name('build-fibers.py')))
out = cfg['HERE'].parent / 'oak-wide'
spec = next(x.strip('"') for x in (out/'wide.rsp').read_text().splitlines() if '-specs=' in x)
fb = (out/'fb_wide.c').read_text(encoding='utf8')
cam = (out/'recomp_0052.c').read_text(encoding='utf8')
if '--overlay' in sys.argv:
    out = out.parent/'oak-overlay'
    fb = (out/'fb_wide.c').read_text(encoding='utf8')
start = cam.index('    if (MEMF(ebx + 0xB0) == 640.0f')
formula = cam[start:cam.index('\n    }', start)+6]
start = fb.index('static int fb_copy_presented_frame(')
exchange = fb[start:fb.index('\n}', start)+2]
test = r'''
#include "gpu_wide.c"
#include <assert.h>
static int wide, ready;
int fable_present_wide(void) { return wide; }
void fable_camera_ready(void) { ready = 1; }
static float cam[64];
#define MEMF(at) cam[(at)/4]
static void project(void) {
    int ebx = 0;
''' + formula + r'''
}
static SRWLOCK s_present_lock = SRWLOCK_INIT;
static HANDLE frame_event;
static int s_present_idx, copied_flip, published, copied_wide, published_wide;
static int copied_tris, published_tris, rotated, s_pvideo_source;
static uint32_t pool[3][640*480], *s_rgb = pool[2], *s_present[] = {pool[0],pool[1]};
static unsigned s_fb_width = 640, s_fb_height = 480;
''' + exchange + r'''
int main(void) {
    MEMF(0xB0)=640; MEMF(0xB4)=480; MEMF(0xD0)=4.f/3;
    MEMF(0xD4)=1.5f; MEMF(0xD8)=2;
    project();
    assert(ready && MEMF(0xD0)==16.f/9 && MEMF(0xD4)==1.125f && MEMF(0xD8)==2);
    project();
    assert(MEMF(0xD4)==1.125f);
    MEMF(0xB0)=256; MEMF(0xB4)=256; MEMF(0xD0)=4.f/3;
    project();
    assert(MEMF(0xD4)==1.125f);
    for (int i=1; i<=600; ++i) {
        published=i; s_present_idx ^= 1; rotated=0;
        published_wide=(i%4)!=0; s_pvideo_source=(i%7)==0;
        s_present[s_present_idx][0]=i;
        s_present[s_present_idx][640*480-1]=i;
        if (i%9==0) continue;
        assert(fb_copy_presented_frame(s_rgb));
        assert(rotated==(published_wide && !s_pvideo_source));
        assert(fb_copy_presented_frame(s_rgb) && copied_flip==i);
        assert(s_rgb[0]==(unsigned)i && s_rgb[640*480-1]==(unsigned)i);
        assert(s_rgb!=s_present[0] && s_rgb!=s_present[1] && s_present[0]!=s_present[1]);
    }
    LARGE_INTEGER freq, begin, end;
    QueryPerformanceFrequency(&freq);
    s_pvideo_source=0;
    volatile unsigned checksum=0;
    for (int round=0; round<10; ++round) {
        for (int lane=0; lane<2; ++lane) {
            published_wide=(lane+round)%2;
            QueryPerformanceCounter(&begin);
            for (unsigned i=0; i<240; ++i) {
                published++; s_present_idx^=1; rotated=0;
                s_present[s_present_idx][i]=i+1;
                assert(fb_copy_presented_frame(s_rgb));
                checksum+=s_rgb[i];
            }
            QueryPerformanceCounter(&end);
            printf("handoff %d %.4f\n",published_wide,
                   1e6*(end.QuadPart-begin.QuadPart)/(freq.QuadPart*240.0));
        }
    }
    assert(checksum==20*240*241/2);
    HWND w=CreateWindowW(L"STATIC",L"Aspect test",WS_POPUP,0,0,1280,720,NULL,NULL,NULL,NULL);
    assert(w && gpu_present_init(w,640,480));
    for (int i=0;i<6;++i) {
        int width=i<2?1280:i<4?1920:1024, height=i<2?720:i<4?1080:768;
        assert(SetWindowPos(w,NULL,0,0,width,height,SWP_NOACTIVATE|SWP_NOZORDER));
        wide=i%2;
        gpu_present_frame(s_rgb);
        D3D11_VIEWPORT vp={0};
        UINT n=1;
        ID3D11DeviceContext_RSGetViewports(s_ctx,&n,&vp);
        printf("%dx%d wide=%d viewport=%.0fx%.0f +%.0f,%.0f\n",width,height,wide,
               vp.Width,vp.Height,vp.TopLeftX,vp.TopLeftY);
        assert(n==1 && vp.Width==(wide?width:height*4/3));
        assert(vp.Height==(wide?width*9/16:height));
        assert(vp.TopLeftX*2+vp.Width==width && vp.TopLeftY*2+vp.Height==height);
    }
    gpu_present_shutdown();
    DestroyWindow(w);
    return 0;
}
'''
with tempfile.TemporaryDirectory(dir=out) as tmp:
    path = Path(tmp)
    (path/'test.c').write_text(test, encoding='utf8')
    subprocess.run([cfg['GCC'], spec, '-std=gnu11', '-O2', '-I'+str(out),
                    '-I'+str(cfg['SRC']/'video'), 'test.c', '-ld3d11', '-ld3dcompiler',
                    '-ldxguid', '-luser32', '-o', 'test.exe'], cwd=path, check=True)
    for legacy in ('0', '1'):
        result = subprocess.run([path/'test.exe'], cwd=path, check=True, timeout=25,
                                stdout=subprocess.PIPE, text=True,
                                env=dict(os.environ, FABLE_LEGACY_PRESENT=legacy, RECOMP_D3D_PRESENT='1'))
        from statistics import median
        lines = result.stdout.splitlines()
        for lane in (0, 1):
            times = [float(x.split()[2]) for x in lines if x.startswith(f'handoff {lane} ')]
            print('copy' if not lane else 'swap', 'median us', median(times))
        print('\n'.join(x for x in lines if not x.startswith('handoff ')))

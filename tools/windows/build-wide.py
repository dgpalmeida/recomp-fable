"""Isolated 16:9 trial based on oak26depth. No changes to the XBE or gen/."""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess

cfg = runpy.run_path(str(Path(__file__).with_name("build-fibers.py")))
opt = runpy.run_path(str(Path(__file__).with_name("build-optimized.py")))
base = cfg['HERE'].parent / 'oak-depth'
out = base.parent / 'oak-wide'
out.mkdir(exist_ok=True)
patch = cfg['replace']
gcc = cfg['GCC']
gen = opt['GEN']
display = Path(__file__).resolve().parents[1] / 'display'
(out / 'display-policy.h').write_bytes((display / 'display-policy.h').read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


parent = json.loads((base/'build.json').read_text())
if parent['exe'] != parent_sha(base/'fibers-depth.exe') or parent['generator'] != 'depth-v1':
    raise ValueError('Expected depth build')
lines = (base/'depth.rsp').read_text(encoding='utf8').splitlines()


def substitute(old, new):
    name = f'"{old.as_posix()}"'
    if lines.count(name) != 1:
        raise ValueError(f'Unexpected input: {name}')
    lines[lines.index(name)] = f'"{new.as_posix()}"'


def title_module(index, start, anchor, replacement):
    name = f'recomp_{index:04d}'
    original = (gen/(name + '.c')).read_text(encoding='utf8')
    begin = original.index('void sub_' + start + '(void)\n{')
    end = original.index('\n}', begin)
    body = patch(original[begin:end], anchor, replacement)
    code = out/(name + '.c')
    code.write_text(original[:begin] + body + original[end:], encoding='utf8')
    manifest = json.loads((base.parent/'oak-o2/build.json').read_text())
    if digest(opt['CLANG']) != manifest['compiler']:
        raise ValueError('Title compiler changed')
    obj = code.with_suffix('.o')
    subprocess.run([opt['CLANG'], *manifest['flags'], '-c', code, '-o', obj], check=True)
    substitute(base.parent/'oak-o2'/obj.name, obj)


# Camera and bars identified by XRecomp 4f0bb87436. Preserve vertical FOV
# instead of changing Fable's input display size, which also changes its FOV.
anchor = 'MEMF(ebx + 0xD8) = (float)fp_top(); fp_pop(); /* fstp */'
title_module(52, '00132D00', anchor, anchor + '''
    if (MEMF(ebx + 0xB0) == 640.0f && MEMF(ebx + 0xB4) == 480.0f &&
        MEMF(ebx + 0xD0) > 1.332f && MEMF(ebx + 0xD0) < 1.335f) {
        MEMF(ebx + 0xD4) *= 0.75f;
        MEMF(ebx + 0xD0) = 16.0f / 9.0f;
        extern void fable_camera_ready(void);
        fable_camera_ready();
    }''')
anchor = 'MEMF(ecx + 0x8C) = xmm0.f[0]; /* movss */'
title_module(92, '0023EB70', anchor, '''if (xmm0.f[0] > 1.7776f && xmm0.f[0] < 1.7779f)
        xmm0.f[0] = 4.0f / 3.0f;
    ''' + anchor)

fb = (base/'fb_depth.c').read_text(encoding='utf8')
fb = patch(fb, 'static LONG published, copied_flip, shown;', '''#include "display-policy.h"
static LONG published, copied_flip, shown;
static FableScene scene;
static volatile LONG camera_ready;
void fable_camera_ready(void) {
    if (!camera_ready) InterlockedExchange(&camera_ready, 1);
}
static int source_wide, published_wide, copied_wide, current_wide, rotated;
static uint32_t source_tris, published_tris, copied_tris;
static struct { LONG flip; uint32_t tris; int wide; } changes[256];
static unsigned nchanges;
int fable_present_wide(void) { return current_wide; }
static void save_display(void) {
    FILE *f = fopen("display.csv", "w");
    if (!f) return;
    fprintf(f, "flip,tris,wide\\n");
    for (unsigned i = 0; i < nchanges; ++i)
        fprintf(f, "%ld,%u,%d\\n", changes[i].flip, changes[i].tris, changes[i].wide);
    fclose(f);
}''')
fb = patch(fb, 'void xbox_FramebufferWindowFrameTris(uint32_t tris) { (void)tris; }',
           '''void xbox_FramebufferWindowFrameTris(uint32_t tris) {
    source_tris = tris;
    source_wide = camera_ready && fable_scene(&scene, tris, 0);
}''')
fb = patch(fb, '    published = s_flips;', '''    published = s_flips;
    published_wide = source_wide;
    published_tris = source_tris;
    rotated = 0;''')
# Three allocated buffers. Exchange ownership under the publisher lock on
# scene frames. On a repeated paint keep s_rgb. Keep video compositing on
# the copy path so the overlay never contaminates an unmodified 2D frame.
fb = patch(fb, 'AcquireSRWLockShared(&s_present_lock);','AcquireSRWLockExclusive(&s_present_lock);')
fb = patch(fb, 'ReleaseSRWLockShared(&s_present_lock);','ReleaseSRWLockExclusive(&s_present_lock);')
fb = patch(fb, '''        memcpy(dst, s_present[s_present_idx],
               (size_t)s_fb_width * s_fb_height * 4);''', '''        copied_wide = published_wide;
        copied_tris = published_tris;
        if (!rotated) {
            if (copied_wide && !s_pvideo_source) {
                s_rgb = s_present[s_present_idx];
                s_present[s_present_idx] = dst;
                rotated = 1;
            } else {
                memcpy(dst, s_present[s_present_idx], (size_t)s_fb_width * s_fb_height * 4);
            }
        }''')
mark = '            paced = fb_show(hwnd, hdc, &bi);\n            if (shown != copied_flip)'
fb = patch(fb, mark, '''            int next_wide = copied_wide && !s_pvideo_source;
            if ((!nchanges || next_wide != current_wide) && nchanges < 256) {
                changes[nchanges].flip = copied_flip;
                changes[nchanges].tris = copied_tris;
                changes[nchanges++].wide = next_wide;
            }
            current_wide = next_wide;
''' + mark)
fb = patch(fb, '            save_times();', '            save_times();\n            save_display();')
fb = patch(fb, 'r.bottom = (LONG)s_fb_height * scale;', 'r.bottom = 360 * scale;')
first = fb.index('    if (cw != lw || ch != lh)')
last = fb.index('    SetStretchBltMode', first)
fb = fb[:first] + '''    static int last_wide = -1;
    if (cw != lw || ch != lh || last_wide != current_wide) {
        FillRect(hdc, &c, (HBRUSH)GetStockObject(BLACK_BRUSH));
        lw = cw; lh = ch; last_wide = current_wide;
    }
    FableRect rect = fable_fit(cw, ch, current_wide);
    w = rect.w; h = rect.h;
''' + fb[last:]
compile_obj = cfg['compile_clang']
compile_obj.__globals__['HERE'] = out
substitute(base/'fb_depth.o', compile_obj('fb_wide', fb))

gpu = (base/'gpu_present.c').read_text(encoding='utf8')
gpu = patch(gpu, '#include "gpu_present.h"', '''#include "gpu_present.h"
#include "display-policy.h"
extern int fable_present_wide(void);''')
gpu = patch(gpu, '    float sx, sy;', '    FableRect fit;')
first = gpu.index('    sx = (float)s_bw')
last = gpu.index('    vp.MinDepth', first)
gpu = gpu[:first] + '''    fit = fable_fit(s_bw, s_bh, fable_present_wide());
    vp.Width = (float)fit.w; vp.Height = (float)fit.h;
    vp.TopLeftX = (float)fit.x; vp.TopLeftY = (float)fit.y;
''' + gpu[last:]
gpu_file = out/'gpu_wide.c'
gpu_file.write_text(gpu, encoding='utf8')
gpu_obj = gpu_file.with_suffix('.o')
subprocess.run([gcc, '-O3', '-std=gnu11', '-DNDEBUG', '-DNOMINMAX', '-DWIN32_LEAN_AND_MEAN',
                '-I' + str(cfg['SRC']/'video'), '-c', gpu_file, '-o', gpu_obj], check=True)
substitute(base/'gpu_present.o', gpu_obj)
exe = out/'fibers-wide.exe'
tmp = exe.with_suffix('.tmp.exe')
lines[1] = f'"{tmp.as_posix()}"'
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out/'wide.rsp'
rsp.write_text('\n'.join(lines) + '\n', encoding='utf8')
subprocess.run([gcc, '@' + str(rsp)], check=True)
tmp.replace(exe)
info = dict(exe=digest(exe), base=parent['exe'], generator=parent['generator'], aspect='16:9')
(out/'build.json').write_text(json.dumps(info, indent=2))
print(info)

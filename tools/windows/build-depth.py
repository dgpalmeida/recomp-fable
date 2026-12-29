"""Desktop GL depth clamp for program draws, based on XRecomp c71b7b787.
Requires a completed build-catalog.py --preview. No guest ABI changes.
"""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess

cfg = runpy.run_path(str(Path(__file__).with_name("build-fibers.py")))
runs, src, gcc = (cfg[k] for k in ("HERE", "SRC", "GCC"))
base = runs.parent / 'oak-snapshot'
out = runs.parent / 'oak-depth'
out.mkdir(exist_ok=True)
patch = cfg['replace']
compile_obj = cfg['compile_clang']
compile_obj.__globals__['HERE'] = out


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


parent = json.loads((base / 'build.json').read_text())
if parent_sha(base / 'fibers-snapshot.exe') != parent['exe'] or digest(base / 'nv2a_gl.c') != parent['source']:
    raise RuntimeError('Unexpected snapshot build')
(out / 'nv2a_gl_api.h').write_bytes((base / 'nv2a_gl_api.h').read_bytes())
gen = runpy.run_path(str(Path(__file__).with_name('depth-shader.py')))
vs = gen['generator']((runs / 'nv2a_gl_vsh.c').read_text(encoding='utf8'))
vs_obj = compile_obj('nv2a_gl_vsh', vs)

# The executor calls draw_program synchronously on the thread that owns s_reg.
pb = (src / 'kernel/nv2a_pb_exec.c').read_text(encoding='utf8')
pb = patch(pb, '#define NV_TLS __declspec(thread)', '#define NV_TLS __thread')
pb = patch(pb, 'static int s_cap_pre_fg;', 'static int s_cap_pre_fg __attribute__((unused));')
if 'if (!s_backend->draw_program(&surf, &batch))' not in pb or 'static uint32_t s_reg[0x2000 / 4]' not in pb:
    raise ValueError('Executor changed')
pb += '\nint oak_depth_requested(void) { return (s_reg[0x1D78 / 4] & 0xf0u) == 0x10u; }\n'
pb_src = out / 'nv2a_pb_exec.c'
pb_src.write_text(pb, encoding='utf8')
pb_obj = pb_src.with_suffix('.o')
flags = '-DNOMINMAX -DWIN32_LEAN_AND_MEAN -O3 -DNDEBUG -std=gnu11 -Wall -Wextra -Wno-unused-parameter -O2'.split()
includes = ['-I' + str(src / name) for name in ('kernel', '', 'platform', 'apu', 'usb', 'input')]
subprocess.run([gcc, *flags, *includes, '-c', pb_src, '-o', pb_obj], check=True)

# Flip-model presentation with a legacy fallback. The original code already
# rebinds the RTV and clears the full back buffer before every draw.
present = (src / 'video/gpu_present.c').read_text(encoding='utf8')
start = present.index('    hr = D3D11CreateDeviceAndSwapChain(')
end = present.index('    if (FAILED(hr))', start)
create = present[start:end]
present = patch(present, create, '''    const char *legacy = getenv("FABLE_LEGACY_PRESENT");
    if (!legacy || legacy[0] != '1') {
        sd.BufferCount = 2;
        sd.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
    }
''' + create + '''    if (FAILED(hr) && sd.BufferCount == 2) {
        sd.BufferCount = 1;
        sd.SwapEffect = DXGI_SWAP_EFFECT_DISCARD;
''' + create + '''    }
    if (SUCCEEDED(hr))
        fprintf(stderr, "  [D3D] swap buffers=%u effect=%d\\n", sd.BufferCount, (int)sd.SwapEffect);
''')
present_src = out / 'gpu_present.c'
present_src.write_text(present, encoding='utf8')
present_obj = present_src.with_suffix('.o')
subprocess.run([gcc, *flags[:5], *includes, '-I' + str(src/'video'), '-c', present_src, '-o', present_obj], check=True)

# Preserve input reports and watchdog checks. Avoid the per-second ISR trace
# and the descriptor walk every five seconds unless explicitly requested.
usb = (src / 'usb/ohci.c').read_text(encoding='utf8')
for decl in ('uint32_t setup_pending[USB_GAMEPAD_MAX]', 'int ctrl_len[USB_GAMEPAD_MAX]',
             'ctrl_sent[USB_GAMEPAD_MAX]'):
    usb = patch(usb, decl + (',' if 'sent' not in decl else ';'),
                decl + ' = {0}' + (',' if 'sent' not in decl else ';'))
usb = patch(usb, 'if (n >= 20 && stats)\n            now = (unsigned long)GetTickCount();',
            '''if (n >= 20 && stats) {
            if (n == 20 && !getenv("FABLE_USB_VERBOSE")) stats = 0;
            else now = (unsigned long)GetTickCount();
        }''')
usb = patch(usb, '            uint32_t seen[8] = {0};', r'''            if (!getenv("FABLE_USB_VERBOSE")) {
                last = now;
                fprintf(stderr, "  [OHCI%d] stats: %u periodic transfers; reports %lu setups %lu\n",
                        hc->index, total, s_n_report, s_n_ctrl);
                return completed;
            }
            uint32_t seen[8] = {0};''')
usb_src = out / 'ohci.c'
usb_src.write_text(usb, encoding='utf8')
usb_obj = usb_src.with_suffix('.o')
subprocess.run([gcc, *flags, *includes, '-c', usb_src, '-o', usb_obj], check=True)

gl = (base / 'nv2a_gl.c').read_text(encoding='utf8')
helper = Path(__file__).with_name('item-query.inc').read_text(encoding='utf8')
anchor = 'static int gl_draw_program(const Nv2aSurface *s, const Nv2aBatch *b)\n{'
gl = patch(gl, anchor, helper + '\n' + anchor)
gl = patch(gl, '    if (!(zmin >= 0.0f && zmin < zmax))',
           '''    const int clamp_z = oak_depth_requested() && zmin >= 0.0f &&
        rs->depth_max >= zmin && rs->depth_max > 0.0f && rs->depth_max <= zmax;
    if (clamp_z || !(zmin >= 0.0f && zmin < zmax))''')
gl = patch(gl, 'v[3] = 0.0f;                    /* GL clips near and far itself (set_near_mode) */',
           'v[3] = clamp_z ? rs->depth_min : 0.0f;')
gl = patch(gl, '    v[2] = zmin;', '    v[2] = zmin;\n    v[3] = clamp_z ? rs->depth_max : 0.0f;')
draw = '    glDrawElements(prim_setup(b, p, t.rt ? t.sc : 1.0f), (GLsizei)pb->index_count,'
gl = patch(gl, draw, '    int measuring = !query && !rs->zpass_enable && item_begin(s, b, clamp_z);\n' + draw)
end = '                   GL_UNSIGNED_SHORT, (const void *)ioff);'
gl = patch(gl, end, end + '\n    if (measuring) { glEndQuery(GL_SAMPLES_PASSED); item_pending = 1; }')
gl = patch(gl, '    s_frame++;', '    s_frame++;\n    if (s_init > 0) item_poll();')
gl = patch(gl, '    job_shutdown(lost);', '''    if (!lost && item_q) glDeleteQueries(1, &item_q);
    item_pending = item_q = item_last = 0;
    job_shutdown(lost);''')
gl_obj = compile_obj('nv2a_gl', gl)
fb = (base / 'fb_snapshot.c').read_text(encoding='utf8')
fb = patch(fb, '            snapshot_flush();', '''            snapshot_flush();
            extern void oak_save_samples(void);
            oak_save_samples();''')
fb_obj = compile_obj('fb_depth', fb)
lines = (base / 'catalog.rsp').read_text(encoding='utf8').splitlines()
for old, new in [(runs / 'nv2a_gl_vsh.o', vs_obj), (base / 'nv2a_gl.o', gl_obj), (base / 'fb_snapshot.o', fb_obj)]:
    key = f'"{old.as_posix()}"'
    if lines.count(key) != 1:
        raise ValueError(key)
    lines[lines.index(key)] = f'"{new.as_posix()}"'
for obj in (pb_obj, usb_obj, present_obj):
    lines.insert(2, f'"{obj.as_posix()}"')
exe = out / 'fibers-depth.exe'
tmp = exe.with_suffix('.tmp.exe')
lines[1] = f'"{tmp.as_posix()}"'
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out / 'depth.rsp'
rsp.write_text('\n'.join(lines) + '\n', encoding='utf8')
subprocess.run([gcc, '@' + str(rsp)], check=True)
tmp.replace(exe)
manifest = dict(exe=digest(exe), base=parent['exe'], generator='depth-v1', source=digest(out/'nv2a_gl.c'))
(out/'build.json').write_text(json.dumps(manifest, indent=2))
print(manifest)

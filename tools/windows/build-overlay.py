"""Isolated oak28 test. The previous camera and shader binaries remain usable."""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess

here = Path(__file__).resolve().parent
cfg = runpy.run_path(str(here/'build-fibers.py'))
root = cfg['HERE'].parent
wide, depth, out = [root/x for x in ('oak-wide', 'oak-depth', 'oak-overlay')]
out.mkdir(exist_ok=True)
patch = cfg['replace']
compile_obj = cfg['compile_clang']
compile_obj.__globals__['HERE'] = out
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
parent = json.loads((wide/'build.json').read_text())
if parent_sha(wide/'fibers-wide.exe') != parent['exe'] or parent['generator'] != 'depth-v1':
    raise ValueError('Expected oak27wide')
for src in (wide/'display-policy.h', depth/'nv2a_gl_api.h'):
    (out/src.name).write_bytes(src.read_bytes())
fb = (wide/'fb_wide.c').read_text(encoding='utf8')
fb += '\nint oak_wide_source(void) { return source_wide; }\n'
gl = (depth/'nv2a_gl.c').read_text(encoding='utf8')
anchor = 'static void gl_draw(const Nv2aSurface *s, const Nv2aBatch *b)'
gl = patch(gl, anchor, (here/'overlay.inc').read_text() + '\n' + anchor)
anchor = '    glDrawArrays(prim_setup(b, p, t.rt ? t.sc : 1.0f), (GLint)first, (GLsizei)b->count);'
gl = patch(gl, anchor, '    FontView font = font_begin(s,b);\n'+anchor+'\n    font_end(&font);')
start = gl.index('    int measuring = !query')
end = gl.index('    if (!pb->raw)', start)
gl = gl[:start] + '''    FontView font = font_begin(s,b);
    GLenum prim = prim_setup(b, p, t.rt ? t.sc : 1.0f);
    int item = !query && oak_candidate(s,b);
    int measuring = !query && !rs->zpass_enable && item_begin(s,b,clamp_z);
    unsigned i = __atomic_load_n(&item_count, __ATOMIC_RELAXED);
    unsigned mode = item && measuring ? i % 4 : 0;
    if (measuring) probe_mode[i] = mode;
    if (mode) {
        /* Depth and color writes off. No guest query or stencil side effects. */
        int mask = s_sh.cmask, cull = s_sh.cap[SH_CULL], z = s_sh.cap[SH_DEPTH];
        sh_color_mask(0,0,0,0);
        sh_depth_mask(0);
        if (mode & 1) sh_cap(SH_CULL,GL_CULL_FACE,0);
        if (mode & 2) sh_cap(SH_DEPTH,GL_DEPTH_TEST,0);
        glDrawElements(prim,pb->index_count,GL_UNSIGNED_SHORT,(const void *)ioff);
        glEndQuery(GL_SAMPLES_PASSED);
        item_pending = 1;
        sh_cap(SH_CULL,GL_CULL_FACE,cull);
        sh_cap(SH_DEPTH,GL_DEPTH_TEST,z);
        sh_depth_mask(1);
        sh_color_mask(mask&1,mask&2,mask&4,mask&8);
    }
    if (item) {
        __atomic_fetch_add(&model_draws, 1, __ATOMIC_RELAXED);
        glDepthRange(0.0, 0.001);
    }
    glDrawElements(prim,pb->index_count,GL_UNSIGNED_SHORT,(const void *)ioff);
    if (item) glDepthRange((double)s_near01, 1.0);
    if (measuring && !mode) { glEndQuery(GL_SAMPLES_PASSED); item_pending = 1; }
    font_end(&font);
''' + gl[end:]
gl = patch(gl, 'texture,cull,low,high', 'texture,cull,low,high,probe')
gl = patch(gl, r'%08X,%u,%.9g,%.9g\n', r'%08X,%u,%.9g,%.9g,%u\n')
gl = patch(gl, 'v->cull, v->low, v->high);', 'v->cull, v->low, v->high, probe_mode[i]);')
gl = patch(gl, 'void oak_save_samples(void)\n{', r'''void oak_save_samples(void)
{
    fprintf(stderr,"[overlay] hud=%u\n",__atomic_load_n(&hud_draws,__ATOMIC_RELAXED));
    fprintf(stderr,"[overlay] font=%u model=%u\n", __atomic_load_n(&font_draws,__ATOMIC_RELAXED),
            __atomic_load_n(&model_draws,__ATOMIC_RELAXED));''')
lines = (wide/'wide.rsp').read_text(encoding='utf8').splitlines()
for old, code in ((wide/'fb_wide.o', fb), (depth/'nv2a_gl.o', gl)):
    key = f'"{old.as_posix()}"'
    if lines.count(key) != 1:
        raise ValueError(key)
    lines[lines.index(key)] = '"' + compile_obj(old.stem, code).as_posix() + '"'
exe = out/'fibers-overlay.exe'
tmp = exe.with_suffix('.tmp.exe')
lines[1] = f'"{tmp.as_posix()}"'
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out/'overlay.rsp'
rsp.write_text('\n'.join(lines)+'\n', encoding='utf8')
subprocess.run([cfg['GCC'], '@'+str(rsp)], check=True)
tmp.replace(exe)
info = dict(exe=digest(exe), base=parent['exe'], generator=parent['generator'], aspect='16:9')
(out/'build.json').write_text(json.dumps(info, indent=2))
print(info)
import sys
sys.path.insert(0, str(here.parent))
from publish_test import publish
print(publish('PC', exe, 'oak29hud'))
exe.unlink()

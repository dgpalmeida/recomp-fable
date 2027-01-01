"""Oak35 visibility-guided depth for 3D item previews."""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess
import sys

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
gl = patch(gl, anchor, '''    FontView font = font_begin(s,b);
    GLenum prim=prim_setup(b,p,t.rt ? t.sc : 1.0f);
    for (int pass=0;pass<hud_pass_count(&font);++pass)
        if (hud_pass(&font,pass)) glDrawArrays(prim,(GLint)first,(GLsizei)b->count);
    font_end(&font);''')
start = gl.index('    int measuring = !query')
end = gl.index('    if (!pb->raw)', start)
gl = gl[:start] + '''    FontView font = font_begin(s,b);
    GLenum prim = prim_setup(b, p, t.rt ? t.sc : 1.0f);
    int item = query ? 0 : oak_candidate(s,b);
    note_geometry(s,b);
    if (item && s_sh.cap[SH_DEPTH] == 1 && s_sh.depth_mask == 1) {
        /* Seed far depth only inside the actual silhouette. The colour pass
           still depth-tests the object's own triangles in their normal order. */
        int mask = s_sh.cmask;
        sh_color_mask(0,0,0,0);
        glDepthFunc(GL_ALWAYS);
        glDepthRange(1.0,1.0);
        glDrawElements(prim,pb->index_count,GL_UNSIGNED_SHORT,(const void *)ioff);
        glDepthRange((double)s_near01,1.0);
        glDepthFunc(s_sh.depth_func);
        sh_color_mask(mask&1,mask&2,mask&4,mask&8);
        __atomic_fetch_add(&model_draws, 1, __ATOMIC_RELAXED);
        if (item==2) __atomic_fetch_add(&learned_draws,1,__ATOMIC_RELAXED);
    }
    int measuring = !query && !rs->zpass_enable && item_begin(s,b,clamp_z);
    if (measuring) probe_mode[__atomic_load_n(&item_count,__ATOMIC_RELAXED)] = item==2 ? 5 : item ? 4 : 0;
    for (int pass=0;pass<hud_pass_count(&font);++pass)
        if (hud_pass(&font,pass)) glDrawElements(prim,pb->index_count,GL_UNSIGNED_SHORT,(const void *)ioff);
    if (measuring) { glEndQuery(GL_SAMPLES_PASSED); item_pending = 1; }
    font_end(&font);
''' + gl[end:]
gl = patch(gl, '} item_rows[256];', '} item_rows[ITEM_CAPACITY];')
gl = patch(gl, '    if (i >= 256) return 0;', '    if (i >= ITEM_CAPACITY) return 0;')
gl = patch(gl, '    item_rows[i].samples = count;', '''    item_rows[i].samples = count;
    item_result(item_rows[i].frame,item_rows[i].tris,item_rows[i].texture,count);''')
gl = patch(gl, 'texture,cull,low,high', 'texture,cull,low,high,probe')
gl = patch(gl, r'%08X,%u,%.9g,%.9g\n', r'%08X,%u,%.9g,%.9g,%u\n')
gl = patch(gl, 'v->cull, v->low, v->high);', 'v->cull, v->low, v->high, probe_mode[i]);')
gl = patch(gl, 'void oak_save_samples(void)\n{', r'''void oak_save_samples(void)
{
    for (int k=0;k<4;k++) fprintf(stderr,"[overlay] corner%d=%u\n", k+1,__atomic_load_n(&anchors[k],__ATOMIC_RELAXED));
    save_panels();
    fprintf(stderr,"[overlay] learned=%u\n",__atomic_load_n(&learned_draws,__ATOMIC_RELAXED));
    fprintf(stderr,"[overlay] panels=%u\n",__atomic_load_n(&panel_count,__ATOMIC_RELAXED));
    fprintf(stderr,"[overlay] split=%u\n",__atomic_load_n(&split_count,__ATOMIC_RELAXED));
    fprintf(stderr,"[overlay] hud=%u\n",__atomic_load_n(&hud_draws,__ATOMIC_RELAXED));
    fprintf(stderr,"[overlay] font=%u model=%u\n", __atomic_load_n(&font_draws,__ATOMIC_RELAXED),
            __atomic_load_n(&model_draws,__ATOMIC_RELAXED));''')
lines = (wide/'wide.rsp').read_text(encoding='utf8').splitlines()
src = cfg['SRC']
pb = (depth/'nv2a_pb_exec.c').read_text(encoding='utf8') + '\n' + (here/'hud-position.inc').read_text()
present = (wide/'gpu_wide.c').read_text(encoding='utf8')
present = patch(present, 'return float4(t.Sample(s, i.uv).rgb, 1);',
    'uint w,h; t.GetDimensions(w,h); float2 res=float2(w,h); '
    'float2 pos=i.uv*res-0.5; float2 f=frac(pos); '
    'float2 sharp=lerp(f,f*f*(3.0-2.0*f),0.65); '
    'return float4(t.SampleLevel(s,(floor(pos)+sharp+0.5)/res,0).rgb,1);')
for folder,name,code in ((depth,'nv2a_pb_exec',pb),(wide,'gpu_wide',present)):
    file = out/(name+'.c')
    file.write_text(code,encoding='utf8')
    obj = file.with_suffix('.o')
    flags = '-DNOMINMAX -DWIN32_LEAN_AND_MEAN -O2 -DNDEBUG -std=gnu11'.split()
    includes = ['-I'+str(src/x) for x in ('kernel','','platform','apu','usb','input','video')]
    subprocess.run([cfg['GCC'],*flags,*includes,'-c',file,'-o',obj],check=True)
    key = '"'+(folder/obj.name).as_posix()+'"'
    if lines.count(key)!=1:
        raise ValueError(key)
    lines[lines.index(key)] = '"'+obj.as_posix()+'"'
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
if '--stage' in sys.argv:
    raise SystemExit(0)
sys.path.insert(0, str(here.parent))
from publish_test import publish
print(publish('PC', exe, 'oak35items'))
exe.unlink()

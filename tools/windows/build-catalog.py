"""Relink oak22 with ordered, budgeted shader warm-up."""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preview', action='store_true', help='Quiet GL reports and enable deferred F8 snapshots')
preview = parser.parse_args().preview

cfg = runpy.run_path(str(Path(__file__).with_name("build-fibers.py")))
runs = cfg["HERE"]
base = runs.parent / "oak-buffered"
out = runs.parent / ("oak-snapshot" if preview else "oak-catalog")
out.mkdir(exist_ok=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


parent = json.loads((base / "build.json").read_text())
if parent_sha(base / "fibers-buffered.exe") != parent["exe"]:
    raise RuntimeError("Unexpected buffered build")
code = (runs / "nv2a_gl.c").read_text(encoding="utf8")
header = runs / "nv2a_gl_api.h"
(out / header.name).write_bytes(header.read_bytes())

patch = cfg['replace']
schedule = Path(__file__).with_name('shader-schedule.inc').read_text(encoding='utf8')
init = 'static void pc_init(void)\n{'
code = patch(code, init, schedule + '\n' + init)
code = patch(code, '    s_pc_on = 1;', '    catalog_init();\n    s_pc_on = 1;')
code = patch(code, 'warm-up %d a frame', 'warm-up up to %d a frame')
code = patch(code, '    while (s_pc_on && n < NV_GL_PCACHE_WARM && s_pc_next < s_pc_nlist) {', '''
    int limit = s_pc_list ? catalog_limit() : 0;
    uint64_t start = limit ? host_now_ns() : 0;
    while (s_pc_on && n < limit && s_pc_next < s_pc_nlist) {
        if (n && host_now_ns() - start >= 1000000ull) break;''')
code = patch(code, '''            s_nwarm++;
        }
    }
    if (s_pc_on && s_pc_list && s_pc_next >= s_pc_nlist) {''', r'''            s_nwarm++;
            catalog_loaded++;
        } else catalog_failed++;
    }
    if (n) {
        uint64_t elapsed = host_now_ns() - start;
        if (elapsed > catalog_max_ns) catalog_max_ns = elapsed;
    }
    if (s_pc_on && s_pc_list && s_pc_next >= s_pc_nlist) {
        fprintf(stderr, "  [CATALOG] frame=%u loaded=%d rejected=%d max_batch_us=%llu\n",
                s_frame, catalog_loaded, catalog_failed, (unsigned long long)(catalog_max_ns / 1000));''')
compile_obj = cfg["compile_clang"]
compile_obj.__globals__["HERE"] = out
if preview:
    # Keep the original resets, shader warnings and error checks. Avoid
    # formatting the long GL statistics block on the presentation path.
    anchor = 'if (s_init > 0 && (s_verbose ? s_frame % 60 == 0 : s_frame % 600 == 0)) {'
    code = patch(code, anchor, anchor + '\n        if (s_verbose) {')
    reset = '        memset(&s_st, 0, sizeof s_st);'
    code = patch(code, reset, '        }\n' + reset)
    window = (runs.parent / 'oak-smooth/fb_smooth.c').read_text(encoding='utf8')
    helper = Path(__file__).with_name('snapshot.inc').read_text(encoding='utf8')
    start = window.index('int xbox_FramebufferDumpBmp(const char *path)\n{')
    end = window.index('\n}', start) + 2
    writer = window[start:end].replace('xbox_FramebufferDumpBmp(const char *path)',
                                       'snapshot_write(const char *path, const uint32_t *pixels)')
    writer = patch(writer, 'if (!s_rgb || !s_fb_va)', 'if (!pixels)')
    writer = patch(writer, ' = s_rgb + ', ' = pixels + ')
    writer = patch(writer, 'line = (uint8_t *)calloc(1, row);',
                   'line = (uint8_t *)calloc(1, row);\n    if (!line) { fclose(f); return -1; }')
    writer = patch(writer, 'fwrite(line, 1, row, f);',
                   'if (fwrite(line, 1, row, f) != row) { free(line); fclose(f); return -1; }')
    writer = writer[:writer.index('    free(line);\n    fclose(f);')] + '    free(line);\n    return fclose(f);\n}'
    window = patch(window, 'static void save_times(void) {',
                   'static ' + writer + '\n' + helper + '\nstatic void save_times(void) {')
    key = '    if (m == WM_KEYDOWN && w == VK_F12) {'
    window = patch(window, key, '    if (m == WM_KEYDOWN && w == VK_F8) {\n'
                   '        if (!(l & (1 << 30))) snapshot_take();\n        return 0;\n    }\n' + key)
    window = patch(window, '            save_times();', '            save_times();\n            snapshot_flush();')
    window_obj = compile_obj('fb_snapshot', window)
obj = compile_obj("nv2a_gl", code)
lines = (base / "buffered.rsp").read_text(encoding="utf8").splitlines()
original = f'"{runs.as_posix()}/nv2a_gl.o"'
if lines.count(original) != 1 or lines[0] != '"-o"' or not lines[-1].startswith('"-Wl,-Map,'):
    raise RuntimeError("Unexpected linker inputs")
lines[lines.index(original)] = f'"{obj.as_posix()}"'
if preview:
    old = f'"{runs.parent.as_posix()}/oak-smooth/fb_smooth.o"'
    if lines.count(old) != 1:
        raise RuntimeError("Unexpected framebuffer input")
    lines[lines.index(old)] = f'"{window_obj.as_posix()}"'
exe = out / ("fibers-snapshot.exe" if preview else "fibers-catalog.exe")
tmp = exe.with_suffix(".tmp.exe")
lines[1] = f'"{tmp.as_posix()}"'
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out / "catalog.rsp"
rsp.write_text("\n".join(lines) + "\n", encoding="utf8")
subprocess.run([cfg["GCC"], "@" + str(rsp)], check=True)
tmp.replace(exe)
manifest = {"exe": digest(exe), "base": parent["exe"], "source": digest(out / "nv2a_gl.c")}
(out / "build.json").write_text(json.dumps(manifest, indent=2))
print(manifest)

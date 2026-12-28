"""Relink the existing O2 title with a frame-driven Windows presenter."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

cfg = runpy.run_path(str(Path(__file__).with_name("build-fibers.py")))
base = cfg["HERE"].parent / "oak-o2"
out = base.parent / "oak-smooth"
out.mkdir(exist_ok=True)
video = cfg["SRC"] / "video"
replace = cfg["replace"]
code = (video / "fb_present.c").read_text(encoding="utf8")
for header in ("gpu_present.h", "pvideo_scanout.h", "../nv2a/nv2a_mmio_hook.h"):
    code = replace(code, f'"{header}"', f'"{(video/header).resolve().as_posix()}"')
code = replace(code, "static volatile LONG s_flips;", "")
anchor = "static SRWLOCK       s_present_lock = SRWLOCK_INIT;"
code = replace(code, anchor, anchor + r"""
static volatile LONG s_flips;
static HANDLE frame_event;
static LONG published, copied_flip, shown;
static SRWLOCK time_lock = SRWLOCK_INIT;
static struct { LARGE_INTEGER flip, picked, returned; } samples[65536];

static void stamp(LONG id, int phase) {
    if (id <= 0 || id >= 65536) return;
    AcquireSRWLockExclusive(&time_lock);
    QueryPerformanceCounter(phase == 0 ? &samples[id].flip :
                            phase == 1 ? &samples[id].picked : &samples[id].returned);
    ReleaseSRWLockExclusive(&time_lock);
}

static void save_times(void) {
    LARGE_INTEGER hz;
    QueryPerformanceFrequency(&hz);
    FILE *f = fopen("frames.csv", "w");
    if (!f) return;
    fprintf(f, "flip,flip_us,pick_us,return_us\n");
    AcquireSRWLockExclusive(&time_lock);
    for (int i = 1; i < 65536 && samples[i].flip.QuadPart; ++i) {
        double us = 1e6 / hz.QuadPart;
        fprintf(f, "%d,%.0f,%.0f,%.0f\n", i, samples[i].flip.QuadPart * us,
                samples[i].picked.QuadPart * us, samples[i].returned.QuadPart * us);
    }
    ReleaseSRWLockExclusive(&time_lock);
    fclose(f);
}
""")
code = replace(code, "InterlockedIncrement(&s_flips);", "stamp(InterlockedIncrement(&s_flips), 0);")
code = replace(code, "s_present_idx = next;", """s_present_idx = next;
    published = s_flips;
    if (frame_event) SetEvent(frame_event);""")
code = replace(code, "if (gpu_present_enabled())", """AcquireSRWLockExclusive(&s_present_lock);
    frame_event = CreateEventW(NULL, TRUE, FALSE, NULL);
    ReleaseSRWLockExclusive(&s_present_lock);
    if (gpu_present_enabled())""")
code = replace(code, "if (s_present_idx >= 0) {", """if (s_present_idx >= 0) {
        copied_flip = published;
        if (frame_event) ResetEvent(frame_event);""")
code = replace(code, "if (s_rgb && fb_copy_presented_frame(s_rgb)) {", """if (s_rgb && fb_copy_presented_frame(s_rgb)) {
            if (shown != copied_flip) stamp(copied_flip, 1);""")
code = replace(code, "paced = fb_show(hwnd, hdc, &bi);\n        } else if", """paced = fb_show(hwnd, hdc, &bi);
            if (shown != copied_flip) stamp(copied_flip, 2);
            shown = copied_flip;
        } else if""")
# Keep redrawing overlays and servicing messages when the guest pauses.
code = replace(code, "if (!paced)\n            Sleep(16);", """if (frame_event && shown)
            MsgWaitForMultipleObjectsEx(1, &frame_event, 50, QS_ALLINPUT, MWMO_INPUTAVAILABLE);
        else if (!paced)
            Sleep(16);""")
code = replace(code, 'fprintf(stderr, "  [FBWIN] window closed:', 'save_times();\n            fprintf(stderr, "  [FBWIN] window closed:')
compile_obj = cfg["compile_clang"]
compile_obj.__globals__["HERE"] = out
obj = compile_obj("fb_smooth", code)
lines = (base/"optimized.rsp").read_text().splitlines()
exe = out/"fibers-smooth.exe"
tmp = exe.with_suffix(".tmp.exe")
assert lines[0] == '"-o"' and lines[-1].startswith('"-Wl,-Map,')
lines[1] = f'"{tmp.as_posix()}"'
lines.insert(2, f'"{obj.as_posix()}"')
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out/"smooth.rsp"
rsp.write_text("\n".join(lines)+"\n", encoding="utf8")
subprocess.run([cfg["GCC"], "@"+str(rsp)], check=True)
tmp.replace(exe)
info = {"exe": hashlib.sha256(exe.read_bytes()).hexdigest(), "base": json.loads((base/"build.json").read_text())["exe"]}
(out/"build.json").write_text(json.dumps(info, indent=2))
print(info)

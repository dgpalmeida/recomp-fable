"""Link a diagnostic executable from the prepared Windows objects."""
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "work/recomp/windows-mingw/nv2a-wait-01"
SRC = ROOT / "references/Xrecomp-c34529a56a6ebc0fae2ab7c5d7122e1a30b77918/src"
GCC = ROOT / "work/toolchain/mingw-gcc-15.3.0/mingw64/bin/gcc.exe"
os.environ["PATH"] = str(GCC.parent) + os.pathsep + os.environ["PATH"]


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected a single occurrence of {old!r}")
    return source.replace(old, new)


def compile_object(stem, source):
    copy = HERE / (stem + ".c")
    copy.write_text(source, encoding="utf-8")
    obj = copy.with_suffix(".o")
    includes = ["kernel", "", "platform", "apu", "usb", "input", "input/mapping/..", "input/mapping/../.."]
    subprocess.run([GCC, "-DNOMINMAX", "-DWIN32_LEAN_AND_MEAN", "-DNDEBUG", "-std=gnu11",
                    "-O2", *["-I" + str(SRC / subdir) for subdir in includes],
                    "-c", copy, "-o", obj], check=True)
    return obj


def traced_layout():
    code = (SRC / "kernel/xbox_memory_layout.c").read_text(encoding="utf-8")
    anchor = "static void nv2a_kick_wait("
    code = replace_once(code, anchor, "static volatile LONG entered, returned, cleared;\n" + anchor)
    old = "    InterlockedOr((volatile LONG *)reg, (LONG)mask);"
    code = replace_once(code, old, """
    LONG seq = InterlockedIncrement(&entered);
    LONG before = InterlockedOr((volatile LONG *)reg, (LONG)mask);
    if (seq <= 3)
        fprintf(stderr, "[PFB] enter %ld before=%08lX mask=%08X\\n", seq, before, mask);""")
    old = "    while (*reg & mask)\n        Sleep(0);"
    code = replace_once(code, old, old + """
    InterlockedIncrement(&returned);
    if (seq <= 3)
        fprintf(stderr, "[PFB] return %ld\\n", seq);""")
    old = "            if (NV2A_ACK[i].offset == NV2A_ACK_PFB_FLUSH)\n                kick_acked();"
    code = replace_once(code, old, """
            if (NV2A_ACK[i].offset == NV2A_ACK_PFB_FLUSH) {
                LONG seq = InterlockedIncrement(&cleared);
                if (seq <= 3)
                    fprintf(stderr, "[PFB] clear %ld mask=%08X\\n", seq, mask);
                kick_acked();
            }""")
    anchor = "        fprintf(stderr, \"  NV2A USER  PUT="
    code = replace_once(code, anchor, """
        fprintf(stderr, "[PFB] watchdog entered=%ld returned=%ld cleared=%ld reg=%08X\\n",
                entered, returned, cleared, WD_NV2A(NV2A_ACK_PFB_FLUSH));
""" + anchor)
    return compile_object("xbox_memory_layout", code)


def watched_service(compile_fn=compile_object):
    code = (SRC / "kernel/recomp_d3d_service.c").read_text(encoding="utf-8")
    old = "void recomp_d3d_start(const char *game_dir, const char *save_dir) { (void)game_dir; (void)save_dir; }"
    code = replace_once(code, old, """
#include <windows.h>
/* Diagnostic only. The harness ends this process at its watchdog. */
static DWORD WINAPI watch_windows(LPVOID unused)
{
    uint32_t last = 0;
    while (!D3D_GIVEN && !recomp_d3d_locate())
        Sleep(250);
    for (;;) {
        last = recomp_d3d_watch_once(last);
        Sleep(1);
    }
}

void recomp_d3d_start(const char *game_dir, const char *save_dir)
{
    if (getenv("FABLE_DIAG_D3D_WATCH") && !d3d_off && !d3d_mirror) {
        HANDLE h = CreateThread(NULL, 0, watch_windows, NULL, 0, NULL);
        if (h) CloseHandle(h);
        else fprintf(stderr, "[D3D] watch CreateThread failed %lu\\n", GetLastError());
    }
}""")
    return compile_fn("recomp_d3d_service", code)


if __name__ == "__main__":
    objects = [traced_layout(), watched_service()]
    lines = (HERE.parent / "title-link.rsp").read_text(encoding="utf-8").splitlines()
    assert lines[0] == '"-o"' and lines[1].endswith('.exe.tmp"')
    lines[1:2] = [f'"{path.as_posix()}"' for path in [HERE / "probe.exe", *objects]]
    response = HERE / "probe.rsp"
    response.write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run([GCC, "@" + str(response)], check=True)

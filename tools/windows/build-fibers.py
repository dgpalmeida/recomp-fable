"""Build a separate Windows x64 test executable using Win32 fibers for XBA-101."""
import argparse
import runpy
import subprocess
from pathlib import Path

build = runpy.run_path(str(Path(__file__).with_name("build-probe.py")))
HERE, SRC, GCC = (build[key] for key in ("HERE", "SRC", "GCC"))
replace = build["replace_once"]
CLANG = build["ROOT"] / "work/toolchain/clang+llvm-22.1.8-x86_64-pc-windows-msvc/bin/clang.exe"


def win32_source():
    # Keep the upstream guest stack matching, shadow frames and SEH accounting.
    code = (SRC / "kernel/recomp_stack_switch.c").read_text(encoding="utf-8")
    start = code.index("#if (defined(__aarch64__)")
    end = code.index("#endif /* SS_HOST */", start) + len("#endif /* SS_HOST */")
    code = code[:start] + """
#include <windows.h>
#include <pthread.h>
#define SS_HOST 1
""" + code[end:]
    code = replace(code, "static size_t s_page;", "static VOID WINAPI ss_main(void *arg);")
    code = replace(code, "munmap(c->map, s_stack_bytes + s_page);", "DeleteFiber(c->map);")
    code = replace(code, "    long pg = sysconf(_SC_PAGESIZE);\n"
                   "    s_page = pg > 0 ? (size_t)pg : 4096;\n", "")
    code = replace(code, "        t_ss->root.state = SS_RUNNING;", r"""
        t_ss->root.sp = IsThreadAFiber() ? GetCurrentFiber()
            : ConvertThreadToFiberEx(NULL, FIBER_FLAG_FLOAT_SWITCH);
        if (!t_ss->root.sp) {
            fprintf(stderr, "[STACK] ConvertThreadToFiberEx failed: %lu\n", GetLastError());
            abort();
        }
        t_ss->root.state = SS_RUNNING;""")
    start = code.index("    if (!c->map) {")
    end = code.index("    c->frames_kept = 0;", start)
    code = code[:start] + r"""
    /* A recycled context needs a fresh entry point, even at the LRU limit. */
    void *fiber = CreateFiberEx(0, s_stack_bytes, FIBER_FLAG_FLOAT_SWITCH, ss_main, c);
    if (!fiber) {
        fprintf(stderr, "[STACK] CreateFiberEx at %08X failed: %lu\n", site, GetLastError());
        return NULL;
    }
    if (c->map) DeleteFiber(c->map);
    c->map = fiber;
""" + code[end:]
    code = replace(code, "static void ss_main(void *arg)", "static VOID WINAPI ss_main(void *arg)")
    code = replace(code, "ss_make((char *)to->map + s_page + s_stack_bytes, ss_main, to)", "to->map")
    return replace(code, "recomp_ss_switch(&cur->sp, to->sp);", "SwitchToFiber(to->sp);")


def compile_clang(stem, code):
    source = HERE / (stem + ".c")
    source.write_text(code, encoding="utf-8")
    obj = source.with_suffix(".o")
    # The GCC-built runtime uses __emutls_v.g_cpu. Native TLS would not share it.
    subprocess.run([CLANG, "--target=x86_64-w64-windows-gnu", "-femulated-tls",
                    "-DNOMINMAX", "-DWIN32_LEAN_AND_MEAN", "-DNDEBUG", "-std=gnu11",
                    "-O2", "-isystem", GCC.parents[1] / "x86_64-w64-mingw32/include",
                    *["-I" + str(SRC / part) for part in ("kernel", "", "platform", "apu", "usb", "input")],
                    "-c", source, "-o", obj], check=True)
    return obj


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d3d", action="store_true", help="Include the optional Win32 D3D watcher")
    args = parser.parse_args()
    stem = "fibers-d3d" if args.d3d else "fibers"
    objects = [compile_clang("win32_fibers", win32_source())]
    if args.d3d:
        objects.append(build["watched_service"](compile_clang))
    lines = (HERE.parent / "title-link.rsp").read_text(encoding="utf-8").splitlines()
    if lines[0] != '"-o"' or not lines[1].endswith('.exe.tmp"'):
        raise ValueError("Unexpected title-link.rsp output")
    lines[1:2] = [f'"{path.as_posix()}"' for path in (HERE / (stem + ".exe"), *objects)]
    lines.append('"-lwinpthread"')
    response = HERE / (stem + ".rsp")
    response.write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run([GCC, "@" + str(response)], check=True)

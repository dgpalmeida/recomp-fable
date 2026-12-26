"""Build a separate Windows x64 test executable using Win32 fibers for XBA-101."""
import argparse
import re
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
                    *["-I" + str(SRC / part) for part in ("kernel", "", "platform", "apu", "usb", "input", "gpu")],
                    "-c", source, "-o", obj], check=True)
    return obj


def wgl_objects():
    gpu = SRC / "gpu"
    code = (gpu / "nv2a_gl.c").read_text(encoding="utf-8")
    functions = sorted(set(re.findall(r"\b(gl[A-Z]\w*)\s*\(", code)))
    declarations = ["#include <GL/glcorearb.h>"]
    loads = []
    for name in functions:
        signature = f"PFN{name.upper()}PROC"
        declarations.append(f"extern {signature} {name};")
        loads.append(f'if (!({name} = ({signature})resolve_gl("{name}"))) goto fail;')
    header = (gpu / "nv2a_gl_api.h").read_text(encoding="utf-8")
    header = header.replace("#include <epoxy/gl.h>", "\n".join(declarations))
    (HERE / "nv2a_gl_api.h").write_text(header, encoding="utf-8")
    (HERE / "wgl_load.inc").write_text("\n".join(loads), encoding="utf-8")
    context = Path(__file__).with_name("nv2a_wgl.c").read_text(encoding="utf-8")
    context += "\n" + "\n".join(line.removeprefix("extern ") for line in declarations[1:])
    code = "#include <direct.h>\n" + code.replace("mkdir(path, 0755)", "_mkdir(path)")
    code = replace(code, 'setenv("RECOMP_GPU", "1", 0);', '_putenv_s("RECOMP_GPU", "1");')
    objects = [compile_clang("nv2a_wgl", context), compile_clang("nv2a_gl", code)]
    for stem in ("nv2a_gl_shader", "nv2a_gl_scale", "nv2a_gl_vsh", "host_shader_progress"):
        folder = SRC / "platform" if stem == "host_shader_progress" else gpu
        objects.append(compile_clang(stem, (folder / (stem + ".c")).read_text(encoding="utf-8")))
    return objects


def compile_wgl_service(stem, code):
    entry = "int recomp_d3d_configure(void)\n{"
    return compile_clang(stem + "_wgl", replace(code, entry, '#include "nv2a_gl.h"\n' +
                         entry + "\n    nv2a_gl_install_from_env();"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d3d", action="store_true", help="Include the optional Win32 D3D watcher")
    parser.add_argument("--wgl", action="store_true", help="Build OpenGL with the Win32 D3D watcher")
    args = parser.parse_args()
    stem = "fibers-wgl" if args.wgl else "fibers-d3d" if args.d3d else "fibers"
    objects = [compile_clang("win32_fibers", win32_source())]
    if args.wgl:
        objects.extend(wgl_objects())
        objects.append(build["watched_service"](compile_wgl_service))
    elif args.d3d:
        objects.append(build["watched_service"](compile_clang))
    lines = (HERE.parent / "title-link.rsp").read_text(encoding="utf-8").splitlines()
    if lines[0] != '"-o"' or not lines[1].endswith('.exe.tmp"'):
        raise ValueError("Unexpected title-link.rsp output")
    lines[1:2] = [f'"{path.as_posix()}"' for path in (HERE / (stem + ".exe"), *objects)]
    lines.append('"-lwinpthread"')
    if args.wgl:
        lines.append('"-lopengl32"')
    response = HERE / (stem + ".rsp")
    response.write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run([GCC, "@" + str(response)], check=True)

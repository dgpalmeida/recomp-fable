"""Build the local Windows test with GCC and keep its save data in the project."""

import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
BUILD_TOOLS = ROOT / "work/recomp/windows-mingw"
TOOLKIT = ROOT / "references" / "Xrecomp-c34529a56a6ebc0fae2ab7c5d7122e1a30b77918"
GCC_BIN = ROOT / "work" / "toolchain" / "mingw-gcc-15.3.0" / "mingw64" / "bin"
IMAGE = ROOT / "work" / "xemu" / "jogo4" / "Fable-Europe.xiso.iso"
WORK = BUILD_TOOLS.parent / "fable-eu"

sys.path.insert(0, str(TOOLKIT))
from tools.prepare import __main__ as prepare
from tools.prepare.compile import Procs


original_run = Procs.run
original_assemble = prepare.assemble_project


def run_gcc(self, args, cwd=None, env=None, peak=None):
    if len(subprocess.list2cmdline(args)) < 28000:
        return original_run(self, args, cwd, env, peak)
    response = BUILD_TOOLS / "title-link.rsp"
    with response.open("w", encoding="utf-8", newline="\n") as stream:
        for arg in args[1:]:
            escaped = arg.replace("\\", "\\\\").replace('"', '\\"')
            stream.write(f'"{escaped}"\n')
    return original_run(self, [args[0], f"@{response}"], cwd, env, peak)


def assemble_with_local_saves(project, *args, **kwargs):
    name = original_assemble(project, *args, **kwargs)
    main = Path(project) / "src" / "main.c"
    original = main.read_text(encoding="utf-8")
    default = "static const char *s_save_dir = NULL;"
    memory_init = "    if (!xbox_MemoryLayoutInit(xbe_data, xbe_size)) {"
    if original.count(default) != 1 or original.count(memory_init) != 1:
        raise RuntimeError("O projeto mudou e não foi possível aplicar as opções de teste.")
    configured = original.replace(default, 'static const char *s_save_dir = "saves";')
    if os.environ.get("FABLE_TEST_MAP_SIZE") == "768":
        configured = configured.replace(
            memory_init,
            "    xbox_SetMapSize((size_t)768 * 1024 * 1024);\n" + memory_init,
        )
    main.write_text(configured, encoding="utf-8")
    return name


if __name__ == "__main__":
    Procs.run = run_gcc
    prepare.assemble_project = assemble_with_local_saves
    os.environ["XBA_RUNTIME"] = str(BUILD_TOOLS / "runtime")
    os.environ["PATH"] = str(GCC_BIN) + os.pathsep + os.environ["PATH"]
    os.environ["TMP"] = os.environ["TEMP"] = str(BUILD_TOOLS / "temp")
    os.chdir(TOOLKIT)
    raise SystemExit(prepare.main([
        str(IMAGE), "--work", str(WORK), "--no-data", "--no-mods", "--builder", "driver",
        "--cc", str(GCC_BIN / "x86_64-w64-mingw32-gcc.exe"), "--opt", "0", "--jobs", "8",
    ]))

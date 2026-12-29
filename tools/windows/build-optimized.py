"""Build a separate optimized title from the validated local WGL link manifest."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
from pathlib import Path
from parent_build import parent_sha
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "work/recomp/windows-mingw"
RUNS = BASE / "nv2a-wait-01"
GEN = BASE.parent / "fable-eu/project/src/recomp/gen"
OUT = BASE / "oak-o2"
TOOLS = ROOT / "work/toolchain"
SDK = ROOT / "references/Xrecomp-c34529a56a6ebc0fae2ab7c5d7122e1a30b77918"
CLANG = TOOLS / "clang+llvm-22.1.8-x86_64-pc-windows-msvc/bin/clang.exe"
MINGW = TOOLS / "mingw-gcc-15.3.0/mingw64"
EXE = OUT / "fibers-wgl-o2.exe"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build(jobs):
    if parent_sha(RUNS / "fibers-wgl.exe") != "c18c1ff77c5488653324d5584a9058bd4fe3d3b15150f743f0386c38c60e669c":
        raise ValueError("Unexpected baseline executable")
    runtime = json.loads((BASE / "runtime/runtime.json").read_text())
    paths = [GEN.parent.parent, GEN.parent, GEN]
    flags = ["--target=x86_64-w64-windows-gnu", "-femulated-tls", "-std=gnu11", "-w",
             "-O2", "-fno-strict-aliasing", "-fwrapv", "-isystem",
             str(MINGW / "x86_64-w64-mingw32/include"), *runtime["compile_flags"],
             *["-D" + d for d in runtime["defines"]], *["-I" + str(p) for p in paths],
             *["-I" + p.replace("{toolkit}", str(SDK)) for p in runtime["includes"]]]
    OUT.mkdir(exist_ok=True)
    os.environ["PATH"] = str(MINGW / "bin") + os.pathsep + os.environ["PATH"]
    os.environ["TEMP"] = os.environ["TMP"] = str(OUT)
    lines = (RUNS / "fibers-wgl.rsp").read_text(encoding="utf-8").splitlines()
    sources = sorted(GEN.glob("recomp_[0-9][0-9][0-9][0-9].c")) + [GEN / "recomp_dispatch.c"]
    if len(sources) != 394 or lines[0] != '"-o"' or Path(json.loads(lines[1])) != RUNS / "fibers-wgl.exe":
        raise ValueError("Unexpected title layout")
    common = [digest(CLANG), *flags, *[digest(h) for h in sorted(GEN.glob("*.h"))]]
    plan = []
    for i, src in enumerate(sources, 12):
        orig = Path(json.loads(lines[i]))
        if src.name.encode() not in orig.read_bytes():
            raise ValueError(f"Wrong object order for {src}")
        obj = OUT / (src.stem + ".o")
        lines[i] = f'"{obj.as_posix()}"'
        plan.append((src, obj))
    def compile_one(pair):
        src, obj = pair
        key = hashlib.sha256(json.dumps([*common, digest(src)]).encode()).hexdigest()
        stamp = obj.with_suffix(".sha256")
        if obj.exists() and stamp.exists() and stamp.read_text() == key + digest(obj):
            return
        tmp = obj.with_suffix(".o.tmp")
        subprocess.run([CLANG, *flags, "-c", src, "-o", tmp], check=True)
        tmp.replace(obj)
        stamp.write_text(key + digest(obj))
    start = time.monotonic()
    with ThreadPoolExecutor(jobs) as pool:
        tasks = [pool.submit(compile_one, pair) for pair in sorted(plan, key=lambda p:p[0].stat().st_size, reverse=True)]
        for num, task in enumerate(as_completed(tasks), 1):
            task.result()
            if num % 10 == 0 or num == len(tasks):
                print(f"{num}/{len(tasks)} in {time.monotonic()-start:.1f}s", flush=True)
    tmp = EXE.with_suffix(".exe.tmp")
    lines[1] = f'"{tmp.as_posix()}"'
    lines.append(f'"-Wl,-Map,{(OUT / "title.map").as_posix()}"')
    rsp = OUT / "optimized.rsp"
    rsp.write_text("\n".join(lines)+"\n", encoding="utf-8")
    subprocess.run([MINGW / "bin/gcc.exe", "@" + str(rsp)], check=True)
    if tmp.read_bytes()[:2] != b"MZ":
        raise ValueError("Invalid executable")
    tmp.replace(EXE)
    (OUT / "build.json").write_text(json.dumps(dict(flags=flags, compiler=digest(CLANG),
        exe=digest(EXE), original=parent_sha(RUNS / "fibers-wgl.exe"), modules=len(plan)), indent=2))
    print(EXE, digest(EXE))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=8)
    build(parser.parse_args().jobs)

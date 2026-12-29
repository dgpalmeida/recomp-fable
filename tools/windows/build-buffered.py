"""Relink oak20 unchanged except for batching redirected stderr on Windows."""
from pathlib import Path
from parent_build import parent_sha
import hashlib
import json
import runpy
import subprocess

cfg = runpy.run_path(str(Path(__file__).with_name("build-probe.py")))
base = cfg["HERE"].parent / "oak-quiet-kernel"
out = base.parent / "oak-buffered"
out.mkdir(exist_ok=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


parent = json.loads((base / "build.json").read_text())
if parent_sha(base / "fibers-quiet-kernel.exe") != parent["exe"]:
    raise RuntimeError("Unexpected oak20 binary")
lines = (base / "quiet.rsp").read_text(encoding="utf8").splitlines()
if (lines[0] != '"-o"' or not lines[-1].startswith('"-Wl,-Map,')
        or not any(s.endswith('/nv2a_gl.o"') for s in lines)):
    raise RuntimeError("Unexpected linker inputs")
src = Path(__file__).with_name("buffered-stderr.c")
obj = out / "buffered-stderr.o"
subprocess.run([cfg["GCC"], "-O2", "-Wall", "-Wextra", "-Werror", "-std=gnu11",
                "-c", src, "-o", obj], check=True)
exe = out / "fibers-buffered.exe"
tmp = exe.with_suffix(".tmp.exe")
lines.insert(2, f'"{obj.as_posix()}"')
lines[1] = f'"{tmp.as_posix()}"'
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out / "buffered.rsp"
rsp.write_text("\n".join(lines) + "\n", encoding="utf8")
subprocess.run([cfg["GCC"], "@" + str(rsp)], check=True)
tmp.replace(exe)
manifest = {"exe": digest(exe), "base": parent["exe"], "source": digest(src)}
(out / "build.json").write_text(json.dumps(manifest, indent=2))
print(manifest)

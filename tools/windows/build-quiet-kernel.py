"""A/B variant of oak-smooth without synchronous periodic kernel summaries."""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess

cfg = runpy.run_path(str(Path(__file__).with_name("build-probe.py")))
base = cfg["HERE"].parent / "oak-smooth"
out = base.parent / "oak-quiet-kernel"
out.mkdir(exist_ok=True)
src = cfg["SRC"]
bridge = src / "kernel/kernel_bridge.c"
gcc = cfg["GCC"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


info = json.loads((base / "build.json").read_text())
if parent_sha(base / "fibers-smooth.exe") != info["exe"]:
    raise RuntimeError("Unexpected oak-smooth binary")
code = bridge.read_text(encoding="utf8")
# Only remove the timed diagnostic block. Keep error logs and kernel dispatch.
start = code.index("    {\n        static DWORD last_summary_tick = 0;")
end = code.index("    /* Pop the dummy return address", start)
block = code[start:end]
if not (block.rstrip().endswith("last_summary_tick = now;\n        }\n    }")
        and "xbox_ParkReport(stderr);" in block and "xbox_wait_stats_report(stderr);" in block):
    raise RuntimeError("Unexpected kernel summary implementation")
copy = out / "kernel_bridge.c"
copy.write_text(code[:start] + "\n" * block.count("\n") + code[end:], encoding="utf8")
obj = out / "kernel_bridge.o"
# Same MinGW release flags as build-with-specs/build.ninja.
flags = "-DNOMINMAX -DWIN32_LEAN_AND_MEAN -O3 -DNDEBUG -std=gnu11 -Wall -Wextra -Wno-unused-parameter -O2".split()
includes = ["-I" + str(src / name) for name in ("kernel", "", "platform", "apu", "usb", "input")]
subprocess.run([gcc, *flags, *includes, "-c", copy, "-o", obj], check=True)
lines = (base / "smooth.rsp").read_text(encoding="utf8").splitlines()
if lines[0] != '"-o"' or not lines[2].endswith('/fb_smooth.o"') or not lines[-1].startswith('"-Wl,-Map,'):
    raise RuntimeError("Unexpected smooth link manifest")
exe = out / "fibers-quiet-kernel.exe"
tmp = exe.with_suffix(".tmp.exe")
lines[1] = f'"{tmp.as_posix()}"'
lines.insert(3, f'"{obj.as_posix()}"')
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out / "quiet.rsp"
rsp.write_text("\n".join(lines) + "\n", encoding="utf8")
subprocess.run([gcc, "@" + str(rsp)], check=True)
if b"[KERNEL] summary:" in tmp.read_bytes() or ((base / "fibers-smooth.exe").exists() and b"[KERNEL] summary:" not in (base / "fibers-smooth.exe").read_bytes()):
    raise RuntimeError("Kernel summary check failed")
tmp.replace(exe)
manifest = {"exe": digest(exe), "base": info["exe"], "bridge": digest(bridge)}
(out / "build.json").write_text(json.dumps(manifest, indent=2))
print(manifest)

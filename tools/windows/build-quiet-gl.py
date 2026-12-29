"""Build the oak20 variant with periodic GL diagnostics gated by verbose mode."""
import hashlib
import json
from pathlib import Path
from parent_build import parent_sha
import runpy
import subprocess

cfg = runpy.run_path(str(Path(__file__).with_name("build-fibers.py")))
runs = cfg["HERE"]
base = runs.parent / "oak-quiet-kernel"
out = runs.parent / "oak-quiet-gl"
out.mkdir(exist_ok=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


parent = json.loads((base / "build.json").read_text())
if parent_sha(base / "fibers-quiet-kernel.exe") != parent["exe"]:
    raise RuntimeError("Unexpected kernel build")
code = (runs / "nv2a_gl.c").read_text(encoding="utf8")
header = runs / "nv2a_gl_api.h"
(out / header.name).write_bytes(header.read_bytes())
anchor = "if (s_init > 0 && (s_verbose ? s_frame % 60 == 0 : s_frame % 600 == 0)) {"
start = code.index(anchor) + len(anchor)
end = code.index("        memset(&s_st, 0, sizeof s_st);", start)
block = code[start:end]
if code.count(anchor) != 1 or "[GPUGL] frame %u" not in block:
    raise RuntimeError("Unexpected GL diagnostics")
# Leave counters, warm-up, shader warnings and frame error checks in place.
code = code[:start] + "\n        if (s_verbose) {" + block + "        }\n" + code[end:]
code = cfg["replace"](code, "if (s_scale_cfg.scale != 1.0f)\n            fprintf(stderr, \"  [GPUGL] internal scale",
                      "if (s_verbose && s_scale_cfg.scale != 1.0f)\n            fprintf(stderr, \"  [GPUGL] internal scale")
compile_obj = cfg["compile_clang"]
compile_obj.__globals__["HERE"] = out
obj = compile_obj("nv2a_gl", code)
lines = (base / "quiet.rsp").read_text(encoding="utf8").splitlines()
original = f'"{runs.as_posix()}/nv2a_gl.o"'
if lines.count(original) != 1 or lines[0] != '"-o"' or not lines[-1].startswith('"-Wl,-Map,'):
    raise RuntimeError("Unexpected linker inputs")
lines[lines.index(original)] = f'"{obj.as_posix()}"'
exe = out / "fibers-quiet-gl.exe"
tmp = exe.with_suffix(".tmp.exe")
lines[1] = f'"{tmp.as_posix()}"'
lines[-1] = f'"-Wl,-Map,{out.as_posix()}/title.map"'
rsp = out / "quiet-gl.rsp"
rsp.write_text("\n".join(lines) + "\n", encoding="utf8")
subprocess.run([cfg["GCC"], "@" + str(rsp)], check=True)
tmp.replace(exe)
manifest = {"exe": digest(exe), "base": parent["exe"], "source": digest(out / "nv2a_gl.c")}
(out / "build.json").write_text(json.dumps(manifest, indent=2))
print(manifest)

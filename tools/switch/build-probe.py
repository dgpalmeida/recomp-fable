"""Build only the freestanding Fable display diagnostic, not arbitrary ELF files."""
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tarfile
import shutil

src = Path(__file__).resolve().parent
root = src.parents[1]
tc = root/'work/toolchain'
out = root/'work/recomp/switch/p03'
out.mkdir(parents=True, exist_ok=True)
# Reuse only our widescreen patch. Exclude the generated game functions.
wide = (root/'tools/windows/build-wide.py').read_text(encoding='utf8')
start = wide.index('    if (MEMF(ebx + 0xB0) == 640.0f')
formula = wide[start:wide.index('\n    }', start)+6]
(out/'camera.inc').write_text(formula+'\n', encoding='ascii')
llvm = tc/'clang+llvm-22.1.8-x86_64-pc-windows-msvc'
clang = llvm/'bin/clang.exe'
link = tc/'switch-llvm/ld.lld.exe'
gcc = tc/'mingw-gcc-15.3.0/mingw64/bin/gcc.exe'
os.environ['PATH'] = str(gcc.parent) + os.pathsep + os.environ['PATH']

def run(*args):
    subprocess.run(args, check=True, cwd=out)

if not link.exists():
    link.parent.mkdir(exist_ok=True)
    with tarfile.open(str(llvm)+'.tar.xz','r|xz') as archive:
        for member in archive:
            if member.isfile() and member.name == llvm.name+'/bin/ld.lld.exe':
                temp = link.with_suffix('.part')
                with temp.open('wb') as dest:
                    shutil.copyfileobj(archive.extractfile(member), dest)
                temp.replace(link)
                break
spec = root/'work/recomp/windows-mingw/link-no-default-manifest.specs'
run(gcc,'-specs='+str(spec),'-std=c11','-O2','-DHOST_CHECK','-I.',src/'probe.c','-o','host.exe')
run(out/'host.exe')
flags = ['--target=aarch64-none-elf','-mcpu=cortex-a57','-I.',
         '-ffreestanding','-fpie','-fno-stack-protector','-O2','-c']
run(clang,*flags,src/'probe.S','-o','start.o')
run(clang,*flags,src/'probe.c','-o','probe.o')
run(link,'-T',src/'probe.ld','-z','max-page-size=4096','--no-undefined',
    'start.o','probe.o','-o','probe.elf')
elf = (out/'probe.elf').read_bytes()

def require(ok):
    if not ok:
        raise ValueError('Unexpected probe layout')

require(elf[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H',elf,18)[0] == 183)
entry, offset = struct.unpack_from('<QQ',elf,24)
stride, count = struct.unpack_from('<HH',elf,54)
require(entry == 0 and stride == 56 and count == 3)
image = bytearray()
layout = []
for i, permissions in enumerate((5,4,6)):
    kind, flags, pos, va, _, size, mem, align = struct.unpack_from('<II6Q',elf,offset+i*stride)
    require(kind == 1 and flags == permissions and va == len(image) and size > 0)
    require(size % 4096 == 0 and pos+size <= len(elf) and mem-size == (4096 if i==2 else 0))
    image.extend(elf[pos:pos+size])
    layout.extend((va,size))
branch, module = struct.unpack_from('<II',image)
require(branch == 0x14000020 and image[module:module+4] == b'MOD0')
require(image[8:16] == b'HOMEBREW' and image[16:128] == bytes(112))
require(struct.unpack_from('<ii',image,module+8) == (len(image)-module,len(image)+4096-module))
struct.pack_into('<4s11I',image,16,b'NRO0',0,len(image),0,*layout,4096,0)
image[64:96] = hashlib.sha256(image).digest()
target = out/'Fable-P03.nro'
tmp = target.with_suffix('.tmp')
tmp.write_bytes(image)
tmp.replace(target)
print(target, len(image), hashlib.sha256(image).hexdigest())
import sys
sys.path.insert(0, str(src.parent))
from publish_test import publish
print(publish('Switch', target, 'P03'))
target.unlink()

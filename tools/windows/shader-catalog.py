"""Build a local, reproducible XRecomp GL v1 cache from completed area runs."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import tempfile


ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / 'work/recomp/windows-mingw/nv2a-wait-01'
STORE = RUNS.parent / 'shader-catalog'
TITLE = '4D5300D1'
XBE = '631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358'
LIST = struct.Struct('<8sIII').pack(b'NV2AGLPL', 1, 0, 1)
RECORD = struct.Struct('<cQI')
BINARY = struct.Struct('<8sIIIIQ128s128s')
GLSL = b'#version 330 core\n'


def name(value):
    if not re.fullmatch('[A-Za-z0-9_-]+', value):
        raise ValueError('Invalid run or catalog name')
    return value


def source_key(body):
    # Match the renderer's existing hash_str function, including its byte order.
    h = 0xcbf29ce484222325
    for byte in body:
        h = ((h ^ byte) * 0x100000001b3) & 0xffffffffffffffff
    return h


def fixed_vertex():
    code = (RUNS / 'nv2a_gl_shader.c').read_text(encoding='utf8')
    if ': "#version 330 core\\n";' not in code:
        raise ValueError('Desktop GL header changed')
    section = code.split('const char *nv2a_gl_vertex_body(void)', 1)[1].split('\n}', 1)[0]
    return ''.join(ast.literal_eval(s) for s in re.findall(r'^\s*(".*")', section, re.M)).encode()


def records(folder, fixed):
    vertices = {0: fixed}
    with (folder / 'programs.list').open('rb') as f:
        if f.read(len(LIST)) != LIST:
            raise ValueError('Unsupported shader list')
        while rec := f.read(RECORD.size):
            kind, vertex, size = RECORD.unpack(rec)
            if not 0 < size <= 256 * 1024:
                raise ValueError('Invalid source length')
            body = f.read(size)
            if len(body) != size or b'\0' in body:
                raise ValueError('Incomplete or malformed source')
            if kind == b'V':
                if not vertex or source_key(body) != vertex or vertices.get(vertex, body) != body:
                    raise ValueError('Vertex mismatch')
                vertices[vertex] = body
            elif kind == b'P' and vertex in vertices:
                vs = vertices[vertex]
                yield source_key(GLSL + vs + body), (vertex, vs, body)
            else:
                raise ValueError('Unknown shader record or missing vertex')


def binary(folder, key):
    path = folder / f'{key:016X}.bin'
    if not path.is_file():
        return None
    with path.open('rb') as f:
        data = f.read(BINARY.size)
    if len(data) != BINARY.size:
        return None
    magic, gen, fmt, length, _, stored, gpu, driver = BINARY.unpack(data)
    if (magic != b'NV2AGLPB' or gen != 1 or key != stored or not 0 < length <= 64 << 20
            or path.stat().st_size != length + BINARY.size):
        return None
    return path, (gpu.split(b'\0')[0], driver.split(b'\0')[0]), fmt


def build(output, area, runs, sources_only=False):
    dest = STORE / name(output)
    name(area)
    if dest.exists():
        raise FileExistsError('Use a fresh catalog name')
    fixed = fixed_vertex()
    programs, origins, cache = {}, {}, {}
    profile = None
    for run in dict.fromkeys(runs):
        root = RUNS / name(run)
        if (root / 'exit.txt').read_text(encoding='ascii').strip() != 'ExitCode=0':
            raise ValueError(f'Unfinished run: {run}')
        info = json.loads((root / 'prepared.json').read_text(encoding='utf-8-sig'))
        if info['files']['game/default.xbe'].lower() != XBE:
            raise ValueError(f'Unexpected title: {run}')
        folder = root / 'saves/shadercache' / TITLE
        for key, item in records(folder, fixed):
            if programs.setdefault(key, item) != item:
                raise ValueError('Conflicting program records')
            origins.setdefault(key, set()).add(run)
            hit = None if sources_only else binary(folder, key)
            if hit:
                if profile is None:
                    profile = hit[1]
                if hit[1] == profile:
                    cache.setdefault(key, hit[0])
    if not 0 < len(programs) <= 1024:
        raise ValueError('Select a smaller, non-empty area set (runtime limit 1024)')
    # Only use keys for the two startup effects observed in the menu trace.
    startup = {0x2B18944D63C4A65A, 0xB8F55B6540134442}
    order = sorted(programs, key=lambda h: (h not in startup, -len(origins[h])))
    STORE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STORE) as tmp:
        staged = Path(tmp) / 'pack'
        folder = staged / 'shadercache' / TITLE
        folder.mkdir(parents=True)
        vertices, index = {}, []
        with (folder / 'programs.list').open('wb') as f:
            f.write(LIST)
            for key in order:
                vertex, vs, fs = programs[key]
                if vertex and vertex not in vertices:
                    vertices[vertex] = vs
                    f.write(RECORD.pack(b'V', vertex, len(vs)) + vs)
                if vertex and vertices[vertex] != vs:
                    raise ValueError('Conflicting vertex sources')
                f.write(RECORD.pack(b'P', vertex, len(fs)) + fs)
                if key in cache:
                    shutil.copyfile(cache[key], folder / cache[key].name)
                index.append(dict(key=f'{key:016X}', group='startup' if key in startup else area,
                                  sessions=sorted(origins[key]), binary=key in cache))
        if list(records(folder, fixed)) != [(k, programs[k]) for k in order]:
            raise ValueError('Catalog round trip failed')
        manifest = dict(area=area, title=TITLE, xbe=XBE, programs=index,
                        list_sha256=hashlib.sha256((folder / 'programs.list').read_bytes()).hexdigest())
        (staged / 'catalog.json').write_text(json.dumps(manifest, indent=2), encoding='ascii')
        (staged / 'shader-order.txt').write_text(''.join(
            f"{p['key']} {int(p['group'] == 'startup')}\n" for p in index), encoding='ascii')
        staged.rename(dest)
    print(f'{output}: {len(programs)} programs, {len(vertices)} vertex sources, '
          f'{len(cache)} binaries, {len(programs)-len(cache)} source-only')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output')
    parser.add_argument('area')
    parser.add_argument('runs', nargs='+')
    parser.add_argument('--sources-only', action='store_true')
    args = parser.parse_args()
    build(args.output, args.area, args.runs, args.sources_only)

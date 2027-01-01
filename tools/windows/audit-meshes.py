"""Inspect local Xbox model metadata. Never export geometry or textures."""
import argparse
import csv
import re
import struct
import zlib
from collections import Counter
from pathlib import Path


def meshes(path):
    data = path.read_bytes()
    if data[:4] != b'biz!':
        raise ValueError('Expected graphics.biz')
    b = zlib.decompress(data[8:])
    if len(b) != int.from_bytes(data[4:8], 'little') or b[:4] != b'BIGB':
        raise ValueError('Bad archive size or magic')
    end, = struct.unpack_from('<I', b, 8)
    if b[end+4:end+20] != b'MBANK_ALLMESHES\0':
        raise ValueError('Unexpected mesh directory')
    _, total, start, size = struct.unpack_from('<4I', b, end+20)
    count, kind, expected = struct.unpack_from('<3I', b, start)
    if kind != 1 or start+size > end or not 0 < expected <= total:
        raise ValueError('Invalid directory')
    seen = set()
    directory = b[start+4+8*count:start+size]
    for match in re.finditer(rb'\x2a\0\0\0....\x01\0\0\0', directory, re.S):
        i = match.start()
        if i+28 > len(directory):
            continue
        _, key, _, length, off, _, n = struct.unpack_from('<7I', directory, i)
        name = directory[i+28:i+28+n] if 0 < n < 256 else b''
        if not name or off+length > start or b[off:off+n] != name:
            continue
        if not 1 <= key <= total or key in seen:
            raise ValueError('Duplicate or invalid mesh id')
        seen.add(key)
        # Candidate primitive records only. Not all LODs use this layout.
        hints = set()
        for m in re.finditer(rb'\x04\0\0\0\x02\0\0\0\0\0\0\0', b[off:off+length]):
            if m.end()+31 > length:
                continue
            tris, pad = struct.unpack_from('<II', b, off+m.end())
            if 0 < tris < 65536 and not pad:
                hints.add(tris)
        yield key, name.decode('ascii', errors='replace'), hints
    if len(seen) != expected:
        raise ValueError(f'Incomplete scan {len(seen)}/{expected}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path)
    run = parser.parse_args().run
    rows = list(meshes(run/'game/Data/graphics/graphics.biz'))
    hits = Counter(t for _, _, ts in rows for t in ts)
    with (run/'mesh-audit.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'name', 'possible_triangle_counts'])
        for key, name, ts in rows:
            writer.writerow([key, name, ' '.join(map(str, sorted(ts)))])
            if name in ('MESH_TEDDY_BEAR_01','MESH_HERO_STICK','MESH_CHOCOLATE_BOX_01'):
                print(key, name, sorted(ts))
    print('Meshes', len(rows), 'with hints', sum(bool(ts) for _,_,ts in rows))
    print('Candidate counts', {t: hits[t] for t in (144,188,1057)})

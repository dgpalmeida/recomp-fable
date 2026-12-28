"""Read-only inventory of XRecomp desktop GL cache v1. Never exports shader code."""
import argparse
import struct
from pathlib import Path


def inspect(run):
    folder = run / "saves/shadercache/4D5300D1"
    header = struct.Struct("<8sIIIIQ128s128s")
    binaries = set()
    drivers = set()
    total = 0
    for path in folder.glob("*.bin"):
        with path.open("rb") as f:
            magic, gen, fmt, size, _, key, gpu, version = header.unpack(f.read(header.size))
        if (magic != b"NV2AGLPB" or gen != 1 or not 0 < size <= 64 << 20
                or size + header.size != path.stat().st_size or int(path.stem, 16) != key):
            raise ValueError(f"Unexpected binary header: {path.name}")
        drivers.add((gpu.split(b"\0")[0], version.split(b"\0")[0]))
        binaries.add((key, fmt))
        total += size + header.size
    vertices = set()
    programs = 0
    with (folder / "programs.list").open("rb") as f:
        if struct.unpack("<8sIII", f.read(20)) != (b"NV2AGLPL", 1, 0, 1):
            raise ValueError("Expected desktop GL program list v1")
        while record := f.read(13):
            kind, key, length = struct.unpack("<cQI", record)
            if not 0 < length <= 256 << 10 or len(f.read(length)) != length:
                raise ValueError("Invalid or incomplete source record")
            if kind == b"V":
                vertices.add(key)
            elif kind == b"P" and (not key or key in vertices):
                programs += 1
            else:
                raise ValueError("Unexpected record or missing vertex program")
        list_bytes = f.tell()
    print(f"{run.name}: programs={programs} vertex_sources={len(vertices)} "
          f"binaries={len(binaries)} binary_bytes={total} list_bytes={list_bytes} "
          f"driver_profiles={len(drivers)}")
    return binaries, drivers


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+", help="Closed runs, reference first")
    reference = None
    try:
        for run in parser.parse_args().runs:
            keys, profiles = inspect(run)
            if reference is None:
                reference, drivers = keys, profiles
            elif len(drivers) == 1 and drivers == profiles:
                print(f"  vs first: shared={len(keys & reference)} added={len(keys-reference)} "
                      f"absent={len(reference-keys)}")
            else:
                print("  Different or mixed driver profiles. Comparison skipped.")
    except (OSError, ValueError, struct.error) as exc:
        parser.error(str(exc))

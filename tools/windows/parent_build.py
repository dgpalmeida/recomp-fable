"""Verify the retained inputs if the parent Windows test EXE has rotated out."""
import hashlib
import json
from pathlib import Path


def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inputs(folder):
    return {p.name: sha(p) for p in sorted(folder.iterdir())
            if p.suffix in ('.rsp', '.c', '.h', '.o') and p.is_file()}


def record(exe):
    files = inputs(exe.parent)
    if not any(k.endswith('.rsp') for k in files):
        raise ValueError('No linker inputs')
    data = dict(exe=sha(exe), inputs=files)
    (exe.parent / (exe.stem + '.inputs.json')).write_text(json.dumps(data, indent=2))


def parent_sha(exe):
    if exe.is_file():
        return sha(exe)
    data = json.loads((exe.parent / (exe.stem + '.inputs.json')).read_text())
    if not data['inputs'] or any(sha(exe.parent/name) != value
                                 for name,value in data['inputs'].items()):
        raise ValueError('Retained build inputs changed: ' + str(exe.parent))
    return data['exe']

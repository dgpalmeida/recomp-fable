"""Keep one test and one previous executable per platform. Never rotate game data."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAMES = {'PC':'fibers-Fable.exe', 'Switch':'Fable.nro'}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def replace_verified(src, dest, expected):
    fd, temp = tempfile.mkstemp(dir=dest.parent)
    tmp = Path(temp)
    try:
        with os.fdopen(fd,'wb') as output, src.open('rb') as stream:
            shutil.copyfileobj(stream, output, 1024*1024)
            output.flush()
            os.fsync(output.fileno())
        if digest(tmp) != expected:
            raise ValueError('Copy verification failed')
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)


def publish(platform, source, version, root=ROOT):
    base = root/'Recomp'
    current, previous = [base/name/platform/NAMES[platform] for name in ('testes','backup')]
    for dest in (current,previous):
        if dest.resolve() != dest or dest.parent.resolve() != dest.parent:
            raise ValueError('Unexpected redirected path')
        dest.parent.mkdir(parents=True,exist_ok=True)
    with source.open('rb') as f:
        header = f.read(128)
    if platform == 'PC':
        if header[:2] != b'MZ' or source.stat().st_size < 4096:
            raise ValueError('Invalid Windows executable')
    elif header[16:20] != b'NRO0' or not 4096 <= int.from_bytes(header[24:28],'little') <= source.stat().st_size:
        raise ValueError('Invalid NRO')
    checksum = digest(source)
    manifest = current.parent/'versao.json'
    backup = previous.parent/'versao.json'
    old = json.loads(manifest.read_text()) if manifest.exists() else {}
    if current.exists() and digest(current) != checksum:
        if not old or digest(current) != old['sha256']:
            raise ValueError('Untracked current build')
        if previous.exists() and (not backup.exists() or digest(previous) != json.loads(backup.read_text())['sha256']):
            raise ValueError('Untracked backup')
        replace_verified(current,previous,old['sha256'])
        replace_verified(manifest,backup,digest(manifest))
    if not current.exists() or digest(current) != checksum:
        replace_verified(source,current,checksum)
    if digest(current) != checksum:
        raise ValueError('Test executable differs')
    info = dict(version=version,sha256=checksum,file=current.name)
    temp = manifest.with_suffix('.new')
    with temp.open('x', encoding='utf8') as f:
        json.dump(info,f,indent=2)
    temp.replace(manifest)
    if platform == 'PC':
        launcher = root/'tools/windows/Jogar.cmd'
        for dest in (current, previous):
            if dest.exists() and launcher.exists():
                replace_verified(launcher, dest.parent/launcher.name, digest(launcher))
    elif version in ('P01', 'P02', 'P03'):
        launcher = root/'tools/switch/Resultado.cmd'
        if launcher.exists():
            replace_verified(launcher, current.parent/launcher.name, digest(launcher))
    return current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform',choices=NAMES)
    parser.add_argument('source',type=Path)
    parser.add_argument('version')
    args = parser.parse_args()
    print(publish(args.platform,args.source,args.version))

"""Read-only check of the European game data and the active Switch build shell."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
XBE = '631de20a7a2a52556a9e25bafc460c6583380ce87bde65f00082edb4c8010358'
EU_TREE = 'f4964f9218116a79cb7b6881359e5c7da9af33493545159039328444c847db8a'


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as data:
        for block in iter(lambda: data.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inspect_data(folder, full=False):
    if not folder.is_dir():
        raise ValueError('Provide --game pointing to the extracted folder containing default.xbe')
    inventory = {}
    for base, dirs, names in os.walk(folder, onerror=raise_error):
        for name in dirs + names:
            p = Path(base) / name
            if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
                raise ValueError('Use a tree without linked entries')
            key = p.relative_to(folder).as_posix().casefold()
            if key in inventory:
                raise ValueError(f'Case conflict on SD: {key}')
            inventory[key] = p
    files = {k: p for k, p in inventory.items() if p.is_file()}
    if 'default.xbe' not in files or digest(files['default.xbe']) != XBE:
        raise ValueError('Missing or unsupported European default.xbe')
    movies = [k for k in files if k.startswith('data/video/') and k.endswith('.xmv')]
    if len(movies) != 71 or 'data/lang/english/text.biz' not in files:
        raise ValueError('Unexpected video or English text inventory')
    sizes = [p.stat().st_size for p in files.values()]
    if max(sizes) >= 2**32:
        raise ValueError('At least one file exceeds the FAT32 file limit')
    print(f'EU XBE OK | files={len(files)} bytes={sum(sizes)} largest={max(sizes)} XMV={len(movies)}')
    if not full:
        return None
    h = hashlib.sha256()
    for key, p in sorted(files.items()):
        h.update(key.encode('utf8') + b'\0' + bytes.fromhex(digest(p)))
    return h.hexdigest()


def raise_error(error):
    raise error


def toolchain():
    devkit = Path(os.environ.get('DEVKITPRO') or '/opt/devkitpro')
    a64 = Path(os.environ.get('DEVKITA64') or devkit / 'devkitA64')
    dirs = [a64 / 'bin', devkit / 'tools/bin', devkit / 'portlibs/switch/bin']
    search = os.pathsep.join([*map(str, dirs), os.environ.get('PATH', '')])
    missing = []
    for cmd in ('make', 'aarch64-none-elf-gcc', 'elf2nro', 'nacptool'):
        if not shutil.which(cmd, path=search):
            missing.append(cmd)
    for f in ('libnx/switch_rules', 'libnx/include/switch.h', 'libnx/lib/libnx.a'):
        if not (devkit / f).is_file():
            missing.append(f)
    print('Switch shell | ' + ('missing: ' + ', '.join(missing) if missing else 'required files found'))
    print('Optional nxlink | ' + ('found' if shutil.which('nxlink', path=search) else 'not found'))
    return not missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game', type=Path)
    parser.add_argument('--compare', type=Path, help='Compare an isolated SD data directory with the source')
    parser.add_argument('--full', action='store_true', help='Read every file to compute a tree digest')
    parser.add_argument('--require-tools', action='store_true')
    args = parser.parse_args()
    game = args.game or ROOT / 'game'
    if not args.game and not (game / 'default.xbe').is_file():
        game = ROOT / 'work/xemu/jogo4/Fable-Europe-data'
    ready = toolchain()
    try:
        original = inspect_data(game, args.full or bool(args.compare))
        if original:
            print('Data SHA-256 |', original)
            if original != EU_TREE:
                raise ValueError('Not the reference EU tree. Check extra files, localizations or modifications.')
        if args.compare:
            if args.compare.resolve() == game.resolve():
                raise ValueError('Choose a different destination')
            if inspect_data(args.compare, True) != original:
                raise ValueError('Game data differs')
            print('Copy matches source')
    except (ValueError, OSError) as exc:
        print(f'Data check failed | {exc}', file=sys.stderr)
        return 1
    return 2 if args.require_tools and not ready else 0


if __name__ == '__main__':
    sys.exit(main())

"""Create and compare SHA-256 manifests for local research artifacts."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def scan(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Root must be a directory')
    files = {}
    def fail(exc):
        raise exc
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=fail):
        for name in sorted(dirs + names):
            path = Path(directory) / name
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024:
                raise ValueError(f'Symbolic link or reparse point not supported: {path}')
            if stat.S_ISDIR(info.st_mode):
                continue
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f'Not a regular file: {path}')
            files[path.relative_to(root).as_posix()] = digest(path)
    return dict(sorted(files.items()))


def compare(expected, actual):
    return {
        'added': sorted(actual.keys() - expected.keys()),
        'removed': sorted(expected.keys() - actual.keys()),
        'modified': sorted(k for k in expected.keys() & actual.keys() if expected[k] != actual[k]),
    }


def read_manifest(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema') != 1 or data.get('algorithm') != 'sha256':
        raise ValueError('Unsupported manifest format')
    files = data.get('files')
    if not isinstance(files, dict) or any(not isinstance(v, str) or not re.fullmatch(r'[0-9a-f]{64}', v) for v in files.values()):
        raise ValueError('Invalid manifest hashes')
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['snapshot', 'verify'])
    parser.add_argument('root', type=Path)
    parser.add_argument('manifest', type=Path, help='Manifest path outside the scanned directory')
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve(strict=True)
        manifest = args.manifest.resolve()
        if manifest.is_relative_to(root):
            raise ValueError('Manifest must be outside the scanned directory')
        if args.command == 'snapshot':
            files = scan(root)
            payload = {'schema': 1, 'algorithm': 'sha256', 'files': files}
            with manifest.open('x', encoding='utf-8', newline='\n') as f:
                json.dump(payload, f, ensure_ascii=True, indent=2)
                f.write('\n')
            print(json.dumps({'recorded': len(files)}))
            return 0
        expected = read_manifest(manifest)
        changes = compare(expected, scan(root))
        print(json.dumps(changes, ensure_ascii=True, indent=2))
        return int(any(changes.values()))
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())

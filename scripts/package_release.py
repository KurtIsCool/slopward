#!/usr/bin/env python3
"""Build a manifest-verified release ZIP; --refresh-manifest explicitly updates sources.

Only named root files and public source directories are eligible. Local runs,
credentials, caches and build output are excluded even during a manifest refresh.
The manifest is a byte-integrity record, not a signature or a security verdict.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = frozenset({
    '.editorconfig', '.gitattributes', '.gitignore', 'AGENTS.md', 'CHANGELOG.md',
    'CODE_OF_CONDUCT.md', 'CONTRIBUTING.md', 'LICENSE', 'README.md', 'SECURITY.md',
    'SLOPWARD.md', 'SLOPWARD.txt', 'START-HERE.txt', 'START.html', 'SUPPORT.md',
    'VERSION', 'slop.py', 'slopward.py', 'slopward_api.py',
})
PUBLIC_DIRS = frozenset({
    '.github', 'core', 'data', 'docs', 'examples', 'knowledge', 'modules',
    'profiles', 'scripts', 'slopbench', 'tests',
})
EXCLUDED_DIRS = frozenset({
    '.git', '.slopward', '.venv', 'venv', '__pycache__', '.pytest_cache',
    '.mypy_cache', '.ruff_cache', 'node_modules', 'dist', 'build', 'reviews',
    'bench-runs', 'evaluation-runs', 'local-evidence', 'discovery-output',
    'private', 'secrets', 'credentials',
})
RUNTIME_NAMES = frozenset({
    'quality-review.json', 'slopward.release.json', 'slopward-run.json',
})
RUNTIME_PATHS = frozenset({'data/discovery-state.json'})
PUBLIC_SUFFIXES = frozenset({
    '.md', '.txt', '.json', '.csv', '.tsv', '.py', '.yml', '.yaml', '.html',
    '.css', '.js', '.png', '.svg', '.mock', '.log',
})
EXCLUDED_SUFFIXES = frozenset({
    '.pyc', '.pyo', '.tmp', '.sqlite', '.sqlite3', '.db', '.pem', '.key',
    '.p12', '.pfx', '.zip', '.bak', '.swp',
})
# These mappings were deliberately published after the frozen blind pilot.
# New private mappings are never eligible by this exception.
PUBLIC_PILOT_MAPPINGS = frozenset({
    'slopbench/pilot/blind-baseline-v5/mapping.private.json',
    'slopbench/pilot/blind-v4-v5/mapping.private.json',
})
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_TOTAL_BYTES = 100 * 1024 * 1024


def sha256(value):
    return hashlib.sha256(value).hexdigest()


def version(root=ROOT):
    value = (root / 'VERSION').read_text(encoding='utf-8').strip()
    if not re.fullmatch(r'(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)', value):
        raise ValueError('VERSION must contain one numeric major.minor.patch version')
    return value


def excluded(relative):
    parts = PurePosixPath(relative).parts
    name = parts[-1].lower()
    if any(part.lower() in EXCLUDED_DIRS for part in parts[:-1]):
        return True
    if name in RUNTIME_NAMES or relative.lower() in RUNTIME_PATHS:
        return True
    if name.startswith('.env') or name in {'.ds_store', 'thumbs.db', 'credentials.json',
                                          'secrets.json', 'id_rsa', 'id_ed25519'}:
        return True
    if PurePosixPath(name).suffix in EXCLUDED_SUFFIXES or name.endswith(('.sqlite3-wal', '.sqlite3-shm')):
        return True
    return ('private' in name or 'secret' in name) and relative not in PUBLIC_PILOT_MAPPINGS


def collect_public_files(root=ROOT):
    """Collect bounded, regular public files, refusing links and unknown source types."""
    root = Path(root).resolve()
    result = {}

    def add(path):
        relative = path.relative_to(root).as_posix()
        if excluded(relative):
            return
        if path.is_symlink():
            raise ValueError(f'Symlink is not publishable: {relative}')
        if not path.is_file():
            raise ValueError(f'Expected a regular file: {relative}')
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError(f'File exceeds the 25 MiB packaging policy: {relative}')
        result[relative] = path

    for name in sorted(ROOT_FILES):
        path = root / name
        if path.exists() or path.is_symlink():
            add(path)
    for name in sorted(PUBLIC_DIRS):
        base = root / name
        if base.is_symlink():
            raise ValueError(f'Symlink is not publishable: {name}')
        if not base.exists():
            continue
        if not base.is_dir():
            raise ValueError(f'Expected a source directory: {name}')
        for current, directories, files in os.walk(base, followlinks=False):
            current = Path(current)
            keep = []
            for directory in sorted(directories):
                if directory.lower() in EXCLUDED_DIRS:
                    continue
                path = current / directory
                if path.is_symlink():
                    raise ValueError(f'Symlink is not publishable: {path.relative_to(root).as_posix()}')
                if directory.startswith('.'):
                    raise ValueError(f'Unexpected hidden source directory: {directory}')
                keep.append(directory)
            directories[:] = keep
            for filename in sorted(files):
                path = current / filename
                relative = path.relative_to(root).as_posix()
                if excluded(relative):
                    continue
                if path.suffix.lower() not in PUBLIC_SUFFIXES or filename.startswith('.'):
                    raise ValueError(f'Unexpected source file type; review publishing policy: {relative}')
                add(path)
    if sum(path.stat().st_size for path in result.values()) > MAX_TOTAL_BYTES:
        raise ValueError('Public source exceeds the 100 MiB packaging policy')
    return dict(sorted(result.items()))


def manifest_value(root=ROOT):
    return {
        'schema': 1, 'version': version(root), 'algorithm': 'sha256',
        'files': {name: sha256(path.read_bytes()) for name, path in collect_public_files(root).items()},
        'notice': 'Byte-integrity manifest; not an authenticated signature or evidence of output quality.',
    }


def atomic_write(path, value):
    """Replace an intentional output without following a pre-existing destination link."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f'Refusing a symlink output: {path.name}')
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.slopward-', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(value)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def refresh_manifest(root=ROOT):
    value = manifest_value(root)
    target = root / 'MANIFEST.json'
    previous = json.loads(target.read_text(encoding='utf-8')).get('files', {}) if target.exists() else {}
    current = value['files']
    changes = {
        'added': sorted(set(current) - set(previous)),
        'removed': sorted(set(previous) - set(current)),
        'changed': sorted(name for name in current.keys() & previous.keys() if current[name] != previous[name]),
    }
    atomic_write(target, (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode('utf-8'))
    return changes


def verified_snapshot(root=ROOT):
    """Read a byte snapshot once and check exact eligible membership and hashes."""
    root = Path(root).resolve()
    target = root / 'MANIFEST.json'
    if target.is_symlink():
        raise ValueError('MANIFEST.json must not be a symlink')
    raw = target.read_bytes()
    manifest = json.loads(raw)
    if manifest.get('schema') != 1 or manifest.get('algorithm') != 'sha256' or manifest.get('version') != version(root):
        raise ValueError('Manifest schema, algorithm or version does not match this release')
    declared = manifest.get('files')
    if not isinstance(declared, dict):
        raise ValueError('Manifest files must be an object')
    files = collect_public_files(root)
    if set(files) != set(declared):
        added = sorted(set(files) - set(declared))
        removed = sorted(set(declared) - set(files))
        raise ValueError(f'Manifest membership is stale; added={added[:8]}, removed={removed[:8]}')
    snapshot = {}
    for name, path in files.items():
        content = path.read_bytes()
        if not isinstance(declared[name], str) or sha256(content) != declared[name]:
            raise ValueError(f'Manifest hash mismatch: {name}')
        snapshot[name] = content
    snapshot['MANIFEST.json'] = raw
    return dict(sorted(snapshot.items()))


def build_archive(root, output_dir):
    root = Path(root).resolve()
    output = Path(output_dir).resolve()
    if output == root:
        raise ValueError('Use an output directory, not the source root')
    if root in output.parents and output.relative_to(root).parts[0] != 'dist':
        raise ValueError('Inside the source tree, release output must be under dist/')
    snapshot = verified_snapshot(root)
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f'slopward-{version(root)}.zip'
    checksum = output / 'SHA256SUMS'
    if archive.is_symlink() or checksum.is_symlink():
        raise ValueError('Refusing a symlink release output')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output, prefix='.slopward-', suffix='.zip', delete=False) as stream:
            temporary = Path(stream.name)
        with zipfile.ZipFile(temporary, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
            for name, content in snapshot.items():
                entry = zipfile.ZipInfo('slopward/' + name, date_time=(2020, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (0o100644 << 16)
                entry.compress_type = zipfile.ZIP_DEFLATED
                bundle.writestr(entry, content, compresslevel=9)
        digest = sha256(temporary.read_bytes())
        os.replace(temporary, archive)
        atomic_write(checksum, f'{digest}  {archive.name}\n'.encode('ascii'))
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return {'archive': str(archive), 'sha256': digest, 'bytes': archive.stat().st_size,
            'files': len(snapshot), 'checksum_file': str(checksum)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--refresh-manifest', action='store_true', help='update only MANIFEST.json after intentional edits')
    modes.add_argument('--output-dir', type=Path, help='build verified release files (default: dist/)')
    args = parser.parse_args()
    try:
        if args.refresh_manifest:
            print(json.dumps(refresh_manifest(), indent=2))
            print('Manifest refreshed. Review the changes, then run scripts/release_check.py.')
        else:
            from release_check import run_checks
            result = run_checks(ROOT)
            if result['errors']:
                raise ValueError('\n'.join(result['errors']))
            print(json.dumps(build_archive(ROOT, args.output_dir or ROOT / 'dist'), indent=2))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.exit(1, f'Release packaging failed: {exc}\n')


if __name__ == '__main__':
    main()

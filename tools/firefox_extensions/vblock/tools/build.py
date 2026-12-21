#!/usr/bin/env python3
"""Offline, repeatable Firefox package. No compiler or npm dependencies."""
import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT/'extension'


def build(out):
    from update import check
    check()
    digest = hashlib.sha256((EXT/'assets/sources.json').read_bytes()).hexdigest()
    marker = b"const bundleID = 'source';"
    manifest = json.loads((EXT/'manifest.json').read_text())
    assert manifest['browser_specific_settings']['gecko']['id'] == 'vblock@sugishun'
    out.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmpdir:
        package = Path(tmpdir)/out.name
        with ZipFile(package, 'w') as archive:
            for path in sorted(EXT.rglob('*')):
                if path.is_symlink():
                    raise ValueError(f'Symlinks not allowed: {path}')
                if not path.is_file():
                    continue
                rel = path.relative_to(EXT)
                if any(p.startswith('.') for p in rel.parts) or path.name.endswith('~'):
                    continue
                entry = ZipInfo(rel.as_posix())
                entry.external_attr = 0o100644 << 16
                entry.create_system = 3
                data = path.read_bytes()
                if entry.filename == 'js/start.js':
                    if data.count(marker) != 1:
                        raise ValueError('Missing filter bundle identifier')
                    data = data.replace(marker, marker.replace(b'source', digest.encode()))
                archive.writestr(entry, data, ZIP_DEFLATED, 9)
        with ZipFile(package) as archive:
            if archive.testzip() is not None:
                raise ValueError('XPI verification failed')
        package.replace(out)
    print(out)


if __name__ == '__main__':
    build(ROOT/'dist/vblock.xpi')

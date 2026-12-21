"""Offline updater checks. Run python3 -m unittest discover -s tests."""
# SPDX-License-Identifier: GPL-3.0-or-later
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import update as u  # noqa: E402


def local(path):
    return (u.ASSETS / path).read_bytes()


class Catalog(unittest.TestCase):
    def setUp(self):
        self.original = json.loads(local('assets.json'))
        self.original.pop(u.YUKI_KEY)
        self.original['JPN-1']['contentURL'] = u.JPN_URL

    def test_offline_integrity(self):
        u.check()
        self.assertEqual(u.catalog(u.encode(self.original)), local('assets.json'))

    def test_filter_mapping(self):
        self.original['ublock-filters']['contentURL'].append('assets/ublock/filters.txt')
        items = json.loads(u.catalog(u.encode(self.original)))
        self.assertEqual(items[u.YUKI_KEY]['lang'], 'ja')
        self.assertIn(u.YUKI + 'jpf-plus.txt', items[u.YUKI_KEY]['contentURL'])
        for item in items.values():
            urls = item['contentURL']
            urls = urls if isinstance(urls, list) else [urls]
            for url in urls:
                if url.startswith('assets/'):
                    self.assertTrue((u.ASSETS.parent / url).is_file(), url)

    def test_reject_bad_source(self):
        for url in ('http://example.org/foo', 'file:///tmp/data', 'assets/../foo', 0):
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.original['JPN-1']['cdnURLs'] = [url]
                u.catalog(u.encode(self.original))

    def test_reject_misplaced_trust(self):
        for url in ('https://invalid.example/f.txt', 'assets/thirdparties/f.txt',
                    'https://ublockorigin.github.io/uAssets/filters/%2f..%2f.txt'):
            self.original['ublock-filters']['cdnURLs'] = [url]
            with self.subTest(url=url), self.assertRaises(ValueError):
                u.catalog(u.encode(self.original))

    def test_reject_incomplete_catalog(self):
        del self.original['easyprivacy']
        with self.assertRaises(ValueError):
            u.catalog(u.encode(self.original))

    def test_reject_broken_downloads(self):
        jp = local(u.YUKI_PATH)
        for path, data in [
            (u.YUKI_PATH, b'<html>' + jp),
            (u.YUKI_PATH, jp.replace(b'jpfp-ub.txt', b'missing.txt')),
            (u.YUKI_PATH, jp + b'\n!#include other.txt\n'),
            (u.JPN_PATH, local(u.JPN_PATH)[:-8]),
            (u.PSL, local(u.PSL)[:-120]),
            ('ublock/privacy.min.txt', local('ublock/unbreak.min.txt')),
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                u.validate(path, data)


class Publishing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'extension/assets'
        shutil.copytree(u.ASSETS, self.root)

    def test_publish_and_hash(self):
        path = self.root / u.YUKI_PATH
        path.write_bytes(path.read_bytes() + b'\n! locally modified\n')
        with self.assertRaises(ValueError):
            u.check(self.root)
        with patch.object(u, 'fetch', local):
            u.update(self.root)
        u.check(self.root)
        self.assertEqual(path.read_bytes(), local(u.YUKI_PATH))

    def test_retain_snapshot_on_failure(self):
        def broken(name):
            if name == u.YUKI_PATH:
                raise OSError('download failed')
            return local(name)

        with patch.object(u, 'fetch', broken), self.assertRaises(OSError):
            u.update(self.root)
        u.check(self.root)
        with patch.object(u, 'fetch', local), patch.object(
                u, 'exchange', side_effect=OSError('rename failed')), self.assertRaises(OSError):
            u.update(self.root)
        u.check(self.root)

    def test_preserve_unmanaged_files(self):
        extra = self.root / 'my-filters.txt'
        extra.write_text('example.test')
        with patch.object(u, 'fetch', local), self.assertRaises(ValueError):
            u.update(self.root)
        self.assertEqual(extra.read_text(), 'example.test')


if __name__ == '__main__':
    unittest.main()

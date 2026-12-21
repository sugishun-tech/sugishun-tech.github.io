#!/usr/bin/env python3
"""Refresh the Debian Firefox ESR bundle. No browser profiles are accessed."""
# SPDX-License-Identifier: GPL-3.0-or-later
import argparse
import base64
import ctypes
import hashlib
import json
import os
import re
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'extension' / 'assets'
RAW = 'https://raw.githubusercontent.com/'
MAIN = RAW + 'uBlockOrigin/uAssets/master/'
PROD = RAW + 'uBlockOrigin/uAssets/gh-pages/'
YUKI = 'https://yuki2718.github.io/adblock2/japanese/'
YUKI_KEY = 'yuki2718-jp-plus'
YUKI_PATH = 'thirdparties/yuki2718/jpf-plus.txt'
YUKI_ENTRY = {
    'content': 'filters', 'group': 'regions', 'off': True,
    'title': '🇯🇵jp: Yuki2718 – AdGuard Japanese filter Plus',
    'tags': 'ads japanese 日本語 Yuki2718', 'lang': 'ja',
    'contentURL': [YUKI + 'jpf-plus.txt',
                   RAW + 'Yuki2718/adblock2/main/japanese/jpf-plus.txt',
                   'assets/' + YUKI_PATH],
    'supportURL': 'https://github.com/Yuki2718/adblock2',
}
JPN_PATH = 'thirdparties/adguard/7.txt'
JPN_URL = 'https://filters.adtidy.org/extension/ublock/filters/7.txt'
PSL = 'thirdparties/publicsuffix.org/list/effective_tld_names.dat'
PGL = 'thirdparties/pgl.yoyo.org/as/serverlist'
URLHAUS = 'thirdparties/urlhaus-filter/urlhaus-filter-online.txt'
MAX_SIZE = 16 * 1024 * 1024

# The build only contacts these endpoints. A changed catalog cannot instruct
# the updater to follow arbitrary URLs or to write arbitrary filenames.
# path -> (source, identifying text, minimum number of newlines)
FILES = {
    'assets.json': (RAW + 'gorhill/uBlock/master/assets/assets.json', '"assets.json"', 1),
    PSL: (MAIN + PSL, '// ===BEGIN ICANN DOMAINS===', 5000),
    PGL + '.txt': (MAIN + PGL, 'Peter Lowe', 1000),
    URLHAUS: (MAIN + URLHAUS, '! Title: Online Malicious URL Blocklist', 20),
    'ublock/badlists.txt': (PROD + 'filters/badlists.txt', 'https://', 5),
    JPN_PATH: (JPN_URL, '! Title: AdGuard Japanese filter', 3000),
    YUKI_PATH: (YUKI + 'jpf-plus.txt', '! Title: AdGuard Japanese filter Plus', 100),
    'thirdparties/yuki2718/jpfp-ub.txt': (YUKI + 'jpfp-ub.txt', '! Title: uBO module', 30),
}
for name in ('filters', 'privacy', 'badware', 'unbreak', 'quick-fixes'):
    FILES[f'ublock/{name}.min.txt'] = (
        f'{PROD}filters/{name}.min.txt', '! Title: uBlock filters', 10)
for name in ('EasyList', 'EasyPrivacy'):
    path = name.lower() + '.txt'
    FILES['thirdparties/easylist/' + path] = (
        PROD + 'thirdparties/' + path, '! Title: ' + name, 10000)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent='\t') + '\n').encode()


def validate(path, data):
    _, marker, minimum = FILES[path]
    if not 0 < len(data) <= MAX_SIZE:
        raise ValueError(f'{path}: invalid size')
    text = data.decode('utf-8-sig')
    if (marker not in text[:4096] or text.count('\n') < minimum or
            text.lstrip().startswith('<') or '\x00' in text):
        raise ValueError(f'{path}: unexpected or incomplete contents')
    if path.startswith('ublock/') and path.endswith('.min.txt'):
        key = Path(path).name.removesuffix('.min.txt')
        if f'#ublock-{key}' not in text[:512]:
            raise ValueError(f'{path}: filter identifier mismatch')
    if path == PSL and not text.rstrip().endswith('// ===END PRIVATE DOMAINS==='):
        raise ValueError('Incomplete public suffix data')
    if path == JPN_PATH:
        # Publisher's ABP checksum verifies completeness, not authenticity.
        normalized = data.replace(b'\r\n', b'\n')
        m = re.search(rb'^! Checksum: (\S+)\n', normalized, re.M)
        if not m:
            raise ValueError('Missing AdGuard checksum')
        body = normalized[:m.start()] + normalized[m.end():]
        digest = hashlib.md5(body, usedforsecurity=False).digest()
        if base64.b64encode(digest).rstrip(b'=') != m[1].rstrip(b'='):
            raise ValueError('Invalid AdGuard checksum')
    # The Firefox engine handles #include itself. Refuse new unbundled
    # dependencies, except the module explicitly guarded by "adguard".
    if path == YUKI_PATH:
        text = text.replace('\r\n', '\n')
        text = text.replace('!#if adguard\n!#include jpfp-ag.txt\n!#endif', '')
        ubo = '!#if ext_ublock\n!#include jpfp-ub.txt\n!#endif'
        if ubo not in text:
            raise ValueError('Missing Yuki2718 uBO module reference')
        text = text.replace(ubo, '')
    if '\n!#include ' in text or text.startswith('!#include '):
        raise ValueError(f'{path}: review new filter dependencies')


# Only these upstream families can supply privileged uBO filter syntax.
TRUSTED_DIRS = {
    'assets/ublock',
    'https://ublockorigin.github.io/uAssets/filters',
    'https://ublockorigin.github.io/uAssetsCDN/filters',
    'https://ublockorigin.pages.dev/filters',
    'https://cdn.jsdelivr.net/gh/uBlockOrigin/uAssetsCDN@main/filters',
}


def catalog(raw):
    items = json.loads(raw)
    if (not isinstance(items, dict) or len(items) < 40 or
            not isinstance(items.get('JPN-1'), dict) or
            items['JPN-1'].get('contentURL') != JPN_URL or YUKI_KEY in items):
        raise ValueError('Unexpected upstream asset catalog')
    items['JPN-1']['contentURL'] = [JPN_URL, 'assets/' + JPN_PATH]
    items[YUKI_KEY] = YUKI_ENTRY
    bundled = {'assets/' + path for path in FILES if not path.endswith('/jpfp-ub.txt')}
    used = set()
    for key, item in items.items():
        if (not re.fullmatch(r'[a-zA-Z0-9_.-]+', key) or
                key in ('__proto__', 'prototype', 'constructor') or
                not isinstance(item, dict) or item.get('content') not in ('internal', 'filters')):
            raise ValueError(f'Invalid asset {key!r}')
        urls = item.get('contentURL')
        urls = urls if isinstance(urls, list) else [urls]
        for field in (urls, item.get('cdnURLs') or [], item.get('patchURLs') or []):
            if not isinstance(field, list):
                raise ValueError(f'{key}: invalid URL list')
            for url in field:
                if not isinstance(url, str) or not re.fullmatch(
                    r'https://[^/\s]+/\S+|assets/[a-zA-Z0-9_./-]+', url
                ) or (url.startswith('assets/') and '..' in url):
                    raise ValueError(f'{key}: invalid source {url!r}')
                if key.startswith('ublock-'):
                    directory, _, filename = url.rpartition('/')
                    valid = (filename == '' and directory.startswith('https://')
                             if field is item.get('patchURLs') else
                             re.fullmatch(r'[a-zA-Z0-9_-]+(?:[.]min)?[.]txt', filename))
                    if directory not in TRUSTED_DIRS or not valid:
                        raise ValueError(f'{key}: untrusted filter source')
        local = bundled.intersection(urls)
        if not any(u.startswith('https://') for u in urls) or (
                item.get('off') is not True and not local):
            raise ValueError(f'{key}: missing download or offline fallback')
        # Remove alternative paths for unminified copies absent from the XPI.
        if isinstance(item['contentURL'], list):
            item['contentURL'] = [u for u in urls if u.startswith('https://') or u in local]
        used.update(local)
    if used != bundled:
        raise ValueError(f'Catalog no longer references {sorted(bundled - used)}')
    return encode(items)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(path):
    url = FILES[path][0]
    opener = urllib.request.build_opener(NoRedirect())
    for attempt in range(3):
        try:
            with opener.open(url, timeout=35) as response:
                data = response.read(MAX_SIZE + 1)
                length = response.headers.get('Content-Length')
                if (response.status != 200 or
                        (length is not None and len(data) != int(length))):
                    raise OSError('Incomplete response')
            validate(path, data)
            return catalog(data) if path == 'assets.json' else data
        except (OSError, HTTPException) as error:
            if attempt == 2:
                raise OSError(f'{url}: {error}') from error
            time.sleep(2 ** attempt)


def fingerprint(root):
    result = {}
    for path, (url, _, _) in FILES.items():
        data = (root / path).read_bytes()
        validate(path, data)
        result[path] = dict(source=url, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return encode(result)


def check(root=ASSETS):
    managed_tree(root)
    if fingerprint(root) != (root / 'sources.json').read_bytes():
        raise ValueError('Bundled lists do not match sources.json')


def exchange(first, second):
    # Debian Linux: publish a complete tree in one renameat2(RENAME_EXCHANGE).
    # On failure both directory names still refer to their original contents.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.renameat2(-100, os.fsencode(first), -100, os.fsencode(second), 2):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err))


def managed_tree(root):
    known = set(FILES) | {'NOTICE.txt', 'sources.json'}
    if root.is_symlink() or not (root / 'NOTICE.txt').is_file() or any(
        p.is_symlink() or (not p.is_dir() and str(p.relative_to(root)) not in known)
        for p in root.rglob('*')
    ):
        raise ValueError('Refusing to replace unmanaged files in assets/')


def update(root=ASSETS):
    managed_tree(root)
    with tempfile.TemporaryDirectory(dir=root.parent.parent, prefix='.assets-') as temp:
        stage = Path(temp) / 'assets'
        stage.mkdir()
        (stage / 'NOTICE.txt').write_bytes((root / 'NOTICE.txt').read_bytes())
        with ThreadPoolExecutor(max_workers=6) as pool:
            for path, data in zip(FILES, pool.map(fetch, FILES)):
                target = stage / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        (stage / 'sources.json').write_bytes(fingerprint(stage))
        managed_tree(root)
        exchange(stage, root)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true', help='verify local assets offline')
    try:
        if cli.parse_args().check:
            check()
        else:
            update()
        print(f'OK: {len(FILES)} assets')
    except (OSError, ValueError) as error:
        raise SystemExit(f'vblock: {error}') from error

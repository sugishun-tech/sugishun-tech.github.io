"""Verify same-version offline dictionary replacement on an isolated profile."""
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from firefox import ID, ROOT, XPI, backup, browser, dashboard, server, verify

sys.path.insert(0, str(ROOT/'tools'))
from update import fingerprint  # noqa: E402


def test():
    with TemporaryDirectory() as tmp, server() as (url, hits):
        root = Path(tmp)
        for directory in ('extension', 'tools'):
            shutil.copytree(ROOT/directory, root/directory)
        assets = root/'extension/assets'
        with (assets/'ublock/filters.min.txt').open('ab') as f:
            f.write(b'\n/vblock-probe.js$script\n')
        (assets/'sources.json').write_bytes(fingerprint(assets))
        subprocess.run([sys.executable, str(root/'tools/build.py')], check=True)
        profile = root/'profile'
        profile.mkdir()
        with browser(profile) as fx:
            for updated, xpi in enumerate((XPI, root/'dist/vblock.xpi', XPI)):
                assert fx.install(xpi) == ID
                dashboard(fx, ID)
                if updated == 0:
                    initial = backup(fx)
                else:
                    verify(initial, backup(fx))
                hits.clear()
                fx.navigate(url)
                print('Step', updated, hits)
                assert '/keep.js' in hits
                assert ('/vblock-probe.js' in hits) == (updated != 1)
                fx.navigate('about:blank')
            print('Same-version replacement and rollback passed')


if __name__ == '__main__':
    test()

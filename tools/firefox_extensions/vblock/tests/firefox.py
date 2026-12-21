"""Integration test for the built unsigned XPI. Temporary offline ESR profile only."""
import contextlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
XPI = ROOT/'dist/vblock.xpi'
FIREFOX = os.environ.get('FIREFOX', 'firefox-esr')
ID = 'vblock@sugishun'


def until(check, timeout=24):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(.1)
    raise TimeoutError(check)


class Session:
    def __init__(self, sock):
        self.sock = sock
        self.stream = sock.makefile('rb')
        self.count = 0
        assert self.read()['marionetteProtocol'] == 3
        response = self.call('WebDriver:NewSession', capabilities={'alwaysMatch': {}})
        print('Firefox', response['capabilities']['browserVersion'])

    def read(self):
        size = bytearray()
        while True:
            ch = self.stream.read(1)
            if not ch:
                raise EOFError
            if ch == b':':
                break
            size.extend(ch)
        return json.loads(self.stream.read(int(size)))

    def call(self, command, **args):
        self.count += 1
        raw = json.dumps([0, self.count, command, args]).encode()
        self.sock.sendall(str(len(raw)).encode()+b':'+raw)
        kind, serial, error, result = self.read()
        assert (kind, serial) == (1, self.count)
        if error:
            raise RuntimeError(command, error['message'], error.get('stacktrace', ''))
        if isinstance(result, dict) and 'value' in result:
            return result['value']
        return result

    def script(self, body, *args, async_=False):
        return self.call('WebDriver:ExecuteAsyncScript' if async_ else 'WebDriver:ExecuteScript',
                         script=body, args=args, newSandbox=False, sandbox=None)

    def navigate(self, url):
        self.call('WebDriver:Navigate', url=url)

    def install(self, path):
        name = self.call('Addon:Install', path=str(path.resolve()), temporary=False)
        print('Installed', name)
        return name

    def url(self, name):
        self.call('Marionette:SetContext', value='chrome')
        try:
            return self.script('return WebExtensionPolicy.getByID(arguments[0])?.getURL("")', name)
        finally:
            self.call('Marionette:SetContext', value='content')

    def diagnostic(self):
        self.call('Marionette:SetContext', value='chrome')
        try:
            print(self.script('return Services.console.getMessageArray().map(x=>x.message).filter(x=>x.includes("moz-extension") || x.includes("WebExtension")).slice(-20)'))
        finally:
            self.call('Marionette:SetContext', value='content')


@contextlib.contextmanager
def browser(profile):
    prefs = {
        'xpinstall.signatures.required': False, 'marionette.port': 0,
        'intl.locale.requested': os.environ.get('FX_LOCALE','ja'),
        'browser.shell.checkDefaultBrowser': False, 'browser.startup.page': 0,
        'browser.startup.homepage': 'about:blank', 'startup.homepage_welcome_url': '',
        'browser.startup.firstrunSkipsHomepage': True, 'browser.warnOnQuit': False,
        'browser.aboutwelcome.enabled': False, 'browser.tabs.warnOnClose': False,
        'browser.newtabpage.enabled': False, 'extensions.update.enabled': False,
        'extensions.getAddons.cache.enabled': False, 'app.normandy.enabled': False,
        'network.proxy.type': 1, 'network.proxy.http': '127.0.0.1',
        'network.proxy.ssl': '127.0.0.1', 'network.proxy.http_port': 1,
        'network.proxy.ssl_port': 1, 'network.proxy.no_proxies_on': 'localhost,127.0.0.1',
        'datareporting.policy.dataSubmissionEnabled': False,
        'datareporting.healthreport.uploadEnabled': False, 'toolkit.telemetry.enabled': False,
        'toolkit.telemetry.server': 'data:,', 'app.shield.optoutstudies.enabled': False,
        'messaging-system.rsexperimentloader.enabled': False, 'nimbus.telemetry.enabled': False,
        'app.normandy.api_url': '', 'services.settings.server': 'http://127.0.0.1:1/',
        'network.captive-portal-service.enabled': False,
        'network.connectivity-service.enabled': False,
    }
    (profile/'user.js').write_text(''.join(f'user_pref("{k}", {json.dumps(v)});\n' for k,v in prefs.items()))
    port_file = profile/'MarionetteActivePort'
    port_file.unlink(missing_ok=True)
    proc = subprocess.Popen([FIREFOX, '--headless', '--no-remote', '--profile', str(profile),
                             '--marionette', '--remote-allow-system-access', 'about:blank'])
    try:
        port = until(lambda: int(port_file.read_text() or 0) if port_file.exists() else 0)
        with socket.create_connection(('127.0.0.1', port), timeout=40) as sock:
            fx = Session(sock)
            try:
                yield fx
            except Exception:
                fx.diagnostic()
                raise
            finally:
                try:
                    fx.call('Marionette:Quit', flags=['eForceQuit'])
                    proc.wait(timeout=8)
                except (RuntimeError, OSError, EOFError, subprocess.TimeoutExpired):
                    pass
                fx.stream.close()
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def dashboard(fx, ext_id, initial=False):
    base = until(lambda: fx.url(ext_id))
    new = fx.call('WebDriver:NewWindow', type='tab')
    fx.call('WebDriver:SwitchToWindow', handle=new['handle'])
    fx.navigate(base + ('dashboard.html#support.html' if initial else 'dashboard.html#settings.html'))
    until(lambda: fx.script('''return document.querySelector('#iframe')?.contentDocument
                  ?.querySelector('#storageUsed')?.textContent.length > 2'''))
    return base


def message(fx, what, **params):
    return fx.script('''const done=arguments[arguments.length-1];
        vAPI.messaging.send('dashboard', arguments[0]).then(done);''',
        {'what': what, **params}, async_=True)


def backup(fx):
    return message(fx, 'backupUserData')['userData']


def assert_offline(fx):
    message(fx, 'updateNow')
    assert not message(fx, 'getLists')['isUpdating']
    urls = fx.script('''
        const done = arguments[arguments.length-1];
        browser.runtime.getBackgroundPage().then(bg => done(
          bg.performance.getEntriesByType('resource')
            .map(entry => entry.name).filter(url => /^https?:/.test(url))
        ));
    ''', async_=True)
    assert not urls, urls
    print('No background HTTP(S) resources, including after updateNow')


def upload(fx, data):
    return fx.script("""
        const w = document.querySelector('#iframe').contentWindow;
        const input = w.document.querySelector('#restoreFilePicker');
        const dt = new w.DataTransfer();
        dt.items.add(new w.File([arguments[0]], '設定.txt', { type: 'text/plain' }));
        w.confirm = msg => { w.prompted = true; return true; };
        w.alert = msg => { w.failed = msg; };
        input.files = dt.files;
        input.dispatchEvent(new w.Event('change'));
        return input.files[0].name;
    """, json.dumps(data, ensure_ascii=False))


def apply(fx, ext_id, data):
    active = fx.call('WebDriver:GetWindowHandle')
    other = next(t for t in fx.call('WebDriver:GetWindowHandles') if t != active)
    assert upload(fx, data) == '設定.txt'
    until(lambda: active not in fx.call('WebDriver:GetWindowHandles'))
    fx.call('WebDriver:SwitchToWindow', handle=other)
    return dashboard(fx, ext_id)


def custom(data):
    data['selectedFilterLists'] = ['user-filters', 'easylist', 'ublock-filters']
    data['userSettings'].update(advancedUserEnabled=True, autoUpdate=False, uiTheme='dark',
                                importedLists=['https://example.org/disabled.txt'],
                                externalLists='https://example.org/disabled.txt')
    data['hiddenSettings'].update(popupFontSize='15px')
    data['userFilters'] = ['! 移行テスト', '', '/vblock-probe.js$script', '127.0.0.1##.hidebox', '']
    data['whitelist'].append('white.example')
    data['dynamicFilteringString'] += '\nexample.org * 3p-script block'
    data['urlFilteringString'] = 'example.org https://cdn.test/ script block'
    data['hostnameSwitchesString'] += '\nno-popups: example.org true'
    return data


def original_backup(xpi):
    with tempfile.TemporaryDirectory() as temp, browser(Path(temp)) as fx:
        source = fx.install(xpi)
        assert source == 'uBlock0@raymondhill.net'
        dashboard(fx, source)
        apply(fx, source, custom(backup(fx)))
        data = backup(fx)
        assert '127.0.0.1##.hidebox' in data['userFilters']
        print('Exported real uBO backup:', data['version'])
        return data


def verify(data, actual):
    for k, v in data.items():
        if k in ('timeStamp', 'version'):
            continue
        assert v == actual[k], (k, v, actual[k])


@contextlib.contextmanager
def server():
    import http.server
    import threading
    hits = []
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == '/favicon.ico':
                self.send_response(204)
                self.end_headers()
                return
            hits.append(self.path)
            doc = self.path == '/'
            self.send_response(200)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Content-Type', 'text/html' if doc else 'application/javascript')
            self.end_headers()
            self.wfile.write(b'''<!doctype html><link rel="icon" href="data:,"><div class="hidebox">ad</div>
                <script src="/keep.js"></script>
                <script src="/vblock-probe.js"></script>
                <script src="/jss/external_pop.js?site=test"></script>
            ''' if doc else b'window.hits = (window.hits||0)+1;')

        def log_message(self, *args):
            pass
    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler) as http:
        worker = threading.Thread(target=http.serve_forever, daemon=True)
        worker.start()
        try:
            yield f'http://127.0.0.1:{http.server_port}/', hits
        finally:
            http.shutdown()
            worker.join()


def probe(fx, local, imported):
    url, hits = local
    hits.clear()
    fx.navigate(url)
    assert '/keep.js' in hits, hits
    if imported:
        assert '/vblock-probe.js' not in hits, hits
        until(lambda: fx.script("return getComputedStyle(document.querySelector('.hidebox')).display === 'none'"))
    else:
        assert '/vblock-probe.js' in hits, hits
        assert '/jss/external_pop.js?site=test' not in hits, hits
    print('Local server received', hits)


def check_popup(fx, local):
    # Exercise the same popup document as the browser action, in a tab.
    url, hits = local
    target = fx.call('WebDriver:GetWindowHandle')
    base = dashboard(fx, ID)
    panel = fx.call('WebDriver:GetWindowHandle')
    tab_id = fx.script("""
        const url = arguments[0], done = arguments[1];
        browser.tabs.query({}).then(tabs => done(tabs.find(t => t.url === url).id));
    """, url, async_=True)
    fx.navigate(base+f'popup-fenix.html?tabId={tab_id}&intab=1')
    until(lambda: fx.script("""return !document.body.classList.contains('loading') &&
          document.querySelector('#hostname').textContent.includes('127.0.0.1')"""))
    for off in (True, False):
        fx.script("document.querySelector('#switch').click()")
        until(lambda: fx.script("return document.body.classList.contains('off')===arguments[0] && vAPI.messaging.msgCounter===0", off))
        fx.call('WebDriver:SwitchToWindow', handle=target)
        hits.clear()
        fx.navigate(url)
        assert '/keep.js' in hits and ('/vblock-probe.js' in hits) == off, hits
        fx.call('WebDriver:SwitchToWindow', handle=panel)
    fx.call('WebDriver:CloseWindow')
    fx.call('WebDriver:SwitchToWindow', handle=target)
    print('Popup toggled off/on and server confirmed both changes')


def test(xpi=XPI, original=None):
    data = original_backup(original) if original else None
    with tempfile.TemporaryDirectory() as temp, server() as local:
        profile = Path(temp)
        with browser(profile) as fx:
            assert fx.install(xpi) == ID
            base = dashboard(fx, ID, True)
            assert fx.script("return location.hash === '#settings.html'")
            assert fx.script("return document.querySelectorAll('.tabButton:not([data-pane=\"no-dashboard.html\"])').length") == 5
            assert_offline(fx)
            initial = backup(fx)
            print('Defaults:', initial['selectedFilterLists'])
            lists = message(fx, 'getLists')
            assert not lists['allowRemoteLists']
            assert lists['netFilterCount'] > 80000, lists['netFilterCount']
            key = 'yuki2718-jp-plus'
            assert 'Yuki2718' in lists['available'][key]['title']
            print('Net / cosmetic', lists['netFilterCount'], lists['cosmeticFilterCount'])
            if fx.script("return browser.i18n.getUILanguage().startsWith('ja')"):
                assert key in initial['selectedFilterLists']
                count = lists['current'][key].get('entryCount', 0)
                print('Yuki compiled entries:', count)
                assert count > 500
                probe(fx, local, False)
            fx.navigate(base+'dashboard.html#3p-filters.html')
            until(lambda: fx.script("""return !!document.querySelector('#iframe')?.contentDocument
                ?.querySelector('[data-key="yuki2718-jp-plus"] .listname')"""))
            fx.script("""const input=document.querySelector('#iframe').contentDocument.querySelector('.searchfield input');
                input.value='Yuki2718';
                input.dispatchEvent(new input.ownerDocument.defaultView.Event('input'));
            """)
            until(lambda: fx.script("""return !!document.querySelector('#iframe').contentDocument
                .querySelector('[data-key="yuki2718-jp-plus"].searchMatch')"""))
            for page in ('1p-filters', 'dyna-rules', 'whitelist'):
                print('Loading', page)
                fx.navigate(base+f'dashboard.html#{page}.html')
                until(lambda: fx.script('''return document.querySelector('#iframe')?.contentWindow
                    ?.location.pathname === arguments[0] && !!document.querySelector('#iframe').contentDocument
                    .querySelector('.CodeMirror') && document.querySelector('#iframe').contentWindow.hasUnsavedData?.() === false &&
                    document.querySelector('#iframe').contentWindow.vAPI.messaging.msgCounter === 0''', '/'+page+'.html'))
            fx.navigate(base+'dashboard.html#settings.html')
            until(lambda: fx.script("return !!document.querySelector('#iframe')?.contentDocument?.querySelector('#import')"))
            upload(fx, {**initial, 'userFilters': None})
            until(lambda: fx.script("return !!document.querySelector('#iframe').contentWindow.failed"))
            verify(initial, backup(fx))
            print('All five tabs and invalid restore passed')
            if data is None:
                data = custom(backup(fx))
            apply(fx, ID, data)
            assert_offline(fx)
            actual = backup(fx)
            verify(data, actual)
            assert not message(fx, 'getLists')['allowRemoteLists']
            print('Backup round trip passed')
            probe(fx, local, True)
            check_popup(fx, local)
            fx.diagnostic()
        with browser(profile) as fx:
            dashboard(fx, ID)
            assert_offline(fx)
            verify(actual, backup(fx))
            probe(fx, local, True)
            print('Permanent install and restart passed')
            fx.navigate(fx.url(ID)+'dashboard.html#settings.html')
            until(lambda: fx.script("return !!document.querySelector('#iframe')?.contentDocument?.querySelector('#import')"))
            # Turning downloads on locally must not survive a restore, even
            # if the restored configuration selects a custom remote list.
            assert message(fx, 'allowRemoteLists', value=True)
            url = 'https://example.org/disabled.txt'
            data['selectedFilterLists'].append(url)
            base = apply(fx, ID, data)
            verify(data, backup(fx))
            assert not message(fx, 'getLists')['allowRemoteLists']
            assert_offline(fx)
            fx.navigate(base+'dashboard.html#3p-filters.html')
            until(lambda: fx.script("""const doc=document.querySelector('#iframe')?.contentDocument;
                return doc?.querySelector('#buttonUpdate')?.disabled &&
                Array.from(doc.querySelectorAll('.checked .unavailable')).some(s=>s.getClientRects().length);
            """))
            print('Uncached selected list flagged and download consent reset')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--xpi', type=Path, default=XPI)
    parser.add_argument('--ubo', type=Path, help='Optional trusted original uBlock Origin XPI')
    args = parser.parse_args()
    test(args.xpi, args.ubo)

"""Compare original and fork in Firefox with only local data and local JS."""
import http.server
import json
from pathlib import Path
import sys
import tempfile
import threading
from firefox import ROOT, browser


def compare(upstream):
    # Serve only JS dependencies and the fixed test lists on the loopback
    # address. Avoid exposing the working directory or arbitrary paths.
    assets = ROOT/'extension/assets'
    files = json.loads((assets/'sources.json').read_text())
    payload = {
        '/': ('text/html', b'<!doctype html><meta charset="utf-8"><title>vBlock</title>'),
        '/trace.mjs': ('text/javascript', (ROOT/'tests/trace.mjs').read_bytes()),
        '/lists': ('application/json', json.dumps({
            'assets/'+name: (assets/name).read_text()
            for name in ('sources.json', *files)
            if name == 'sources.json' or name.endswith('.txt')
        }).encode()),
    }
    for prefix, path in [('ubo', upstream), ('vblock', ROOT/'extension')]:
        if not (path/'js/static-net-filtering.js').is_file():
            raise ValueError('Expected uBlock Origin src/ directory')
        for directory in ('js', 'lib'):
            for f in (path/directory).rglob('*.js'):
                if f.is_file() and f.resolve().is_relative_to(path.resolve()):
                    payload[f'/{prefix}/{f.relative_to(path)}'] = ('text/javascript', f.read_bytes())

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in payload:
                self.send_error(404)
                return
            kind, data = payload[self.path]
            self.send_response(200)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Content-Security-Policy', "default-src 'self'")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with tempfile.TemporaryDirectory() as tmp, browser(Path(tmp)) as fx:
                fx.sock.settimeout(130)
                fx.call('WebDriver:SetTimeouts', script=120000)
                fx.navigate('http://127.0.0.1:%d/' % server.server_port)
                result = fx.script("""
                    const done = arguments[arguments.length - 1];
                    (async () => {
                        const { compare, load } = await import('/trace.mjs');
                        const data = await fetch('/lists').then(r => r.json());
                        const libs = [];
                        for ( const src of ['/ubo/', '/vblock/'] ) {
                            libs.push(await load(new URL(src, location.href)));
                        }
                        const log = [];
                        compare(libs, key => data[key], true, message => log.push(message));
                        done({log});
                    })().catch(error => done({error: String(error) + '\\n' + error.stack}));
                """, async_=True)
                if 'error' in result:
                    raise RuntimeError(result['error'])
                print(*result['log'], sep='\n')
        finally:
            server.shutdown()
            worker.join()


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('Usage: python3 tests/benchmark.py ../ublock/src')
    compare(Path(sys.argv[1]))

// SPDX-License-Identifier: GPL-3.0-or-later
// Shared by SpiderMonkey in Firefox ESR and Node.js.
export { compare, compile, context, field, load, x, y };

async function load(root) {
    const module = name => import(new URL('js/' + name + '.js', root));
    const lib = Object.assign({}, ...await Promise.all([
        module('static-net-filtering'), module('static-filtering-io'),
        module('static-filtering-parser'), module('filtering-context'),
    ]));
    (await module('publicsuffix')).default.parse('com\nnet\norg\njp\nco.jp\ntest\nio\n');
    lib.DynamicURLRuleFiltering = (await module('url-net-filtering')).default;
    return lib;
}

function context(lib, path = '') {
    return new lib.FilteringContext()
        .setTabURL('https://www.example.com/')
        .setDocOrigin('https://www.example.com')
        .setURL('https://cdn.test/' + path)
        .setType('script').setMethod('GET');
}

function compile(lib, lines, engine = new lib.StaticNetFilteringEngine(), strict = true) {
    const writer = new lib.CompiledListWriter();
    const compiler = new lib.FilterCompiler();
    const parser = new lib.AstFilterParser({
        maxTokenLength: lib.MAX_TOKEN_LENGTH, canFilterResponseBody: true,
    });
    compiler.start(writer);
    for ( const line of lines ) {
        if ( !line || line.startsWith('!') || line.includes('##') || line.includes('#@#') ) { continue; }
        parser.parse(line);
        const ok = parser.isNetworkFilter() && !parser.hasError() && compiler.compile(parser, writer);
        if ( strict && !ok ) { throw new Error('Invalid rule: ' + line); }
    }
    compiler.finish(writer);
    parser.finish();
    engine.fromCompiled(new lib.CompiledListReader(writer.toString()));
    engine.freeze();
    engine.optimize();
    return engine;
}

const field = value => [ { name: 'X-Mode', value } ];
const x = field('x');
const y = field('y');

// The benchmark uses local lists, seeded synthetic URLs and actual matcher
// code. No browser startup, network, list compilation or page rendering timed.
function fixture(lib, read) {
    const lines = [];
    for ( const file of Object.keys(JSON.parse(read('assets/sources.json'))) ) {
        if ( !file.endsWith('.txt') || file.endsWith('/badlists.txt') ) { continue; }
        const raw = read('assets/' + file).replace(/ \\\r?\n    /g, '');
        const env = [ 'firefox', 'ublock', 'html_filtering', 'native_css_has' ];
        for ( const line of lib.utils.preparser.prune(raw, env).split(/\r?\n/) ) { lines.push(line); }
    }
    lines.push(
        '||cdn.test/check$header=x-mode:x',
        '||cdn.test/check$header=x-mode:y',
        '@@||cdn.test/check$header=x-mode:y',
        '||cdn.test/tracker$script',
        '@@||cdn.test/tracker/allowed$script',
        '||cdn.test/path$removeparam=width'
    );
    return { engine: compile(lib, lines, undefined, false), c: context(lib) };
}

function requests(n) {
    let seed = 42;
    const random = bound => {
        seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
        return Math.floor(seed / 4294967296 * bound);
    };
    const choose = a => a[random(a.length)];
    const hosts = [
        'assets.example.com', 'www.example.com', 'www.google.com', 'www.google-analytics.com',
        'fonts.gstatic.com', 'cdn.example.jp', 'www.youtube.com', 'ad.doubleclick.net',
        'assets.github.io', 'www.amazon.co.jp', 'www.cloudflare.com', 'static.example.com',
        'www.facebook.com', 'pbs.twimg.com', 'images.example.com', 'www.googletagmanager.com',
    ];
    const paths = [
        'a.js', 'i/photo.jpg', 's/123/v5678/core.js', 'static/default.min.js',
        'static/main.min.css', 'adserver/ads.js', 'js/pixel.gif', 'pagead/js/adsbygoogle.js',
        'api/v1/list', 'plausible.js', 'sockjs.min.js', 'bootstrap.css', 'metrics.js',
        'images/logo.png', 'watch', 'api', 'content.php',
    ];
    const types = [
        'script', 'image', 'script', 'xmlhttprequest', 'stylesheet',
        'image', 'font', 'sub_frame', 'media', 'xmlhttprequest',
    ];
    const headers = [
        'Date', 'Server', 'Last-Modified', 'Connection', 'Vary', 'Cache-Control', 'Expires',
        'Alt-Svc', 'Content-Type', 'Content-Length', 'ETag', 'Content-Encoding', 'Via', 'Set-Cookie',
    ].map(name => ({ name, value: 'test' }));
    const positive = headers.concat(x), exempt = headers.concat(y);
    const cookies = [ { name: 'Cookie', value: 'hello=guest' } ];
    const forced = ['check', 'tracker', 'tracker/allowed', 'path'];
    return Array.from({ length: n }, (_, i) => {
        const version = random(1e9).toString(36);
        const query = random(2) ? '?v=' + version + '&width=60' : '';
        const which = i % 32;
        const path = which < forced.length
            ? 'cdn.test/' + forced[which] + '/' + version
            : choose(hosts) + '/' + version + '/' + choose(paths);
        return {
            url: 'https://' + path + query,
            type: which < forced.length ? 'script' : choose(types),
            res: which === 0 ? (random(2) ? positive : exempt) : headers,
            req: random(100) < 2 ? cookies : [],
        };
    });
}

function run({ engine, c }, rows, mode, trace) {
    let total = 0;
    for ( const { url, type, res, req } of rows ) {
        c.setURL(url).setType(type);
        c.redirectURL = undefined;
        if ( mode === 'headers' ) {
            total += engine.matchHeaders(c, res, req);
            continue;
        }
        const result = engine.matchRequest(c);
        const rule = trace && result ? engine.toLogData()?.raw : undefined;
        let redirected = 0, header = 0;
        if ( result === 1 ) {
            redirected = engine.matchAndFetchModifiers(c, 'redirect-rule')?.length || 0;
        } else {
            engine.transformURL(c);
            if ( engine.hasQuery(c) ) { engine.filterQuery(c); }
            if ( type === 'image' || type === 'sub_frame' ) { engine.urlSkip(c, false); }
            header = engine.matchHeaders(c, res, req);
        }
        total += result + header + redirected + Number(c.redirectURL !== undefined);
        if ( trace ) {
            trace.push([result, rule, header, header ? engine.toLogData()?.raw : '', redirected, c.redirectURL]);
        }
    }
    return total;
}

function compare(libraries, read, bench, log) {
    const rows = requests(16384);
    const contexts = libraries.map(lib => fixture(lib, read));
    const upstream = contexts.length === 2;
    const labels = upstream ? ['uBO', 'vBlock'] : ['vBlock'];
    const traces = contexts.map(ctx => {
        const trace = [];
        run(ctx, rows, 'mixed', trace);
        return trace;
    });
    for ( const col of [0, 2] ) {
        const values = new Set(traces[0].map(row => row[col]));
        if ( values.size !== 3 || ![0, 1, 2].every(n => values.has(n)) ) {
            throw new Error('Incomplete test coverage');
        }
    }
    if ( upstream ) {
        for ( let i = 0; i < rows.length; i++ ) {
            if ( traces[1][i].some((value, k) => value !== traces[0][i][k]) ) {
                throw new Error('Decision mismatch on ' + rows[i].url);
            }
        }
        log(rows.length + ' matched traces');
    }
    log('Compiled network entries: ' + contexts.map(ctx => ctx.engine.getFilterCount()));
    if ( !bench ) { return; }
    for ( const mode of [ 'mixed', 'headers' ] ) {
        const samples = contexts.map(() => []);
        for ( let i = 0; i < 15; i++ ) {
            let checksum;
            for ( let j = 0; j < contexts.length; j++ ) {
                const k = (i + j) % contexts.length;
                const start = performance.now();
                const value = run(contexts[k], rows, mode);
                const elapsed = performance.now() - start;
                if ( i >= 4 ) { samples[k].push(elapsed); }
                checksum ??= value;
                if ( value !== checksum ) { throw new Error('Mismatched totals'); }
            }
        }
        log(mode + ' median of 11 x ' + rows.length + ' requests (ms): ' +
            samples.map((a, i) => labels[i] + '=' + a.sort((x, y) => x - y)[5].toFixed(2)).join(' '));
    }
}

// SPDX-License-Identifier: GPL-3.0-or-later
// No browser or network required. Exercise the actual replacement scripts.
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { runInNewContext } from 'node:vm';

const extension = new URL('../extension/', import.meta.url);
const shims = new URL('web_accessible_resources/', extension);
const read = (file, root = extension) => readFile(new URL(file, root), 'utf8');

test('replacement scripts have no request, beacon, or navigation calls', async () => {
    const files = (await readdir(shims)).filter(name => name.endsWith('.js'));
    assert.ok(files.length > 10);
    await Promise.all(files.map(async file => {
        const code = await read(file, shims);
        assert.doesNotMatch(code, /\b(?:fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|open|location\.(?:assign|replace))\s*\(/, file);
        assert.doesNotMatch(code, /\.(?:src|href|location)\s*=\s*(?!\s*['"](?:about:blank|data:))[^=\s]/, file);
    }));
});

test('stream replacement returns local events for live, pod and VOD requests', async () => {
    const sent = [];
    const window = {};
    runInNewContext(await read('google-ima-dai.js', shims), {
        window, URL, fetch: (...args) => { sent.push(args); },
        requestAnimationFrame: callback => callback(),
    });
    const { StreamManager, StreamEvent } = window.google.ima.dai.api;
    for ( const fields of [
        { assetKey: 'example' },
        { networkCode: 'example', customAssetKey: 'asset' },
        { contentSourceId: 'c', videoId: 'v' },
        { liveStreamEventId: 'local' },
        { vodConfigId: 'vod' },
        {},
    ] ) {
        const manager = new StreamManager();
        const events = [];
        manager.addEventListener(Object.values(StreamEvent.Type), event => events.push(event.type));
        manager.requestStream({ ...fields, apiKey: 'private', authToken: 'private' });
        assert.deepEqual(events, ['streamInitialized', Object.keys(fields).length ? 'loaded' : 'error']);
        assert.equal(manager.getStreamData().url, '');
    }
    assert.deepEqual(sent, []);
});

test('analytics compatibility callbacks work without link navigation', async () => {
    const visited = [];
    const window = { location: { assign: url => visited.push(url) } };
    runInNewContext(await read('google-analytics_ga.js', shims), { window });
    window._gaq.push(['_link', 'https://example.org/']);
    window._gat._getTracker()._link('https://example.org/');
    let called = false;
    window._gaq.push(['_set', 'hitCallback', () => { called = true; }]);
    assert.ok(called);
    assert.deepEqual(visited, []);
});

test('logger never embeds a remote preview', async () => {
    const source = await read('js/logger-ui.js');
    assert.doesNotMatch(source, /(?:create|createElement)\(['"](?:img|video|audio)['"]\)|createPreview\(/);
    assert.match(source, /code-viewer\.html\?url=/);
});

test('the viewer stages links and only a trusted action can make a bounded anonymous GET', async () => {
    const [viewer, remote] = await Promise.all([read('js/code-viewer.js'), read('js/remote-text.js')]);
    const requests = [];
    const buttons = new Map();
    const node = selector => {
        if ( !buttons.has(selector) ) {
            const attrs = new Map();
            buttons.set(selector, {
                children: [], value: '', prepend(child) { this.children.unshift(child); },
                setCustomValidity(msg) { this.msg = msg; }, reportValidity() {},
                setAttribute: attrs.set.bind(attrs), hasAttribute: attrs.has.bind(attrs),
                removeAttribute: attrs.delete.bind(attrs),
            });
        }
        return buttons.get(selector);
    };
    const dom = {
        on(target, name, ...handlers) {
            const el = typeof target === 'string' ? node(target) : target;
            el[name] = handlers.at(-1);
        },
        cl: { add() {}, remove() {} },
    };
    class CodeMirror {
        static Doc = class { constructor(text) { this.text = text; } };
        addOverlay() {}
        setValue(text) { this.doc = new CodeMirror.Doc(text); }
        getDoc() { return this.doc; }
        swapDoc(doc) { this.doc = doc; }
        focus() {}
    }
    const script = remote.replace(/^export /gm, '') + '\n' + viewer.replace(/^import .*;$/gm, '');
    runInNewContext(script, {
        URL, URLSearchParams, AbortSignal, TextDecoder, CodeMirror, dom, qs$: node,
        vAPI: { messaging: { send: async () => null } },
        self: {}, i18n$: id => id,
        uBlockDashboard: { patchCodeMirrorEditor() {} },
        document: {
            location: { search: '?url=https%3A%2F%2Fexample.org%2Ftest%23fragment' },
            createElement: () => ({}),
        },
        fetch: async (url, options) => {
            requests.push({ url, options });
            return new Response('safe');
        },
    });
    const field = node('#header input[type="url"]');
    const reload = node('#reloadURL');
    assert.equal(field.value, 'https://example.org/test');
    await reload.click({ isTrusted: false });
    for ( const url of ['http://example.org/', 'file:///tmp/test', 'https://user:pass@example.org/', 'data:text/plain,abc'] ) {
        field.value = url;
        field.input();
        await reload.click({ isTrusted: true });
        assert.equal(field.msg, 'HTTPS');
    }
    assert.equal(requests.length, 0);
    field.value = 'https://example.org/test';
    await reload.click({ isTrusted: true });
    assert.equal(field.msg, '');
    assert.equal(requests.length, 1);
    const { url, options } = requests[0];
    assert.equal(url, 'https://example.org/test');
    assert.equal(options.credentials, 'omit');
    assert.equal(options.redirect, 'error');
    assert.equal(options.referrerPolicy, 'no-referrer');
    assert.ok(options.signal);
    node('#content').click({ target: { textContent: '/next', previousSibling: null, nextSibling: null } });
    assert.equal(field.value, 'https://example.org/next');
    assert.equal(requests.length, 1);
});

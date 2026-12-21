// SPDX-License-Identifier: GPL-3.0-or-later
// Offline only. Use data URLs for Debian Node versions treating .js as CJS.
import { strict as assert } from 'node:assert';
import { afterEach, test } from 'node:test';
import { createHash, webcrypto } from 'node:crypto';
import { readFile } from 'node:fs/promises';

const read = name => readFile(new URL('../extension/js/' + name, import.meta.url), 'utf8');
const asModule = js => 'data:text/javascript;base64,' + Buffer.from(js).toString('base64');
const [remote, worker] = await Promise.all([read('remote-text.js'), read('diff-updater.js')]);
const helper = asModule(remote);
const { fetchTextHTTPS, MAX_TEXT_BYTES } = await import(helper);
globalThis.crypto ??= webcrypto;
const messages = [];
globalThis.postMessage = data => messages.push(data);
const { applyPatch, parsePatch, fetchAndApplyAllPatches } = await import(asModule(
    worker.replace('./remote-text.js', helper) +
    '\nexport { applyPatch, parsePatch, fetchAndApplyAllPatches };'
));
assert.deepEqual(messages, [{ what: 'ready' }]);
const base = 'https://cdn.example.org/lists/';
const originalFetch = globalThis.fetch;
afterEach(() => { globalThis.fetch = originalFetch; });

test('HTTPS only, no redirects, cookies or referrer, split multibyte characters', async () => {
    let calls = 0;
    globalThis.fetch = async (url, options) => {
        calls++;
        assert.equal(url, base);
        assert.equal(options.credentials, 'omit');
        assert.equal(options.redirect, 'error');
        assert.equal(options.referrerPolicy, 'no-referrer');
        assert.ok(options.signal instanceof AbortSignal);
        return new Response(new ReadableStream({
            start(ctrl) {
                const bytes = new TextEncoder().encode('日本');
                ctrl.enqueue(bytes.slice(0, 2));
                ctrl.enqueue(bytes.slice(2));
                ctrl.close();
            },
        }));
    };
    for ( const url of ['http://example.org', 'https://a:b@example.org', 'file:///abc', 'data:,data'] ) {
        await assert.rejects(fetchTextHTTPS(url), TypeError);
    }
    assert.equal(await fetchTextHTTPS(new URL(base)), '日本');
    assert.equal(calls, 1);
});

test('reject non-200 responses, invalid UTF-8 and oversized or compressed bodies', async () => {
    for ( const status of [204, 206, 302, 404, 500] ) {
        globalThis.fetch = async () => new Response(null, { status });
        await assert.rejects(fetchTextHTTPS(base), { status });
    }
    globalThis.fetch = async () => new Response(Uint8Array.of(0xe3));
    await assert.rejects(fetchTextHTTPS(base), TypeError);
    globalThis.fetch = async () => new Response('ok', { headers: { 'Content-Length': MAX_TEXT_BYTES + 1 } });
    await assert.rejects(fetchTextHTTPS(base), RangeError);
    let cancelled = false;
    globalThis.fetch = async () => new Response(new ReadableStream({
        start(ctrl) {
            ctrl.enqueue(Uint8Array.of(65));
            ctrl.enqueue(new Uint8Array(MAX_TEXT_BYTES));
        },
        cancel() { cancelled = true; },
    }), { headers: { 'Content-Length': 1, 'Content-Encoding': 'gzip' } });
    await assert.rejects(fetchTextHTTPS(base), RangeError);
    assert.equal(cancelled, true);
});

test('timeout is forwarded to the fetch operation', async () => {
    globalThis.fetch = async (url, { signal }) => {
        await new Promise(resolve => setTimeout(resolve, 20));
        signal.throwIfAborted();
        return new Response('too late');
    };
    await assert.rejects(fetchTextHTTPS(base, 1), { name: 'TimeoutError' });
});

test('opt-out cancels in-flight requests and prevents new ones', async () => {
    const control = new AbortController();
    let calls = 0;
    globalThis.fetch = async (url, { signal }) => {
        calls++;
        control.abort();
        signal.throwIfAborted();
    };
    for ( let i = 0; i < 2; i++ ) {
        await assert.rejects(fetchTextHTTPS(base, 30000, control.signal), { name: 'AbortError' });
    }
    assert.equal(calls, 1);
});

test('parallel includes share a decoded byte budget', async () => {
    const budget = { remaining: 5 };
    let calls = 0;
    globalThis.fetch = async () => {
        calls++;
        return new Response('日'); // Three UTF-8 bytes
    };
    const request = () => fetchTextHTTPS(base, 30000, undefined, budget);
    const outcomes = await Promise.allSettled([request(), request()]);
    assert.equal(outcomes.filter(v => v.status === 'fulfilled').length, 1);
    assert.equal(budget.remaining, 0);
    await assert.rejects(request(), RangeError);
    assert.equal(calls, 2);
});

test('RCS -n commands use original coordinates and preserve inserted blank lines', () => {
    assert.equal(applyPatch('a\nb\nc\nd\ne\n', 'a0 1\n始\nd2 2\na3 3\nx\n\ny\nd5 1'),
        '始\na\nx\n\ny\nd\n');
    assert.equal(applyPatch('a\nb', 'd1 2\na2 1\nz'), 'z');
    assert.equal(applyPatch('a\n', 'a1 1\n'), 'a\n\n');
});

test('invalid counts, truncated additions and out-of-order edits are rejected', () => {
    for ( const diff of [
        'a1 2000000000\nx', 'd0 1', 'a2 1', 'a1 0', 'd2 2',
        'd1 2\na1 1\nf', 'd1 1\nd1 1', 'a1 1\nx\ninvalid',
        'a0 123456789123456789123456789\ny', 'd9999999999999999999 1',
    ] ) {
        assert.equal(applyPatch('a\nb', diff), undefined, diff);
    }
    for ( const n of [0, -1, 3, '2x', 1e20] ) {
        assert.equal(parsePatch(`diff name:a checksum:1234567890 lines:${n}\na0 1\nx\n`), undefined);
    }
    for ( const header of ['name:a checksum:abcd', 'name:a name:b checksum:1234567890', 'checksum:1234567890'] ) {
        assert.equal(parsePatch(`diff ${header} lines:1\nd1 1`), undefined);
    }
});

const request = (patchPath, diffName = 'sample') => ({
    patchPath, diffName, cdnURLs: [base], fetch: true, text: 'a\nb\n', diffExpires: 1,
});
test('untrusted diff path cannot switch hosts, ports, protocols or credentials', async () => {
    let calls = 0;
    globalThis.fetch = async () => { calls++; return new Response(''); };
    for ( const path of [
        'https://other.example.org/p', '//other.example.org/p', 'http://cdn.example.org/p',
        'https://cdn.example.org:1234/p', 'https://user@cdn.example.org/p', 'file:///abc',
    ] ) {
        const result = await fetchAndApplyAllPatches(request(path));
        assert.equal(result.status, 'nopatch');
    }
    assert.equal(calls, 0);
});

test('verify patched text and reuse one request for multiple filters in the same patch', async () => {
    let calls = 0;
    const sum = createHash('sha1').update('a\n日本\n').digest('hex').slice(0, 12);
    globalThis.fetch = async () => {
        calls++;
        return new Response(`diff name:sample checksum:${sum} lines:3\nd2 1\na2 1\n日本\n` +
            'diff name:other checksum:012345abcd lines:1\nd1 1\n');
    };
    const first = await fetchAndApplyAllPatches(request('../patch.txt#sample'));
    assert.equal(first.status, 'updated');
    assert.equal(first.text, 'a\n日本\n');
    const second = await fetchAndApplyAllPatches(request('../patch.txt#other', 'other'));
    assert.match(second.error, /^badchecksum/);
    assert.equal(second.text, 'a\nb\n');
    assert.equal(calls, 1);
});

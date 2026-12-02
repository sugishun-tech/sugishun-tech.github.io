import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { AUTHOR } from '../js/core/config.js';
import { sortEvents, matchesFilter } from '../js/core/utils.js';
import { validateSnapshot, fetchSnapshot } from '../scripts/lib/snapshot.mjs';
import { normalizeSiteURL, renderDocument, renderRSS, renderSitemap, paginatePosts, safeJSON, xml, hash, excerpt } from '../scripts/lib/templates.mjs';
import { parseArguments, siteFiles, writeSite } from '../scripts/build.mjs';

const event = (number, created_at = 1700000000 - number, content = `投稿 ${number}`) => ({
  id: number.toString(16).padStart(64, '0'), pubkey: AUTHOR, kind: 1, created_at,
  content, tags: [], sig: '0'.repeat(128),
});
const reader = (events, cap = Infinity) => ({
  calls: [], async queryRaw(filters) {
    this.calls.push(structuredClone(filters[0]));
    return sortEvents(events).filter(item => matchesFilter(item, filters[0])).slice(0, Math.min(filters[0].limit, cap));
  },
});

test('snapshot reads all pages and does not skip the inclusive second', async () => {
  const expected = Array.from({length: 233}, (_, index) => event(index + 1, 1700000000 - Math.floor(index / 3)));
  const relay = reader(expected, 100);
  const result = await fetchSnapshot(relay, {now: 1700000000});
  assert.deepEqual(result.events, sortEvents(expected));
  assert.equal(result.events.length, new Set(result.events.map(item => item.id)).size);
  assert.ok(relay.calls.every(filter => filter.authors[0] === AUTHOR && filter.kinds[0] === 1));
});

test('snapshot follows a silent cap with older posts instead of trusting a short EOSE', async () => {
  const expected = Array.from({length: 165}, (_, index) => event(index + 1));
  const relay = reader(expected, 12);
  const result = await fetchSnapshot(relay, {now: 1700000000});
  assert.deepEqual(result.events, sortEvents(expected));
});

test('snapshot uses known relay capacity without redundant saturated-tail probes', async () => {
  const expected = Array.from({length: 2000}, (_, index) => event(index + 1));
  const relay = reader(expected, 100);
  const result = await fetchSnapshot(relay, {now: 1700000000});
  assert.deepEqual(result.events, sortEvents(expected));
  assert.ok(result.queries <= 22, `unexpected redundant requests: ${result.queries}`);
  assert.equal(relay.calls.filter(filter => filter.limit === 1).length, 1, 'only final exhaustion needs an older-second probe');
});

test('snapshot refuses a saturated same-second prefix with unseen events', async () => {
  const relay = reader(Array.from({length: 101}, (_, index) => event(index + 1, 1700000000)), 100);
  await assert.rejects(fetchSnapshot(relay, {now: 1700000000}), /同じ秒/);
});

test('exactly 100 events in the last second remains unprovable at the relay cap', async () => {
  const relay = reader(Array.from({length: 100}, (_, index) => event(index + 1, 1700000000)), 100);
  await assert.rejects(fetchSnapshot(relay, {now: 1700000000}), /同じ秒/);
});

test('uncapped same-second group smaller than known result cap is complete', async () => {
  const expected = Array.from({length: 95}, (_, index) => event(index + 1, 1700000000));
  const result = await fetchSnapshot(reader(expected), {now: 1700000000});
  assert.deepEqual(result.events, expected);
});

test('snapshot retains only the current boundary count across changing second sizes', async () => {
  const expected = [];
  for (const [offset, count] of [6, 49, 3, 91, 1, 29, 2].entries()) {
    for (let index = 0; index < count; index++) expected.push(event(expected.length + 1, 1700000000 - offset));
  }
  const relay = reader(expected, 100);
  const result = await fetchSnapshot(relay, {now: 1700000000, pageSize: 30});
  assert.deepEqual(result.events, sortEvents(expected));
  assert.ok(result.queries < 20);
});

test('snapshot propagates incomplete reads, bounds growth, and rejects outside filters', async () => {
  await assert.rejects(fetchSnapshot({queryRaw: async () => { throw new Error('EOSE timeout'); }}), /EOSE timeout/);
  await assert.rejects(fetchSnapshot(reader([event(1), event(2)]), {maxPosts: 1}), /上限/);
  await assert.rejects(fetchSnapshot({queryRaw: async () => [{...event(1), pubkey: 'f'.repeat(64)}]}), /取得条件/);
});

test('import requires the fixed author and a verified event signature', async () => {
  await assert.rejects(validateSnapshot([event(1)]), /署名/);
  await assert.rejects(validateSnapshot([{...event(1), pubkey: 'f'.repeat(64)}], {verify: async () => true}), /固定公開鍵/);
  await assert.rejects(validateSnapshot([{...event(1), kind: 0}], {verify: async () => true}), /kind:1/);
  await assert.rejects(validateSnapshot([{...event(1), created_at: Number.MAX_SAFE_INTEGER}], {verify: async () => true}), /投稿日時/);
  assert.deepEqual(await validateSnapshot({events: [event(2), event(1), event(1)]}, {verify: async () => true}), [event(1), event(2)]);
});

test('site URL supports project Pages/custom domains and rejects ambiguous URLs', () => {
  assert.equal(normalizeSiteURL('https://user.github.io/tonegawa'), 'https://user.github.io/tonegawa/');
  assert.equal(normalizeSiteURL('https://example.org/'), 'https://example.org/');
  assert.equal(normalizeSiteURL(''), '');
  for (const value of ['http://example.org', 'https://user:pass@example.org/', 'https://example.org/#fragment', 'https://example.org/?q=x', 'javascript:alert(1)']) {
    assert.throws(() => normalizeSiteURL(value));
  }
});

test('post is present in ordinary HTML, escaped, and has a unique canonical and JSON-LD', () => {
  const item = event(1, 1700000000, '</script><script>alert(1)</script>\n日本語 & English');
  const siteUrl = 'https://user.github.io/tonegawa/', route = `posts/${item.id}/`;
  const html = renderDocument({siteUrl, path: route, basePath: '../../', events: [item], page: 'post'});
  assert.match(html, /&lt;\/script&gt;&lt;script&gt;alert\(1\)&lt;\/script&gt;/);
  assert.ok(!html.includes('<script>alert(1)</script>'));
  assert.ok(html.includes(`<link rel="canonical" href="${siteUrl}${route}">`));
  const schema = html.match(/<script type="application\/ld\+json">(.*?)<\/script>/s)?.[1];
  const graph = JSON.parse(schema)['@graph'];
  assert.equal(graph.find(item => item['@type'] === 'BlogPosting').datePublished, '2023-11-14T22:13:20.000Z');
  assert.ok(graph.every(item => !('author' in item) && !('publisher' in item)));
  assert.ok(html.includes(`sha256-${hash(schema)}`));
  assert.match(html, /data-page="post" data-base="\.\.\/\.\.\/"/);
});

test('static archive pages and post URLs are linked, 404 assets use the site base', () => {
  const events = Array.from({length: 65}, (_, index) => event(index + 1));
  const files = new Map(siteFiles(events, {siteUrl: 'https://user.github.io/tonegawa/'}));
  assert.ok(files.has('archive/2/index.html'));
  assert.ok(files.has('archive/3/index.html'));
  assert.match(files.get('index.html'), /rel="next" href="\.\/archive\/2\/"/);
  assert.match(files.get('archive/2/index.html'), /rel="prev" href="\.\.\/\.\.\/"/);
  assert.match(files.get('404.html'), /src="\/tonegawa\/js\/app\.js"/);
  assert.match(files.get('404.html'), /data-page="404" data-base="\/tonegawa\/"/);
  assert.match(files.get('404.html'), /name="robots" content="noindex,follow"/);
  assert.ok(!files.get('sitemap.xml').includes('404.html'));
  assert.equal((files.get('sitemap.xml').match(/<url>/g) ?? []).length, 68);
});

test('unset deployment URL and offline preview never emit fake canonical/indexing', () => {
  const files = new Map(siteFiles([event(1)], {noindex: true}));
  assert.ok(!files.get('index.html').includes('rel="canonical"'));
  assert.ok(!files.get('index.html').includes('example.com'));
  assert.match(files.get('index.html'), /noindex,follow/);
  assert.match(files.get('robots.txt'), /Disallow: \//);
  assert.ok(!files.get('sitemap.xml').includes('<loc>'));
});

test('single sitemap rejects more than 50000 actual URLs, including archive pages', () => {
  const items = Array(50000).fill(event(1));
  assert.throws(() => renderSitemap('https://example.org/', items, [[]]), /50,?000/);
  assert.doesNotThrow(() => renderSitemap('', items, [[]]), 'noindex preview does not list URLs');
});

test('RSS/XML text remains XML-safe without invalid control or lone surrogate characters', () => {
  const item = event(1, 1700000000, '<hello> & test\u0000\u000b\ud800\n😀');
  const rss = renderRSS('https://example.org/', [item]);
  assert.ok(!/[\u0000\u000b\ud800]/u.test(rss));
  assert.match(rss, /&lt;hello&gt; &amp; test/);
  assert.match(rss, /😀/);
  assert.equal(xml('a\t\nb'), 'a\t\nb');
});

test('metadata excerpts preserve whitespace and whole Unicode characters at the cutoff', () => {
  const reference = (text, length) => [...String(text).replace(/\s+/g, ' ').trim()].slice(0, length).join('');
  const texts = ['', ' \n\t ', '  日本語\t😀\n本文  ', '😀😀😀', '\u00a0先頭\u3000末尾\u2028',
    'a' + ' '.repeat(20000), '冒頭 ' + '長い本文 😀 '.repeat(25000)];
  for (const text of texts) for (const length of [0, 1, 2, 3, 4, 64, 140]) {
    assert.equal(excerpt(text, length), reference(text, length));
  }
});

test('large timeline pages split by payload size and preserve all posts', () => {
  const events = Array.from({length: 10}, (_, index) => event(index + 1, 1700000000 - index, 'x'.repeat(120000)));
  const pages = paginatePosts(events, 30);
  assert.equal(pages.length, 4);
  assert.deepEqual(pages.flat(), events);
});

test('CLI parsing never mixes offline and signed imports or accepts unknown options', () => {
  assert.deepEqual(parseArguments(['--offline']), {offline: true, events: null, siteUrl: undefined, help: false});
  assert.throws(() => parseArguments(['--offline', '--events', 'a.json']));
  assert.throws(() => parseArguments(['--site-url']));
  assert.throws(() => parseArguments(['--skip-verification']));
  assert.ok(!safeJSON('</script>').includes('</script>'));
});

test('site output is replaced completely on success and retained after a later rendering failure', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'tonegawa-build-test-'));
  const output = path.join(root, 'dist');
  try {
    await fs.mkdir(path.join(root, 'assets'));
    await fs.mkdir(path.join(root, 'js'));
    await fs.writeFile(path.join(root, 'assets', 'style.css'), 'body { margin: 0; }');
    await fs.writeFile(path.join(root, 'js', 'app.js'), 'export {};');
    await fs.writeFile(path.join(root, 'LICENSE'), 'test fixture');
    const options = {siteUrl: 'https://example.org/tonegawa/', pageSize: 1};
    await writeSite([event(1)], options, {root, output});
    const previous = await fs.readFile(path.join(output, 'index.html'), 'utf8');
    await fs.writeFile(path.join(output, 'stale.txt'), 'keep on failure');
    const invalid = Array.from({length: 40}, (_, index) => event(index + 10));
    invalid[25] = {...invalid[25], id: 'invalid'};
    await assert.rejects(writeSite(invalid, options, {root, output}), /Invalid post/);
    assert.equal(await fs.readFile(path.join(output, 'index.html'), 'utf8'), previous);
    assert.equal(await fs.readFile(path.join(output, 'stale.txt'), 'utf8'), 'keep on failure');
    assert.deepEqual((await fs.readdir(root)).filter(name => name.startsWith('.tonegawa-')), []);
    await writeSite([event(2)], options, {root, output});
    await assert.rejects(fs.access(path.join(output, 'stale.txt')), {code: 'ENOENT'});
    await assert.rejects(fs.access(path.join(output, 'posts', event(1).id)), {code: 'ENOENT'});
    assert.match(await fs.readFile(path.join(output, 'index.html'), 'utf8'), /投稿 2/);
    assert.equal(await fs.readFile(path.join(output, 'assets', 'style.css'), 'utf8'), 'body { margin: 0; }');
    assert.deepEqual((await fs.readdir(root)).filter(name => name.startsWith('.tonegawa-')), []);
  } finally { await fs.rm(root, {recursive: true, force: true}); }
});

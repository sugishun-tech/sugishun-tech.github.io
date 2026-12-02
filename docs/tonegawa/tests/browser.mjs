/**
 * Optional real-Chromium integration checks. No public relay/network is used.
 * Install Playwright and Chromium separately, then: node tests/browser.mjs
 * Set TONEGAWA_BROWSER_EXECUTABLE to an existing Chromium binary if needed.
 * Relay transport and external media responses are replaced by fixture data.
 * The real app, date parser, pager, embed lifecycle, DOM rendering, styles,
 * GET navigation and build are used.
 * Signature/WebSocket behavior is covered by relay.test.js, not this mock.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { writeSite } from '../scripts/build.mjs';
import { AUTHOR } from '../js/core/config.js';
import { parseDate } from '../js/feed/date.js';

const root = fileURLToPath(new URL('..', import.meta.url));
const require = createRequire(import.meta.url);
let chromium;
try {
  ({chromium} = require('playwright'));
} catch (error) {
  if (!process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES) throw new Error('Playwright is required for optional browser checks. Install it separately.', {cause: error});
  ({chromium} = require(path.join(process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES, 'playwright')));
}

const day = parseDate('20260102');
const note = (id, time, content = `fixture post ${id}`) => ({id: id.toString(16).padStart(64, '0'),
  pubkey: AUTHOR, kind: 1, created_at: time, tags: [], content, sig: '0'.repeat(128)});
const inside = [note(1, day.until), ...Array.from({length: 65}, (_, index) => note(index + 2, day.until - (index + 1) * 1100)),
  note(67, day.since)];
const fixture = [note(1001, day.until + 1), ...inside, note(1002, day.since - 1)];
const mockRelay = (data = fixture) => `
const {matchesFilter, sortEvents} = await import(new URL('../core/utils.js', import.meta.url));
const events = ${JSON.stringify(data)};
window.fixtureQueries = [];
export class RelayReader {
  constructor() { this.closed = false; }
  async query(filters) {
    window.fixtureQueries.push(structuredClone(filters));
    await new Promise(resolve => setTimeout(resolve, 35));
    const sources = [], rows = [];
    for (const filter of filters) {
      const matched = sortEvents(events.filter(event => matchesFilter(event, filter))).slice(0, filter.limit);
      rows.push(...matched);
      sources.push({filter, count: matched.length, exhausted: matched.length < filter.limit,
        oldest: matched.length ? {id: matched.at(-1).id, created_at: matched.at(-1).created_at} : null});
    }
    return {events: sortEvents(rows), sources, complete: true, errors: [], ignored: []};
  }
  async queryRaw(filters) { return (await this.query(filters)).events; }
  close() { this.closed = true; }
  dispose() { this.close(); }
}
`;

const mediaFixture = [
  note(2001, day.until, 'Xの幅\nhttps://x.com/example/status/20'),
  note(2002, day.until - 1, 'YouTubeの幅\nhttps://www.youtube.com/watch?v=M7lc1UVf-VE'),
  note(2003, day.until - 2, '横長画像\nhttps://media.example/landscape.png'),
  note(2004, day.until - 3, '縦長画像\nhttps://media.example/portrait.png'),
  note(2005, day.until - 4, '折り返し ' + 'W'.repeat(1200)),
];
// Provider responses are deterministic fixtures, not a claim that live X or
// YouTube playback works. The original iframe lifecycle and CSS run unchanged.
const xFixture = `<!doctype html><meta charset="utf-8"><style>body{margin:0}article{box-sizing:border-box;max-width:550px;width:100%;border:1px solid #ccc;padding:16px}</style><article>X fixture</article><script>
parent.postMessage({'twttr.embed':{jsonrpc:'2.0',method:'twttr.private.rendered',params:[]}}, '*');
parent.postMessage({'twttr.embed':{jsonrpc:'2.0',method:'twttr.private.resize',params:[{height:300}]}}, '*');
</script>`;
const youtubeFixture = `<!doctype html><meta charset="utf-8"><style>body{margin:0;background:#ddd}</style>YouTube fixture<script>
parent.postMessage({event:'onReady'}, '*');
</script>`;

const types = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json'};
// writeSite installs output with an atomic rename, so keep temporary output
// on the project's filesystem instead of assuming /tmp shares its device.
const temp = await fs.mkdtemp(path.join(root, '.tonegawa-browser-'));
const offline = path.join(temp, 'offline');
let browser, server;
try {
  // Use the actual offline build writer with an empty, noindex snapshot. It
  // emits initial-events=[]; no synthetic signature is presented as verified.
  await writeSite([], {siteUrl: '', noindex: true, mode: 'offline'}, {root, output: offline});
  server = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://127.0.0.1');
      const mode = url.pathname.startsWith('/source/') ? 'source' : url.pathname.startsWith('/built/') ? 'built' : null;
      if (!mode) { res.writeHead(404).end(); return; }
      const base = mode === 'source' ? root : offline;
      let relative = decodeURIComponent(url.pathname.slice(mode === 'source' ? '/source/'.length : '/built/'.length));
      if (!relative || relative.endsWith('/')) relative += 'index.html';
      const filename = path.resolve(base, relative);
      if (!filename.startsWith(path.resolve(base) + path.sep)) { res.writeHead(403).end(); return; }
      const body = await fs.readFile(filename);
      res.writeHead(200, {'Content-Type': types[path.extname(filename)] ?? 'application/octet-stream', 'Cache-Control': 'no-store'}).end(body);
    } catch (error) {
      res.writeHead(error.code === 'ENOENT' ? 404 : 500).end();
    }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${server.address().port}`;
  const executablePath = process.env.TONEGAWA_BROWSER_EXECUTABLE || chromium.executablePath();
  await fs.access(executablePath).catch(error => {
    throw new Error(`Chromium was not found: ${executablePath}. Install it or set TONEGAWA_BROWSER_EXECUTABLE. No browser checks ran.`, {cause: error});
  });
  browser = await chromium.launch({headless: true, executablePath, args: ['--no-sandbox']});
  let cases = 0;

  for (const mode of ['source', 'built']) {
    const context = await browser.newContext({viewport: {width: 1280, height: 900}, timezoneId: 'UTC'});
    const errors = [], external = [];
    let relayEvents = fixture;
    const page = await context.newPage();
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await context.route('**/*', async route => {
      const url = new URL(route.request().url());
      if (url.origin !== origin) {
        if (relayEvents === mediaFixture) {
          if (url.origin === 'https://platform.twitter.com') {
            await route.fulfill({status: 200, contentType: 'text/html', body: xFixture}); return;
          }
          if (url.origin === 'https://www.youtube-nocookie.com') {
            await route.fulfill({status: 200, contentType: 'text/html', body: youtubeFixture}); return;
          }
          if (url.origin === 'https://media.example') {
            const height = url.pathname === '/portrait.png' ? 3600 : 630;
            await route.fulfill({status: 200, contentType: 'image/svg+xml',
              body: `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="${height}"><rect width="100%" height="100%" fill="#ddd"/></svg>`}); return;
          }
        }
        external.push(url.href); await route.abort(); return;
      }
      if (url.pathname.endsWith('/js/network/relay.js')) {
        await route.fulfill({status: 200, contentType: 'text/javascript', body: mockRelay(relayEvents)});
      } else await route.continue();
    });
    const base = `${origin}/${mode === 'source' ? 'source' : 'built'}/`;
    const rows = () => page.locator('#timeline > .post');
    const buttons = () => page.locator('.feed-toolbar [data-direction]:visible');
    const countQueries = () => page.evaluate(() => window.fixtureQueries.length);
    const settle = async () => {
      await page.waitForFunction(() => Array.isArray(window.fixtureQueries));
      await page.waitForFunction(() => document.querySelector('.feed-toolbar').getAttribute('aria-busy') !== 'true');
    };
    const open = async query => { await page.goto(base + query); await settle(); };
    const noOverflow = async () => assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    const rowIds = () => rows().evaluateAll(nodes => nodes.map(node => node.dataset.eventId));

    await open('?date=20260102');
    assert.equal(await page.locator('#feed-date').inputValue(), '20260102');
    assert.deepEqual(await buttons().allTextContents(), ['下']);
    assert.equal(await rows().count(), 30);
    assert.deepEqual(await rowIds(), inside.slice(0, 30).map(event => event.id));
    assert.match(await page.title(), /2026\/01\/02/);
    assert.equal(await page.locator('meta[name="robots"]').getAttribute('content'), 'noindex,follow');
    assert.equal(await countQueries(), 1);
    assert.deepEqual((await page.evaluate(() => window.fixtureQueries))[0][0], {
      authors: [AUTHOR], kinds: [1], since: day.since, until: day.until, limit: 30,
    });
    await noOverflow();
    cases++;

    // Repeated click dispatch and a viewport move during the in-flight request
    // must still start after the oldest loaded row, never the visible row.
    await page.evaluate(() => {
      window.scrollTo(0, 0);
      const down = document.querySelector('[data-direction="older"]');
      down.click(); down.click(); down.click();
      window.scrollTo(0, 1200);
    });
    await settle();
    assert.equal(await countQueries(), 2);
    assert.equal(await rows().count(), 60);
    assert.deepEqual(await rowIds(), inside.slice(0, 60).map(event => event.id));
    assert.equal((await page.evaluate(() => window.fixtureQueries))[1][0].until, inside[29].created_at);
    cases++;

    await page.evaluate(() => { window.scrollTo(0, 0); document.querySelector('[data-direction="older"]').click(); });
    await settle();
    assert.equal(await rows().count(), 67);
    assert.deepEqual(await rowIds(), inside.map(event => event.id));
    assert.equal(await page.locator('[data-direction="older"]').isDisabled(), true);
    assert.match(await page.locator('#feed-status').textContent(), /ここまで（67件）/);
    const finishedQueries = await countQueries();
    await page.evaluate(() => document.querySelector('[data-direction="older"]').click());
    assert.equal(await countQueries(), finishedQueries);
    const queries = await page.evaluate(() => window.fixtureQueries.flat());
    assert.ok(queries.every(filter => filter.since === day.since && filter.until <= day.until && filter.until >= day.since));
    cases++;

    await page.setViewportSize({width: 320, height: 740});
    await noOverflow();
    await open('?date=20260102');
    assert.equal(await rows().count(), 30);
    assert.deepEqual(await buttons().allTextContents(), ['下']);
    await noOverflow();
    cases++;

    for (const query of ['', '?date=']) {
      await open(query);
      assert.equal(await page.locator('#feed-date').inputValue(), '');
      assert.deepEqual(await buttons().allTextContents(), ['下', '上', '最新']);
      assert.equal(await countQueries(), 0, 'unfiltered feeds remain manual');
      await page.locator('[data-direction="latest"]').click();
      await settle();
      assert.equal(await rows().count(), 30);
      assert.equal((await rowIds())[0], fixture[0].id, 'unfiltered latest includes the next day');
      assert.equal((await page.evaluate(() => window.fixtureQueries))[0][0].since, undefined);
      await noOverflow();
      cases++;
    }

    for (const query of ['?date=20260230', '?date=2026012', '?date=20260102&date=20260103']) {
      await open(query);
      assert.equal(await rows().count(), 0);
      assert.equal(await countQueries(), 0);
      assert.equal(await page.locator('#feed-date').getAttribute('aria-invalid'), 'true');
      assert.deepEqual(await buttons().allTextContents(), ['下']);
      assert.equal(await page.locator('[data-direction="older"]').isDisabled(), true);
      assert.ok((await page.locator('#feed-status').textContent()).length > 0);
      await noOverflow();
      cases++;
    }

    await open('');
    await page.locator('#feed-date').fill('20260230');
    await page.locator('#date-form button').click();
    assert.equal(new URL(page.url()).search, '');
    assert.equal(await page.locator('#feed-date').getAttribute('aria-invalid'), 'true');
    assert.equal(await countQueries(), 0);
    await page.locator('#feed-date').fill('20260102');
    await Promise.all([page.waitForURL(url => url.searchParams.get('date') === '20260102'), page.locator('#date-form button').click()]);
    await settle();
    assert.equal(await rows().count(), 30);
    assert.deepEqual(await buttons().allTextContents(), ['下']);
    await page.locator('#feed-date').fill('');
    await Promise.all([page.waitForURL(url => url.search === '?date='), page.locator('#date-form button').click()]);
    await settle();
    assert.equal(await page.locator('#feed-date').inputValue(), '');
    assert.deepEqual(await buttons().allTextContents(), ['下', '上', '最新']);
    assert.equal(await countQueries(), 0);
    cases++;

    await page.goBack();
    await settle();
    assert.equal(new URL(page.url()).search, '?date=20260102');
    assert.equal(await page.locator('#feed-date').inputValue(), '20260102');
    assert.deepEqual(await buttons().allTextContents(), ['下']);
    assert.equal(await rows().count(), 30);
    await page.goForward();
    await settle();
    assert.equal(new URL(page.url()).search, '?date=');
    assert.equal(await page.locator('#feed-date').inputValue(), '');
    assert.deepEqual(await buttons().allTextContents(), ['下', '上', '最新']);
    cases++;

    for (const query of ['?date=20260104', '?date=99991231', '?date=00010101']) {
      await open(query);
      assert.equal(await rows().count(), 0);
      assert.equal(await page.locator('[data-direction="older"]').isDisabled(), true);
      assert.match(await page.locator('#feed-status').textContent(), /投稿はない/);
      if (query !== '?date=20260104') assert.equal(await countQueries(), 0);
      cases++;
    }

    relayEvents = mediaFixture;
    for (const width of [1280, 768, 550, 520, 375, 320]) {
      await page.setViewportSize({width, height: 900});
      await open('');
      await page.locator('[data-direction="latest"]').click();
      await settle();
      assert.equal(await rows().count(), mediaFixture.length);
      for (const card of await page.locator('.content-embed').all()) {
        await card.scrollIntoViewIfNeeded();
        await page.waitForFunction(element => element.dataset.state === 'ready', await card.elementHandle());
      }
      const measurements = await page.evaluate(() => {
        const rect = node => { const r = node.getBoundingClientRect(); return {x: r.x, width: r.width, height: r.height}; };
        return {
          columns: ['.site-header', 'main', '.site-footer'].map(selector => {
            const node = document.querySelector(selector), style = getComputedStyle(node);
            return {x: rect(node).x + parseFloat(style.paddingLeft),
              width: rect(node).width - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight)};
          }),
          cards: [...document.querySelectorAll('.content-embed')].map(node => rect(node)),
          frames: [...document.querySelectorAll('.external-player')].map(node => rect(node)),
          video: rect(document.querySelector('.youtube-player')),
          images: [...document.querySelectorAll('.post-image')].map(node => ({...rect(node),
            naturalWidth: node.naturalWidth, naturalHeight: node.naturalHeight})),
        };
      });
      const expected = Math.min(550, width - (width <= 520 ? 32 : 48));
      const close = (actual, wanted) => assert.ok(Math.abs(actual - wanted) < 1, `${width}px viewport: ${actual} vs ${wanted}`);
      for (const column of measurements.columns) {
        close(column.width, expected);
        close(column.x, measurements.columns[0].x);
      }
      assert.equal(measurements.cards.length, 4);
      for (const card of measurements.cards) {
        close(card.width, expected);
        close(card.x, measurements.columns[0].x);
      }
      assert.equal(measurements.frames.length, 2);
      for (const frame of measurements.frames) close(frame.width, expected - 2);
      close(measurements.video.height, measurements.video.width * 9 / 16);
      for (const image of measurements.images) {
        assert.ok(image.width <= expected - 2 && image.height <= (width <= 520 ? 520 : 680));
        close(image.height, image.width * image.naturalHeight / image.naturalWidth);
      }
      await noOverflow();
      cases++;
    }
    assert.deepEqual(errors, [], `${mode}: browser console/page errors`);
    assert.deepEqual(external, [], `${mode}: external network attempts`);
    await context.close();
    console.log(`${mode}: browser checks passed`);
  }
  console.log(`${cases} browser integration scenarios passed in Chromium ${browser.version()}. Relay transport is mocked.`);
} finally {
  await browser?.close();
  if (server) await new Promise(resolve => server.close(resolve));
  await fs.rm(temp, {recursive: true, force: true});
}

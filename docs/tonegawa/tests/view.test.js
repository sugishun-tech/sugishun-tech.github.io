import test from 'node:test';
import assert from 'node:assert/strict';
import { FeedView } from '../js/feed/view.js';
import { EventPager } from '../js/feed/pagination.js';
import { AUTHOR } from '../js/core/config.js';
import { matchesFilter, sortEvents } from '../js/core/utils.js';
import { renderPostHTML, postPath } from '../js/ui/render.js';

const event = (n, time) => ({id: n.toString(16).padStart(64, '0'), pubkey: AUTHOR, kind: 1, created_at: time, tags: [], content: `投稿 ${n}`});
function setup(t, data, anchor, {query} = {}) {
  const calls = [], positions = [], renders = [], scrolls = [];
  const old = Object.getOwnPropertyDescriptor(globalThis, 'window');
  Object.defineProperty(globalThis, 'window', {configurable: true, value: {scrollY: 400, scrollTo: value => scrolls.push(value)}});
  t.after(() => old ? Object.defineProperty(globalThis, 'window', old) : delete globalThis.window);
  const feed = Object.create(FeedView.prototype);
  Object.assign(feed, {dead: false, operation: null, readCursors: {}, buttons: {older: {}, newer: {}, latest: {}},
    toolbar: {setAttribute() {}, removeAttribute() {}}, status: {textContent: ''},
    start: {getBoundingClientRect: () => ({top: -400})}, screen: anchor,
    position: anchor ? {id: anchor.id, top: 120} : null});
  const result = filters => ({events: sortEvents(filters.flatMap(filter => sortEvents(data.filter(entry => matchesFilter(entry, filter))).slice(0, filter.limit))), complete: true, errors: []});
  feed.pager = new EventPager(async filters => {calls.push(filters); return query ? query(filters, result) : result(filters);}, [{authors: [AUTHOR], kinds: [1]}]);
  const load = feed.pager.load.bind(feed.pager);
  feed.pager.load = (direction, at) => load(direction, at, 2000);
  if (anchor) feed.pager.events.set(anchor.id, anchor);
  feed.current = () => feed.screen;
  feed.scrollAnchor = () => feed.position;
  feed.restorePosition = position => positions.push(position);
  feed.render = options => renders.push(options);
  return {feed, calls, positions, renders, scrolls};
}

test('repeated 上 continues beyond the previous boundary while keeping the viewport fixed', async t => {
  const anchor = event(1, 1000), data = [anchor, ...Array.from({length: 200}, (_, i) => event(i + 2, 1001 + i))];
  const {feed, calls} = setup(t, data, anchor);
  await feed.read('newer');
  const boundary = feed.readCursors.newer.cursor, first = calls.length;
  assert.deepEqual(Object.keys(boundary).sort(), ['created_at', 'id']);
  await feed.read('newer');
  assert.equal(calls[first][0].since, boundary.created_at);
  assert.ok(feed.readCursors.newer.cursor.created_at > boundary.created_at);
  assert.equal(feed.screen, anchor);
});

test('repeated 下 advances, and a moved viewport starts at its actual edge', async t => {
  const anchor = event(1, 1000), data = [anchor, ...Array.from({length: 100}, (_, i) => event(i + 2, 999 - i))];
  const {feed, calls} = setup(t, data, anchor);
  await feed.read('older');
  let first = calls.length;
  assert.equal(feed.readCursors.older.cursor.created_at, 970);
  await feed.read('older');
  assert.equal(calls[first][0].until, 970);
  assert.equal(feed.readCursors.older.cursor.created_at, 940);
  first = calls.length;
  feed.screen = data[10];
  feed.position = {id: data[10].id, top: 120};
  await feed.read('older');
  assert.equal(calls[first][0].until, data[10].created_at);
});

test('scrolling while a request is pending restores commit-time position', async t => {
  const anchor = event(1, 1000), data = [anchor, ...Array.from({length: 100}, (_, i) => event(i + 2, 999 - i))];
  let release;
  const {feed, positions} = setup(t, data, anchor, {query: (filters, result) => new Promise(resolve => {release = () => resolve(result(filters));})});
  const operation = feed.read('older');
  feed.screen = data[20];
  feed.position = {id: data[20].id, top: 77};
  release();
  await operation;
  assert.deepEqual(positions.at(-1), {id: data[20].id, top: 77});
  assert.equal(feed.readCursors.older, undefined);
});

test('failed 最新 preserves rows, viewport and continuation; success resets', async t => {
  const anchor = event(1, 1000);
  const {feed, scrolls, renders} = setup(t, [anchor], anchor, {query: async () => ({events: [], complete: false, errors: [{reason: 'offline'}]})});
  feed.readCursors.newer = {screen: anchor.id, cursor: {id: anchor.id, created_at: 1000}};
  await feed.read('latest');
  assert.deepEqual(scrolls, []);
  assert.equal(feed.pager.events.get(anchor.id), anchor);
  assert.ok(feed.readCursors.newer);
  assert.equal(renders.at(-1).reset, false);
  feed.pager.query = async () => ({events: [event(2, 1500)], complete: true});
  await feed.read('latest');
  assert.deepEqual(feed.readCursors, {});
  assert.equal(renders.at(-1).reset, true);
  assert.equal(scrolls.length, 1);
});

test('rapid clicks share one read and errors do not leave controls disabled', async t => {
  const anchor = event(1, 1000);
  let release;
  const {feed, calls} = setup(t, [anchor], anchor, {query: () => new Promise((resolve, reject) => {release = () => reject(new Error('接続失敗'));})});
  const first = feed.read('latest');
  assert.equal(feed.read('older'), first);
  release();
  await first;
  assert.equal(calls.length, 1);
  assert.ok(Object.values(feed.buttons).every(node => !node.disabled));
  assert.equal(feed.pager.events.get(anchor.id), anchor);
  assert.match(feed.status.textContent, /表示中の投稿と読み込み位置は保持/);
});

test('cards contain only dates, body and embeds, with escaped text and real permalinks', () => {
  const sample = {...event(1, 1796018254), content: '<script>evil()</script> & "hello"'};
  const html = renderPostHTML(sample, {basePath: '/tonegawa/'});
  assert.match(html, /href="\/tonegawa\/posts\/[0-9a-f]{64}\//);
  assert.match(html, /&lt;script&gt;evil\(\)&lt;\/script&gt;/);
  assert.doesNotMatch(html, /<script|avatar|profile|data-pubkey|identity|post-actions|follow|like/i);
  assert.match(html, /datetime="2026-11-30T/);
  assert.equal(postPath(sample, '../../'), `../../posts/${sample.id}/`);
  assert.throws(() => postPath('../../escape'));
  assert.throws(() => renderPostHTML({...sample, created_at: Number.MAX_SAFE_INTEGER}), /timestamp/);
});

test('dated Down always advances from the oldest loaded row, regardless of viewport', async t => {
  const anchor = event(1, 1000), data = [anchor, ...Array.from({length: 80}, (_, i) => event(i + 2, 999 - i))];
  const {feed, calls} = setup(t, data, anchor);
  feed.day = {since: 900, until: 1000, label: '指定日'};
  Object.assign(feed.pager.baseFilters[0], {since: 900, until: 1000});
  for (const item of data.slice(0, 30)) feed.pager.events.set(item.id, item);
  await feed.read('older');
  assert.equal(calls[0][0].until, 971);
  assert.equal(calls[0][0].since, 900);
  assert.equal(feed.pager.events.size, 60);
  feed.screen = data[5];
  await feed.read('older');
  assert.equal(calls[1][0].until, 941);
  assert.equal(feed.pager.events.size, 81);
  assert.equal(feed.pager.exhausted, true);
  assert.equal(feed.buttons.older.disabled, true);
  const count = calls.length;
  await feed.read('older');
  assert.equal(calls.length, count);
});

test('dated views reject hidden 上/最新 actions without a query', async t => {
  const {feed, calls} = setup(t, [event(1, 1000)], null);
  feed.day = {since: 900, until: 1000, label: '指定日'};
  await feed.read('newer');
  await feed.read('latest');
  assert.equal(calls.length, 0);
});

test('an empty date stops Down, while a failed date remains retryable', async t => {
  const {feed, calls} = setup(t, [], null, {query: async () => ({events: [], complete: false, errors: [{reason: 'offline'}]})});
  feed.day = {since: 900, until: 1000, label: '指定日'};
  Object.assign(feed.pager.baseFilters[0], {since: 900, until: 1000});
  await feed.read('older');
  assert.equal(feed.buttons.older.disabled, false);
  assert.equal(feed.pager.exhausted, false);
  feed.pager.query = async () => {calls.push([]); return {events: [], complete: true};};
  await feed.read('older');
  assert.equal(feed.buttons.older.disabled, true);
  assert.match(feed.status.textContent, /指定日の投稿はない/);
  assert.equal(calls.length, 2);
});

function geometryFeed(layout, viewport = {top: 73, bottom: 810}) {
  let measurements = 0;
  const feed = Object.create(FeedView.prototype);
  feed.viewport = () => viewport;
  const events = layout.map((_, index) => event(index + 1, 10000 - index));
  feed.pager = {events: new Map(events.map(item => [item.id, item]))};
  feed.rows = layout.map((_, index) => ({dataset: {eventId: events[index].id}, getBoundingClientRect: () => {
    measurements++;
    return layout[index];
  }}));
  return {feed, events, measurements: () => measurements};
}

test('viewport edges match the full scan across variable heights, gaps and outside positions', () => {
  let seed = 71821;
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2 ** 32);
  for (let iteration = 0; iteration < 300; iteration++) {
    let y = -Math.floor(random() * 50000);
    const layout = Array.from({length: 250}, () => {
      const top = y, bottom = top + 20 + Math.floor(random() * 800);
      y = bottom + Math.floor(random() * 200);
      return {top, bottom};
    });
    const viewport = {top: 73, bottom: 150 + Math.floor(random() * 1000)};
    const {feed, events} = geometryFeed(layout, viewport);
    const visible = layout.map((rect, index) => ({...rect, index}))
      .filter(rect => rect.bottom > viewport.top + 1 && rect.top < viewport.bottom - 1);
    const nearest = layout.reduce((best, rect, index) =>
      Math.abs(rect.top - viewport.top) < Math.abs(layout[best].top - viewport.top) ? index : best, 0);
    assert.equal(feed.current('newer'), events[visible[0]?.index ?? nearest]);
    assert.equal(feed.current('older'), events[visible.at(-1)?.index ?? nearest]);
    const first = layout.findIndex(rect => rect.bottom > viewport.top + 1);
    assert.deepEqual(feed.scrollAnchor(), first < 0 ? null : {id: events[first].id, top: layout[first].top});
  }
});

test('large timelines measure logarithmically and use fresh geometry after media resizes', () => {
  const layout = Array.from({length: 10000}, (_, index) => ({top: index * 100 - 500000, bottom: index * 100 - 499900}));
  const {feed, events, measurements} = geometryFeed(layout);
  assert.equal(feed.current('newer'), events[5000]);
  assert.equal(feed.current('older'), events[5008]);
  assert.deepEqual(feed.scrollAnchor(), {id: events[5000].id, top: 0});
  assert.ok(measurements() < 80, `only viewport edges need measurement, got ${measurements()}`);
  // An image above the viewport grows: cached old rectangles would be wrong.
  for (const rect of layout) { rect.top += 300; rect.bottom += 300; }
  assert.equal(feed.current('newer'), events[4997]);
  assert.deepEqual(feed.scrollAnchor(), {id: events[4997].id, top: 0});
});

test('viewport selection preserves boundary equality and nearest-row ties', () => {
  const {feed, events} = geometryFeed([{top: -20, bottom: 74}, {top: 166, bottom: 210}], {top: 73, bottom: 167});
  assert.equal(feed.current('older'), events[0], 'neither row crosses the strict visibility boundary; equal distance prefers the first');
  assert.equal(feed.current('newer'), events[0]);
  assert.deepEqual(feed.scrollAnchor(), {id: events[1].id, top: 166});
});

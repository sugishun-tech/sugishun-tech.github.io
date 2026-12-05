import test from 'node:test';
import assert from 'node:assert/strict';
import { readPage } from '../js/network/page.js';
import { EventPager } from '../js/feed/pagination.js';
import { AUTHOR } from '../js/core/config.js';
import { matchesFilter, sortEvents } from '../js/core/utils.js';

const note = (id, time) => ({ id: id.toString(16).padStart(64, '0'), kind: 1,
  pubkey: AUTHOR, created_at: time, content: String(id), tags: [] });
function cappedRelay(events, cap = 100) {
  const calls = [];
  const connection = { resultLimit: cap, queryRaw: async ([filter]) => {
    calls.push(filter);
    return sortEvents(events.filter(event => matchesFilter(event, filter))).slice(0, Math.min(cap, filter.limit));
  } };
  const pager = new EventPager(async ([filter]) => {
    const { events, source } = await readPage(connection, filter);
    return { events, complete: true, sources: [source] };
  }, [{ authors: [AUTHOR], kinds: [1] }]);
  return { connection, calls, pager };
}

test('A short result at the simulated 100-row relay cap never certifies same-second exhaustion', async () => {
  const all = Array.from({ length: 101 }, (_, index) => note(index + 1, 100));
  const { connection } = cappedRelay(all);
  const result = await readPage(connection, { authors: [AUTHOR], kinds: [1], until: 100, limit: 130 });
  assert.equal(result.events.length, 100);
  assert.equal(result.source.exhausted, false);
  assert.equal(result.source.blocked, true);
});

test('Down keeps its anchor when the 101st same-second post is hidden behind the relay cap', async () => {
  const all = Array.from({ length: 101 }, (_, index) => note(index + 1, 100));
  const { pager } = cappedRelay(all);
  await pager.load('latest', null, 100);
  for (let click = 0; click < 6; click++) await pager.older();
  assert.equal(pager.events.size, 100);
  assert.equal(pager.exhausted, false);
  assert.match(pager.warning, /同じ秒|件数制限/);
  assert.equal(pager.downSearch.anchor, all[99].id);
});

test('Up does not jump past a missing same-second nearest neighbor at the cap', async () => {
  const all = Array.from({ length: 160 }, (_, index) => note(index + 1, 100));
  const anchor = all[150], { pager } = cappedRelay(all);
  pager.events.set(anchor.id, anchor);
  assert.deepEqual(await pager.load('newer', anchor, 100), []);
  assert.equal(pager.events.size, 1);
  assert.match(pager.warning, /件数制限/);
  assert.equal(pager.search.blocked, true);
});

test('A cap can be crossed normally when each second is smaller than its result limit', async () => {
  const all = sortEvents(Array.from({ length: 240 }, (_, index) => note(index + 1, 100 - Math.floor(index / 20))));
  const { pager } = cappedRelay(all);
  await pager.load('latest', null, 100);
  for (let click = 0; click < 20 && !pager.exhausted; click++) await pager.older();
  assert.equal(pager.events.size, 240);
  assert.equal(pager.exhausted, true);
  assert.deepEqual(sortEvents([...pager.events.values()]).map(event => event.id), all.map(event => event.id));
});

test('A short-response probe never contributes an event below an unresolved same-second hole', async () => {
  const all = [...Array.from({ length: 130 }, (_, index) => note(index + 1, 100)), note(200, 99)];
  const { connection } = cappedRelay(all);
  const result = await readPage(connection, { authors: [AUTHOR], kinds: [1], until: 100, limit: 130 });
  assert.equal(result.source.blocked, true);
  assert.equal(result.source.exhausted, false);
  assert.equal(result.events.some(event => event.created_at === 99), false);
});

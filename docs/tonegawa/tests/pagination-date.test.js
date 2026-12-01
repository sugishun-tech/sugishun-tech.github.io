import test from 'node:test';
import assert from 'node:assert/strict';
import { EventPager } from '../js/feed/pagination.js';
import { readPage } from '../js/network/page.js';
import { AUTHOR } from '../js/core/config.js';
import { compareEvents, matchesFilter, sortEvents } from '../js/core/utils.js';

const note = (id, time) => ({id: id.toString(16).padStart(64, '0'), pubkey: AUTHOR,
  kind: 1, created_at: time, tags: [], content: `note ${id}`});

function boundedRelay(events, {since = 1000, until = 1099, cap = 100} = {}) {
  const calls = [];
  const connection = {resultLimit: cap, queryRaw: async ([filter]) => {
    calls.push(filter);
    return sortEvents(events.filter(event => matchesFilter(event, filter))).slice(0, Math.min(cap, filter.limit));
  }};
  const filters = [{authors: [AUTHOR], kinds: [1], since, until}];
  const pager = new EventPager(async filters => {
    const pages = await Promise.all(filters.map(filter => readPage(connection, filter)));
    return {events: sortEvents(pages.flatMap(page => page.events)), complete: true,
      sources: pages.map(page => page.source)};
  }, filters);
  return {pager, calls, filters, connection};
}

test('A selected day pages newest first and never requests or admits another day', async () => {
  const inside = sortEvents([...Array.from({length: 89}, (_, index) => note(index + 1, 1099 - index)),
    ...Array.from({length: 6}, (_, index) => note(100 + index, 1000))]);
  const {pager, calls, filters} = boundedRelay([note(200, 1100), note(201, 999), ...inside]);
  let page = await pager.load('older', null, 100000);
  const shown = [...page];
  for (let click = 0; click < 10 && !pager.exhausted; click++) {
    const anchor = sortEvents([...pager.events.values()]).at(-1);
    page = await pager.load('older', anchor, 100000);
    assert.ok(page.every(event => compareEvents(event, anchor) > 0));
    shown.push(...page);
  }
  assert.equal(pager.exhausted, true);
  assert.deepEqual(shown.map(event => event.id), inside.map(event => event.id));
  assert.equal(pager.warning, '');
  assert.ok(calls.every(filter => filter.since === 1000 && filter.until <= 1099 && filter.until >= 1000));
  assert.deepEqual(filters, [{authors: [AUTHOR], kinds: [1], since: 1000, until: 1099}], 'base filters stay immutable');
});

test('A short final page proves exhaustion immediately, without an extra click', async () => {
  const inside = Array.from({length: 35}, (_, index) => note(index + 1, 1099 - index));
  const {pager} = boundedRelay(inside);
  assert.equal((await pager.load('older', null, 2000)).length, 30);
  assert.equal(pager.exhausted, false);
  assert.equal((await pager.load('older', inside[29], 2000)).length, 5);
  assert.equal(pager.exhausted, true);
});

test('An empty date finishes after one request', async () => {
  const {pager, calls} = boundedRelay([note(1, 999), note(2, 1100)]);
  assert.deepEqual(await pager.load('older', null, 2000), []);
  assert.equal(pager.exhausted, true);
  assert.equal(calls.length, 1);
});

test('Future dates and pre-epoch dates are empty without any network request', async () => {
  for (const bounds of [{since: 1000, until: 1099}, {since: 0, until: -1}]) {
    const {pager, calls} = boundedRelay([], bounds);
    assert.deepEqual(await pager.load('older', null, 999), []);
    assert.equal(pager.complete, true);
    assert.equal(pager.exhausted, true);
    assert.equal(calls.length, 0);
  }
});

test('A short midnight result finishes in one query, without probing outside the day', async () => {
  const inside = [note(1, 1000), note(2, 1000), note(3, 1000)];
  const {pager, calls} = boundedRelay([note(4, 999), ...inside]);
  assert.deepEqual(await pager.load('older', null, 2000), inside);
  assert.equal(pager.exhausted, true);
  assert.equal(pager.warning, '');
  assert.equal(calls.length, 1);
});

test('Midnight same-second pages below the relay cap are all retrieved and finish', async () => {
  const inside = Array.from({length: 95}, (_, index) => note(index + 1, 1000));
  const {pager, calls} = boundedRelay([note(300, 999), ...inside]);
  await pager.load('older', null, 2000);
  for (let click = 0; click < 10 && !pager.exhausted; click++) await pager.older();
  assert.equal(pager.exhausted, true);
  assert.equal(pager.events.size, 95);
  assert.equal(pager.warning, '');
  assert.ok(calls.every(filter => filter.until >= 1000));
});

test('A capped midnight tail is neither skipped nor repeatedly fetched after no progress', async () => {
  const inside = Array.from({length: 101}, (_, index) => note(index + 1, 1000));
  const {pager, calls} = boundedRelay([note(300, 999), ...inside]);
  await pager.load('older', null, 2000);
  for (let click = 0; click < 10 && !pager.downSearch?.blocked; click++) await pager.older();
  assert.equal(pager.events.size, 100);
  assert.equal(pager.exhausted, false);
  assert.equal(pager.downSearch.blocked, true);
  assert.match(pager.warning, /件数制限/);
  const count = calls.length;
  for (let click = 0; click < 3; click++) await pager.older();
  assert.equal(calls.length, count, 'repeat clicks cannot repair a relay cap and need no duplicate request');
  assert.ok(calls.every(filter => filter.until >= 1000));
  await pager.load('latest', null, 2000);
  assert.ok(calls.length > count, 'an explicit fresh load resets the blocked cursor');
  assert.equal(pager.downSearch, null);
});

test('The selected end bound also limits upward time searches', async () => {
  const anchor = note(1, 1000), inside = note(2, 1099);
  const {pager, calls} = boundedRelay([anchor, inside, note(3, 1100)]);
  pager.events.set(anchor.id, anchor);
  assert.deepEqual(await pager.load('newer', anchor, 100000), [inside]);
  assert.ok(calls.every(filter => filter.since >= 1000 && filter.until <= 1099));
});

test('Range intersections are applied independently to each base filter', async () => {
  const calls = [];
  const pager = new EventPager(async filters => { calls.push(filters); return {complete: true, events: []}; }, [
    {kinds: [1], since: 100, until: 200}, {kinds: [1], since: 300, until: 400},
  ]);
  await pager.request({since: 150, until: 350}, 30);
  assert.deepEqual(calls[0], [
    {kinds: [1], since: 150, until: 200, limit: 30},
    {kinds: [1], since: 300, until: 350, limit: 30},
  ]);
  await pager.request({since: 201, until: 299}, 30);
  assert.equal(calls.length, 1);
  assert.equal(pager.complete, true);
});

test('Fifty bounded duplicate-time datasets finish without gaps under varying relay caps', async () => {
  for (let seed = 1; seed <= 50; seed++) {
    let state = seed;
    const random = () => { state = (Math.imul(state, 1664525) + 1013904223) >>> 0; return state / 2 ** 32; };
    const cap = [20, 50, 100][seed % 3];
    const inside = sortEvents(Array.from({length: 120 + Math.floor(random() * 150)}, (_, index) => note(index + 1, 1000 + Math.floor(random() * 100))));
    const {pager, calls} = boundedRelay([note(1000, 999), ...inside, note(1001, 1100)], {cap});
    await pager.load('older', null, 2000);
    for (let click = 0; click < 30 && !pager.exhausted && !pager.downSearch?.blocked; click++) await pager.older();
    assert.equal(pager.exhausted, true, `seed ${seed}: exhausted`);
    assert.deepEqual(sortEvents([...pager.events.values()]).map(event => event.id), inside.map(event => event.id), `seed ${seed}: complete`);
    assert.ok(calls.every(filter => filter.since === 1000 && filter.until <= 1099 && filter.until >= 1000), `seed ${seed}: bounds`);
  }
});

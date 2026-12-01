import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { parseDate, dateFromSearch } from '../js/feed/date.js';
import { renderDocument } from '../scripts/lib/templates.mjs';

test('YYYYMMDD selects both inclusive JST day boundaries', () => {
  const day = parseDate('20260102');
  assert.equal(day.value, '20260102');
  assert.equal(day.label, '2026/01/02');
  assert.equal(new Date(day.since * 1000).toISOString(), '2026-01-01T15:00:00.000Z');
  assert.equal(new Date(day.until * 1000).toISOString(), '2026-01-02T14:59:59.000Z');
  assert.equal(day.until - day.since + 1, 86400);
  assert.ok(Object.isFrozen(day));
});

test('year/month rollover and Gregorian leap days are validated without Date normalization', () => {
  for (const value of ['20000229', '20240229', '20261231', '20270101', '00990102', '01000102', '99991231']) {
    assert.equal(parseDate(value).value, value);
  }
  for (const value of ['00000101', '19000229', '21000229', '20260229', '20260230', '20260431', '20260001', '20261301', '20260100', '20260132']) {
    assert.throws(() => parseDate(value), /存在しない日付/);
  }
  assert.equal(parseDate('20270101').since, parseDate('20261231').until + 1);
});

test('malformed dates cannot turn into a different day or an unrestricted feed', () => {
  for (const value of ['2026-01-02', '2026/01/02', '2026012', '202601020', '+20260102', '2.0260102e7', '２０２６０１０２', '20260102x', '20260102\n20260103']) {
    assert.throws(() => parseDate(value), /8桁/);
  }
  assert.throws(() => parseDate(20260102), /8桁/);
  assert.equal(parseDate(' 20260102 ').value, '20260102');
});

test('missing, empty, and whitespace-only date query mean unrestricted mode', () => {
  for (const value of ['', '?', '?date=', '?other=20260102', '?date=+%20']) assert.equal(dateFromSearch(value), null);
  assert.equal(parseDate(), null);
});

test('GET query round-trips YYYYMMDD and rejects ambiguous or invalid input', () => {
  assert.equal(dateFromSearch('?date=20260102').value, '20260102');
  assert.equal(dateFromSearch('?x=1&date=20260102&y=2').value, '20260102');
  assert.throws(() => dateFromSearch('?date=20260102&date=20260103'), /1つだけ/);
  assert.throws(() => dateFromSearch('?date=&date=20260102'), /1つだけ/);
  assert.throws(() => dateFromSearch('?date=20260230'), /存在しない/);
  assert.throws(() => dateFromSearch('?date=%00'), /8桁/);
});

test('dates before Unix time stay empty and the first Unix day is clamped safely', () => {
  assert.ok(parseDate('19691231').until < 0);
  assert.equal(parseDate('00010101').since, 0);
  assert.equal(parseDate('19700101').since, 0);
  assert.equal(parseDate('19700101').until, 53999);
});

test('feed and archive pages use a same-origin GET form returning to the feed root', () => {
  const html = renderDocument({basePath: '../../', pageNumber: 2, pageCount: 3});
  assert.match(html, /id="date-form"[^>]+method="get" action="\.\.\/\.\.\/"/);
  assert.match(html, /id="feed-date" name="date" type="text" inputmode="numeric"/);
  assert.match(html, /pattern="\[0-9\]\{8\}" maxlength="8"/);
  assert.match(html, /form-action &#39;self&#39;/);
  assert.doesNotMatch(renderDocument({page: 'post'}), /id="date-form"/);
  assert.doesNotMatch(renderDocument({error: true}), /id="date-form"|date-gate\.js/);
  assert.ok(html.indexOf('js/feed/date-gate.js') < html.indexOf('js/app.js'));
});

test('the first-paint date gate suppresses unrelated static posts only for filtered or invalid queries', () => {
  const source = readFileSync(new URL('../js/feed/date-gate.js', import.meta.url), 'utf8');
  for (const [search, pending] of [
    ['', false], ['?date=', false], ['?date=+%20', false], ['?other=20260102', false],
    ['?date=20260102', true], ['?date=invalid', true], ['?date=&date=', true],
  ]) {
    const attributes = new Map();
    runInNewContext(source, {URLSearchParams, location: {search},
      document: {documentElement: {setAttribute: (key, value) => attributes.set(key, value)}}});
    assert.equal(attributes.has('data-date-pending'), pending, search);
  }
});

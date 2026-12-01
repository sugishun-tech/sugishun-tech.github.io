import test from 'node:test';
import assert from 'node:assert/strict';
import { compareEvents, sortEvents } from '../js/core/utils.js';

test('Event ordering retains the last duplicate, preserves input, and orders equal seconds by ID', () => {
  const old = { id: 'c', created_at: 10, content: 'old' };
  const replacement = { ...old, content: 'replacement' };
  const first = { id: 'a', created_at: 10 };
  const latest = { id: 'z', created_at: 11 };
  const source = [old, first, null, latest, replacement];
  const original = source.slice();
  const result = sortEvents(source);
  assert.deepEqual(result, [latest, first, replacement]);
  assert.deepEqual(source, original);
  assert.equal(result.at(-1), replacement);
  assert.equal(compareEvents(first, replacement) < 0, true);
});

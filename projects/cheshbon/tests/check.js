'use strict';
const fs = require('node:fs'),
  assert = require('node:assert/strict');
const G = require('../../../docs/cheshbon/assets/engine');
const raw = fs.readFileSync(__dirname + '/../../../docs/cheshbon/assets/words.js', 'utf8');
const words = JSON.parse(raw.slice(raw.indexOf('const WORDS=') + 12, raw.lastIndexOf(';')));
const D = G.dictionary(words);
assert.equal(D.byText.size, words.length);
assert.ok(words.length > 14000);
for (const [q, w, n] of [
  ['love', 'אהבה', 13],
  ['one', 'אחד', 13],
  ['worry', 'דאגה', 13],
  ['peace', 'שלום', 376],
  ['life', 'חיים', 68],
  ['truth', 'אמת', 441],
  ['wisdom', 'חכמה', 73],
  ['light', 'אור', 207],
  ['wine', 'יין', 70],
  ['secret', 'סוד', 70],
  ['heart', 'לב', 32],
  ['torah', 'תורה', 611],
  ['grace', 'חן', 58],
  ['chai', 'חי', 18],
  ['israel', 'ישראל', 541],
  ['God', 'אלהים', 86],
  ['jerusalem', 'ירושלים', 596],
]) {
  assert.equal(D.lookup(q)[0].row.word, w, q);
  assert.equal(G.sum(w), n);
}
assert.equal(G.sum('דאג'), 8);
assert.equal(G.sum('אַהֲבָה'), 13);
assert.equal(G.sum('שָׁל֣וֹם!'), 376);
assert.equal(G.sum('אָב־אֵם'), 44);
assert.equal(G.sum('ךםןףץ', 'gadol'), 3500);
assert.equal(G.sum('ךםןףץ'), 280);
assert.deepEqual(
  Object.keys(G.methods).map((m) => G.sum('שלום', m)),
  [376, 936, 52, 16, 112, 527],
);
assert.equal(G.sum('א', 'atbash'), 400);
assert.equal(G.sum('ש', 'milui'), 360);
assert.equal(G.stripPoints('שָׁל֣וֹם'), 'שלום');
assert.ok(D.lookup('light').some(({ row }) => row.word === 'קל'));
assert.equal(D.lookup('lovexxxnothere').length, 0);
for (const [w, z, s] of words) {
  assert.ok(G.letters(w).length);
  assert.ok(
    s.every((x) => x[2].trim() && (!x[5] || G.letters(w) === G.letters(x[5]))),
    w,
  );
  const row = D.byText.get(w);
  assert.ok(G.score(row) >= 0 && G.score(row) <= 100);
  assert.equal(G.score(row, [0, 0, 0]), 0);
}
for (const method of Object.keys(G.methods)) {
  const seen = new Set();
  for (const [w] of words) {
    const n = G.sum(w, method);
    if (seen.has(n)) continue;
    seen.add(n);
    for (const r of D.matches(n, method)) assert.equal(G.sum(r.word, method), n);
  }
  assert.equal(
    [...seen].reduce((a, n) => a + D.matches(n, method).length, 0),
    words.length,
  );
}
assert.equal(D.byText.get('אהבה').count, 40);
console.log(
  'Passed all six indexes:',
  words.length,
  'unique spellings,',
  D.matches(13).length,
  'matches for 13.',
);

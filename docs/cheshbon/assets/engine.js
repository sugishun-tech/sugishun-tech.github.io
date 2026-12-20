'use strict';
const Gem = (() => {
  const alphabet = 'אבגדהוזחטיכלמנסעפצקרשת',
    finals = 'ךםןףץ';
  const names =
    'Aleph Bet Gimel Dalet He Vav Zayin Chet Tet Yod Kaf Lamed Mem Nun Samekh Ayin Pe Tsadi Qof Resh Shin Tav'.split(
      ' ',
    );
  const expanded =
    'אלף בית גימל דלת הא ואו זין חית טית יוד כף למד מם נון סמך עין פא צדי קוף ריש שין תו'.split(' ');
  const methods = {
    standard: 'Standard',
    gadol: 'Large',
    ordinal: 'Ordinal',
    katan: 'Reduced',
    atbash: 'Atbash',
    milui: 'Milui',
  };
  const letters = (s) => s.normalize('NFKD').replace(/[^א-ת]/g, '');
  const stripPoints = (s) =>
    s
      .normalize('NFKD')
      .replace(/[\u0591-\u05BD\u05BF\u05C1-\u05C2\u05C4-\u05C5\u05C7]/g, '')
      .replace(/־/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  const latin = (s) =>
    s
      .normalize('NFKD')
      .toLowerCase()
      .replace(/[\u0300-\u036fʾʿ’']/g, '')
      .replace(/[^a-z0-9]+/g, ' ')
      .trim();
  const index = (c) => alphabet.indexOf('כמנפצ'[finals.indexOf(c)] || c);
  const standard = (i) => ((i % 9) + 1) * 10 ** Math.floor(i / 9);
  function value(c, method = 'standard') {
    const i = index(c);
    if (i < 0) return 0;
    switch (method) {
      case 'gadol':
        return finals.includes(c) ? 500 + 100 * finals.indexOf(c) : standard(i);
      case 'ordinal':
        return i + 1;
      case 'katan':
        return (i % 9) + 1;
      case 'atbash':
        return standard(21 - i);
      case 'milui':
        return sum(expanded[i]);
      default:
        return standard(i);
    }
  }
  function sum(word, method) {
    let n = 0;
    for (const c of letters(word)) n += value(c, method);
    return n;
  }
  const tables = Object.fromEntries(
    Object.keys(methods).map((m) => [
      m,
      Object.fromEntries([...(alphabet + finals)].map((c) => [c, value(c, m)])),
    ]),
  );
  const preferred = {
    messiah: 'משיח',
    'tree of life': 'עץ החיים',
    law: 'חוק',
    knowledge: 'ידע',
    strength: 'כוח',
    power: 'כוח',
    word: 'מילה',
    beginning: 'ראשית',
    john: 'יוחנן',
    mary: 'מרים',
    elizabeth: 'אלישבע',
    love: 'אהבה',
    peace: 'שלום',
    one: 'אחד',
    life: 'חיים',
    god: 'אלהים',
    wisdom: 'חכמה',
    light: 'אור',
    truth: 'אמת',
    hope: 'תקווה',
    human: 'אדם',
    joy: 'שמחה',
    heart: 'לב',
    good: 'טוב',
    earth: 'ארץ',
    faith: 'אמונה',
    soul: 'נשמה',
    heaven: 'שמים',
    king: 'מלך',
    jerusalem: 'ירושלים',
    israel: 'ישראל',
    torah: 'תורה',
    grace: 'חן',
    spirit: 'רוח',
    mercy: 'חסד',
    water: 'מים',
    justice: 'צדק',
    secret: 'סוד',
    wine: 'יין',
  };
  const defaults = [45, 35, 20];
  function score(row, weights = defaults) {
    const total = weights.reduce((a, b) => a + b, 0);
    return total
      ? Math.round((100 * row.factors.reduce((s, f, i) => s + f * weights[i], 0)) / total)
      : 0;
  }
  function dictionary(words) {
    const byText = new Map(),
      terms = new Map(),
      tokens = new Map(),
      buckets = new Map();
    function put(map, key, ref) {
      if (!key) return;
      if (!map.has(key)) map.set(key, []);
      map.get(key).push(ref);
    }
    for (const [word, z, senses] of words) {
      const bible = senses.filter((s) => s[3]?.startsWith('H'));
      const modern = senses.some((s) => !s[3]);
      const count = bible.reduce((n, s) => n + s[4], 0);
      const factors = [
        Math.min(1, z / 650),
        Math.min(1, Math.log1p(count) / Math.log(1001)),
        (Number(modern) + Number(!!bible.length)) / 2,
      ];
      const row = { word, z, senses, count, modern, bible, factors };
      byText.set(word, row);
      for (const s of senses) {
        const ref = { row, s };
        for (const gloss of s[2].split(/[,;/|]/)) {
          const key = latin(gloss.replace(/\([^)]*\)/g, ''));
          put(terms, key, ref);
          const short = key.replace(/^(?:a|an|the|to) /, '');
          if (short !== key) put(terms, short, ref);
          if (key.includes(' '))
            for (const t of new Set(short.split(' '))) if (t.length >= 3) put(tokens, t, ref);
        }
        if (s[0]) put(terms, latin(s[0]), ref);
      }
    }
    function lookup(query) {
      const key = latin(query);
      if (!key) return [];
      const found = new Map();
      for (const { row, s } of terms.get(key) || tokens.get(key) || []) {
        const priority =
          (row.word === preferred[key] ? 1000 : 0) +
          (s[3] === 'C' ? 220 : 0) +
          (latin(s[2].split(/[,;]/)[0]) === key ? 70 : 0) +
          (latin(s[0]) === key ? 25 : 0) +
          (s[3]?.startsWith('H') ? Math.min(85, 12 * Math.log1p(s[4])) : score(row));
        if (!found.has(row.word) || found.get(row.word).priority < priority)
          found.set(row.word, { row, s, priority });
      }
      return [...found.values()].sort((a, b) => b.priority - a.priority);
    }
    function matches(n, method = 'standard') {
      if (!buckets.has(method)) {
        const map = new Map(),
          table = tables[method];
        for (const row of byText.values()) {
          let value = 0;
          for (const c of row.word) value += table[c] || 0;
          put(map, value, row);
        }
        buckets.set(method, map);
      }
      return buckets.get(method).get(n) || [];
    }
    return { byText, lookup, matches, terms };
  }
  return {
    alphabet,
    finals,
    names,
    expanded,
    index,
    methods,
    defaults,
    stripPoints,
    letters,
    latin,
    value,
    sum,
    dictionary,
    score,
    tables,
  };
})();
if (typeof module !== 'undefined') module.exports = Gem;

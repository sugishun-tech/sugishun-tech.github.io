'use strict';
(() => {
  const $ = (id) => document.getElementById(id);
  const q = $('q'),
    keyboard = $('keyboard'),
    method = $('method'),
    suggest = $('suggest'),
    dialog = $('dialog');
  const esc = (x) =>
    String(x).replace(
      /[&<>"']/g,
      (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
    );
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const he = (s) => '<bdi lang="he" dir="rtl">' + esc(s) + '</bdi>';
  const simple = (s) => s.split(/[,;]/)[0];
  const dash = '—';
  const weights = ['Modern usage', 'Biblical frequency', 'Dictionary coverage'];
  let db,
    active,
    historyList = [],
    weight = Gem.defaults.slice(),
    desc = true,
    limit = 15,
    combo = -1,
    shown = [],
    timer;
  try {
    db = Gem.dictionary(WORDS);
  } catch (e) {
    $('output').innerHTML =
      '<p class="notice">The dictionary failed to load. Reload the page or check that assets/words.js is available.</p>';
    console.error(e);
    return;
  }
  try {
    historyList = JSON.parse(sessionStorage.getItem('cheshbon') || '[]')
      .filter((x) => typeof x === 'string' && x.startsWith('#q='))
      .slice(0, 20);
  } catch {}
  function remember(hash) {
    historyList = [hash, ...historyList.filter((x) => x !== hash)].slice(0, 20);
    try {
      sessionStorage.setItem('cheshbon', JSON.stringify(historyList));
    } catch {}
  }
  function url(query, word = '', m = method.value) {
    const p = new URLSearchParams({ q: query });
    if (word) p.set('word', word);
    if (m !== 'standard') p.set('method', m);
    if (String(weight) !== String(Gem.defaults)) p.set('w', weight.join(','));
    if ($('scope').value !== 'all') p.set('scope', $('scope').value);
    if (!$('names').checked) p.set('names', '0');
    if (!desc) p.set('sort', 'asc');
    return '#' + p;
  }
  function go(query, word = '', m = method.value) {
    const dest = url(query.trim(), word, m);
    if (location.hash === dest) load();
    else location.hash = dest;
  }
  function load() {
    const params = new URLSearchParams(location.hash.slice(1));
    const query = (params.get('q') ?? 'love').slice(0, 160).trim();
    q.value = query;
    method.value = Object.hasOwn(Gem.methods, params.get('method')) ? params.get('method') : 'standard';
    weight = /^\d{1,3},\d{1,3},\d{1,3}$/.test(params.get('w'))
      ? params
          .get('w')
          .split(',')
          .map((x) => Math.min(100, +x))
      : Gem.defaults.slice();
    desc = params.get('sort') !== 'asc';
    $('scope').value = ['modern', 'bible'].includes(params.get('scope')) ? params.get('scope') : 'all';
    $('names').checked = params.get('names') !== '0';
    syncWeights();
    closePopups();
    dialog.close();
    $('clear').hidden = !q.value;
    active = resolve(query, params.get('word'));
    if (!active) {
      $('matches').hidden = true;
      const msg = !query
        ? 'Enter an English word, Hebrew text, or a number.'
        : /[א-ת]/.test(query)
          ? 'Use Hebrew letters only, or separate terms with a plus or minus sign.'
          : 'No result for “' +
            query +
            '”. Try a shorter word, a different spelling, or the Hebrew text.';
      $('announce').textContent = msg;
      $('output').innerHTML = '<div class="notice">' + esc(msg) + '</div>';
      return;
    }
    active.query = query;
    if (params.has('q')) remember(url(query, active.choice));
    limit = 15;
    renderAnswer();
    $('matches').hidden = false;
    renderRows();
  }
  function single(text, pick) {
    if (/^\d{1,9}$/.test(text)) return { n: Number(text) };
    let word,
      s,
      options = [];
    if (Gem.letters(text)) {
      if (/[^א-ת\u0591-\u05C7\s'"׳״.,!?():\-]/u.test(text.normalize('NFKD'))) return;
      word = Gem.stripPoints(text)
        .replace(/[.,!?():]/g, '')
        .trim();
      s = db.byText.get(word)?.senses[0];
    } else {
      if (/[0-9]/.test(text) && !/[a-z]/i.test(text)) return;
      options = db.lookup(text);
      if (!options.length) return;
      const choice = options.find((x) => x.row.word === pick) || options[0];
      word = choice.row.word;
      s = choice.s;
    }
    return { word, s, options, n: Gem.sum(word, method.value), choice: options.length > 1 ? word : '' };
  }
  function resolve(query, pick) {
    if (!query || /^[+−-]/.test(query)) return;
    const terms = query.split(/(\+|\s+-\s+|−)/);
    if (terms.length === 1) return single(query, pick);
    let n = 0,
      parts = [];
    for (let i = 0; i < terms.length; i += 2) {
      const t = single(terms[i].trim());
      if (!t) return;
      const sign = i === 0 ? '' : terms[i - 1] === '+' ? '+' : '−';
      n += (sign === '−' ? -1 : 1) * t.n;
      parts.push({ sign, ...t });
    }
    return { n, parts };
  }
  function tiles(word) {
    const letters = [...Gem.letters(word)];
    const html = letters
      .map((c) => {
        let name = Gem.names[Gem.index(c)];
        if (method.value === 'atbash') name += ' → ' + Gem.alphabet[21 - Gem.index(c)];
        if (method.value === 'milui') name += ' → ' + Gem.expanded[Gem.index(c)];
        return (
          '<span class="tile" title="' +
          esc(name) +
          '"><b lang="he">' +
          c +
          '</b>' +
          Gem.value(c, method.value) +
          '</span>'
        );
      })
      .join('<span class="op">+</span>');
    return (
      '<div class="formula' + (letters.length > 4 ? ' compact' : '') + '" dir="rtl">' + html + '</div>'
    );
  }
  function renderAnswer() {
    const { n, word, s, options, parts } = active;
    const tr = s?.[0] ? cap(s[0]) : '';
    const matched = s?.[2]
      .split(/[,;]/)
      .map((x) => x.trim())
      .find((x) => Gem.latin(x) === Gem.latin(active.query));
    const meaning = s ? cap(matched || simple(s[2])) : 'Hebrew text';
    let left,
      eq = '';
    if (word) {
      const label =
        '<b dir="rtl" lang="he" class="' + (word.length > 8 ? 'long' : '') + '">' + esc(word) + '</b>';
      left =
        (s
          ? '<button id="translate" aria-label="View translation and choose Hebrew spelling">' +
            label +
            icon('down') +
            '</button>'
          : label) +
        '<span>' +
        esc([tr, meaning].filter((v, i, a) => v && a.indexOf(v) === i).join(' · ')) +
        '</span>';
      eq = tiles(word);
    } else if (parts) {
      left = '<h2>Calculation</h2><span>' + esc(active.query) + '</span>';
      eq =
        '<div class="formula compact">' +
        parts
          .map(
            (t) =>
              '<span>' +
              t.sign +
              '</span><span class="tile">' +
              (t.word ? he(t.word) : '') +
              t.n +
              '</span>',
          )
          .join('') +
        '</div>';
    } else {
      left = '<h2>Number lookup</h2><span>' + Gem.methods[method.value] + ' gematria</span>';
    }
    $('output').innerHTML =
      '<section class="answer' +
      (!eq ? ' reverse' : '') +
      '"><div class="chosen">' +
      left +
      '</div>' +
      eq +
      '<div class="total"><strong class="' +
      (String(n).length > 4 ? 'long' : '') +
      '">' +
      n +
      '</strong>Gematria value</div><button class="icon share" id="share" aria-label="Copy link to calculation" title="Copy link">' +
      icon('link') +
      '</button></section>';
    if ($('translate'))
      $('translate').onclick = () =>
        options.length > 1 ? translations() : details(db.byText.get(word));
    $('share').onclick = async (e) => {
      const btn = e.currentTarget;
      const link = new URL(url(active.query, active.choice), location.href).href;
      try {
        await navigator.clipboard.writeText(link);
        btn.innerHTML = icon('check');
        $('announce').textContent = 'Link copied.';
        setTimeout(() => (btn.innerHTML = icon('link')), 1700);
      } catch {
        modal(
          'Copy calculation link',
          '<input aria-label="Link" id="url" readonly value="' + esc(link) + '">',
        );
        $('url').select();
      }
    };
  }
  function visibleSense(row) {
    return row.senses.find(
      (s) =>
        ($('names').checked || s[1] !== 'name') &&
        ($('scope').value === 'all' || ($('scope').value === 'bible' ? s[3]?.startsWith('H') : !s[3])),
    );
  }
  function renderRows() {
    if (!active) return;
    const n = active.n;
    shown = db
      .matches(n, method.value)
      .filter((r) => visibleSense(r))
      .map((r) => ({ r, v: Gem.score(r, weight) }))
      .sort((a, b) => (desc ? b.v - a.v : a.v - b.v) || a.r.word.localeCompare(b.r.word, 'he'));
    $('heading').innerHTML = 'Matching words <span class="count">' + shown.length + '</span>';
    $('announce').textContent = 'Gematria value ' + n + '. ' + shown.length + ' matching words.';
    $('sort').style.setProperty('--rotation', desc ? '0deg' : '180deg');
    $('sort').setAttribute(
      'aria-label',
      'Scores ' + (desc ? 'highest' : 'lowest') + ' first. Reverse order',
    );
    $('rows').innerHTML =
      shown
        .slice(0, limit)
        .map(({ r, v }, i) => {
          const s = visibleSense(r);
          return (
            '<button class="cols result" data-n="' +
            i +
            '" aria-haspopup="dialog">' +
            he(r.word) +
            '<span class="trans">' +
            esc(s[0] ? cap(s[0]) : dash) +
            '</span><span>' +
            esc(cap(s[2])) +
            '</span><span class="score"><span class="meter"><i style="width:' +
            v +
            '%"></i></span>' +
            v +
            '</span>' +
            icon('right') +
            '</button>'
          );
        })
        .join('') ||
      '<p class="empty">' +
        (db.matches(n, method.value).length
          ? 'No matches with these filters. Try all sources and include names.'
          : 'No dictionary entries have this value. Try another method or number.') +
        '</p>';
    $('more').hidden = shown.length <= limit;
  }
  function modal(title, html) {
    $('dialogTitle').textContent = title;
    $('panel').innerHTML = html;
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  function translations() {
    modal(
      'Choose a Hebrew word',
      '<p>Translations and spellings for “' +
        esc(active.query) +
        '”</p>' +
        active.options
          .map(
            ({ row, s }, i) =>
              '<button class="choice" data-opt="' +
              i +
              '"' +
              (row.word === active.word ? ' aria-current="true"' : '') +
              '>' +
              he(row.word) +
              '<span>' +
              esc(s[2]) +
              '<small>' +
              esc([s[0], s[1]].filter(Boolean).join(' · ')) +
              '</small></span><strong>' +
              Gem.sum(row.word, method.value) +
              '</strong></button>',
          )
          .join('') +
        '<button class="text" id="selectedDetails">View sources for ' +
        he(active.word) +
        '</button>',
    );
    $('selectedDetails').onclick = () => details(db.byText.get(active.word));
    document
      .querySelectorAll('[data-opt]')
      .forEach((b) => (b.onclick = () => go(active.query, active.options[b.dataset.opt].row.word)));
  }
  function details(row) {
    const w = row.word;
    const list = row.senses
      .map(([t, p, g, id, count, pointed]) => {
        let meta = [t, p].filter(Boolean).map(esc);
        if (!id)
          meta.push(
            '<a href="https://en.wiktionary.org/wiki/' +
              encodeURIComponent(w.replaceAll(' ', '_')) +
              '#Hebrew" rel="noopener" target="_blank">Wiktionary</a>',
          );
        else if (id === 'C') meta.push('Cheshbon');
        else
          meta.push(
            he(pointed),
            '<a href="https://www.blueletterbible.org/lexicon/' +
              id.toLowerCase() +
              '/kjv/wlc/0-1/" target="_blank" rel="noopener">Strong’s ' +
              id +
              '</a>',
            count + (count === 1 ? ' occurrence' : ' occurrences'),
          );
        return '<li>' + esc(cap(g)) + '<small>' + meta.join(' · ') + '</small></li>';
      })
      .join('');
    modal(
      w + ' · ' + Gem.sum(w, method.value),
      tiles(w) +
        '<p>' +
        Gem.methods[method.value] +
        ' gematria · Score ' +
        Gem.score(row, weight) +
        '/100</p><small>Modern usage (Zipf) ' +
        (row.z ? (row.z / 100).toFixed(2) : 'unavailable') +
        ' · Biblical occurrences ' +
        row.count +
        ' · Coverage ' +
        row.factors[2] * 2 +
        '/2</small><button class="primary" id="use">Calculate this word</button><h3>Meanings and sources</h3><ul>' +
        list +
        '</ul><a href="guide.html#ranking">About the score</a>',
    );
    $('use').onclick = () => {
      go(w);
      window.scrollTo(0, 0);
    };
  }
  $('dismiss').onclick = () => dialog.close();
  dialog.onclick = (e) => {
    if (e.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      dialog.close();
  };
  $('rows').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) details(shown[b.dataset.n].r);
  };
  $('more').onclick = () => {
    limit += 30;
    renderRows();
  };
  $('history').onclick = () => {
    modal(
      'Recent searches',
      historyList.length
        ? historyList
            .map((hash, i) => {
              const p = new URLSearchParams(hash.slice(1)),
                m = p.get('method') || 'standard';
              return (
                '<button class="choice" data-h="' +
                i +
                '"><span dir="auto">' +
                esc(p.get('q')) +
                '</span><small>' +
                esc(Gem.methods[m]) +
                '</small></button>'
              );
            })
            .join('') + '<button class="text" id="forget">Clear history</button>'
        : '<p>No searches yet. Searches stay in this browser tab.</p>',
    );
    document.querySelectorAll('[data-h]').forEach(
      (b) =>
        (b.onclick = () => {
          dialog.close();
          const hash = historyList[b.dataset.h];
          if (location.hash === hash) load();
          else location.hash = hash;
        }),
    );
    if ($('forget'))
      $('forget').onclick = () => {
        historyList = [];
        try {
          sessionStorage.removeItem('cheshbon');
        } catch {}
        dialog.close();
      };
  };
  function toggle(btn, box, visible = box.hidden) {
    box.hidden = !visible;
    btn.setAttribute('aria-expanded', String(visible));
  }
  function closePopups() {
    clearTimeout(timer);
    toggle($('key'), keyboard, false);
    toggle(q, suggest, false);
    combo = -1;
    q.removeAttribute('aria-activedescendant');
  }
  function suggestWords() {
    const input = q.value.trim(),
      key = Gem.latin(input);
    let results = [];
    if (Gem.letters(input)) {
      const prefix = Gem.stripPoints(input);
      for (const [w, r] of db.byText)
        if (w.startsWith(prefix)) results.push({ word: w, label: r.senses[0][2], v: Gem.score(r) });
    } else if (key.length >= 2 && !/\d|\+/.test(input)) {
      const found = new Set();
      for (const term of db.terms.keys()) {
        if (!term.startsWith(key) || found.has(term) || term.length > 36) continue;
        found.add(term);
        const { row } = db.lookup(term)[0];
        results.push({
          word: term,
          label: row.word,
          v: (key === term ? 500 : 0) + Gem.score(row) - term.length,
        });
      }
    }
    results.sort((a, b) => b.v - a.v);
    combo = -1;
    suggest.innerHTML = results
      .slice(0, 6)
      .map(
        ({ word, label }, i) =>
          '<button type="button" role="option" aria-selected="false" tabindex="-1" id="s' +
          i +
          '" data-word="' +
          esc(word) +
          '">' +
          (Gem.letters(word) ? he(word) : esc(cap(word))) +
          (Gem.letters(label) ? he(label) : '<span>' + esc(label) + '</span>') +
          '</button>',
      )
      .join('');
    toggle(q, suggest, !!results.length);
  }
  q.oninput = () => {
    closePopups();
    $('clear').hidden = !q.value;
    timer = setTimeout(suggestWords, 110);
  };
  q.onkeydown = (e) => {
    if (e.key === 'Escape') closePopups();
    if (suggest.hidden || !['ArrowDown', 'ArrowUp'].includes(e.key)) return;
    e.preventDefault();
    const items = suggest.children;
    combo =
      combo === -1
        ? e.key === 'ArrowDown'
          ? 0
          : items.length - 1
        : (combo + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
    [...items].forEach((b, i) => b.setAttribute('aria-selected', String(i === combo)));
    q.setAttribute('aria-activedescendant', 's' + combo);
    items[combo].scrollIntoView({ block: 'nearest' });
  };
  suggest.onclick = (e) => {
    const b = e.target.closest('button');
    if (b) {
      closePopups();
      go(b.dataset.word);
    }
  };
  $('form').onsubmit = (e) => {
    e.preventDefault();
    go(combo >= 0 ? suggest.children[combo].dataset.word : q.value);
    closePopups();
  };
  $('clear').onclick = () => {
    q.value = '';
    closePopups();
    $('clear').hidden = true;
    q.focus();
  };
  method.onchange = () => go(q.value, active?.choice);
  document.querySelectorAll('.examples a,.learn a[href^="#q="]').forEach(
    (a) =>
      (a.onclick = (e) => {
        e.preventDefault();
        go(new URLSearchParams(a.hash.slice(1)).get('q'));
        if (a.closest('.learn')) window.scrollTo(0, 0);
      }),
  );
  $('key').onclick = () => {
    const show = keyboard.hidden;
    closePopups();
    toggle($('key'), keyboard, show);
    q.focus();
  };
  keyboard.innerHTML =
    [...Gem.alphabet, ...Gem.finals].map((c) => '<button lang="he">' + c + '</button>').join('') +
    '<button>Space</button><button>Delete</button><button>Done</button>';
  keyboard.onclick = (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    const k = b.textContent;
    if (k === 'Done') closePopups();
    else {
      if (!Gem.letters(q.value) && k !== 'Delete') q.value = '';
      const a = q.selectionStart,
        z = q.selectionEnd;
      if (k === 'Delete') q.setRangeText('', a === z ? Math.max(0, a - 1) : a, z, 'end');
      else if (q.value.length < 160) q.setRangeText(k === 'Space' ? ' ' : k, a, z, 'end');
      $('clear').hidden = !q.value;
    }
    q.focus();
  };
  document.addEventListener('click', (e) => {
    if (!e.target.closest('#search')) closePopups();
  });
  document.addEventListener('focusin', (e) => {
    if (!e.target.closest('#search')) closePopups();
  });
  $('rank').onclick = () => toggle($('rank'), $('settings'));
  $('sliders').innerHTML = weights
    .map(
      (x, i) =>
        '<label>' +
        x +
        '<output id="o' +
        i +
        '"></output><input type="range" min="0" max="100" id="w' +
        i +
        '"></label>',
    )
    .join('');
  function syncWeights() {
    weight.forEach((n, i) => {
      $('w' + i).value = n;
      $('o' + i).value = n;
    });
  }
  function adjust() {
    limit = 15;
    renderRows();
    if (active)
      try {
        history.replaceState(null, '', url(active.query, active.choice));
      } catch {}
  }
  $('sliders').oninput = () => {
    weight = weights.map((_, i) => +$('w' + i).value);
    syncWeights();
    adjust();
  };
  $('scope').onchange = $('names').onchange = adjust;
  $('sort').onclick = () => {
    desc = !desc;
    adjust();
  };
  $('reset').onclick = () => {
    weight = Gem.defaults.slice();
    desc = true;
    $('scope').value = 'all';
    $('names').checked = true;
    syncWeights();
    adjust();
  };
  window.addEventListener('hashchange', load);
  load();
})();

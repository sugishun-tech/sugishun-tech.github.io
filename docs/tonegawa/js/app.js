import { AUTHOR, POST_KINDS, LIMITS } from './core/config.js';
import { isHex } from './core/utils.js';
import { verifyEvent, validEventShape } from './core/crypto.js';
import { RelayReader } from './network/relay.js';
import { FeedView } from './feed/view.js';
import { DATE_QUERY, dateFromSearch, parseDate } from './feed/date.js';
import { renderPostHTML } from './ui/render.js';
import { mountEmbeds, disposeEmbeds } from './ui/embeds.js';

const script = document.getElementById('initial-events');
const timeline = document.getElementById('timeline');
const status = document.getElementById('feed-status');
const toolbar = document.querySelector('.feed-toolbar');
const basePath = document.body.dataset.base || new URL('../', import.meta.url).pathname;
let reader, feed, dead = false;

function syncDateInput() {
  const input = document.getElementById('feed-date');
  if (!input) return;
  input.value = new URLSearchParams(location.search).get(DATE_QUERY) ?? '';
  input.setCustomValidity('');
  try {
    dateFromSearch(location.search);
    input.removeAttribute('aria-invalid');
  } catch { input.setAttribute('aria-invalid', 'true'); }
}

function prepareDateForm() {
  const form = document.getElementById('date-form');
  const input = document.getElementById('feed-date');
  if (form && input) {
    syncDateInput();
    input.addEventListener('input', () => {
      input.setCustomValidity('');
      input.removeAttribute('aria-invalid');
    });
    form.addEventListener('submit', event => {
      try {
        const day = parseDate(input.value);
        input.value = day?.value ?? '';
        input.setCustomValidity('');
      } catch (error) {
        event.preventDefault();
        input.setAttribute('aria-invalid', 'true');
        input.setCustomValidity(error.message);
        input.reportValidity();
      }
    });
  }
  return dateFromSearch(location.search);
}

function markDateView(day) {
  // Static archive links refer to the unrestricted feed, not this day's data.
  for (const nav of document.querySelectorAll('.archive-navigation')) nav.hidden = true;
  document.querySelector('meta[name="robots"]')?.setAttribute('content', 'noindex,follow');
  document.title = day ? `${day.label}の投稿 | tonegawa` : '日付の指定を確認 | tonegawa';
}

async function initialEvents() {
  if (!script) return [];
  if (script.textContent.length > LIMITS.eventBytes * 31) throw new Error('初期データが大きすぎる');
  const payload = JSON.parse(script.textContent);
  const events = Array.isArray(payload) ? payload : payload.events;
  if (!Array.isArray(events) || events.length > 30) throw new Error('初期データの形式が不正');
  for (const event of events) {
    if (!validEventShape(event) || event.pubkey !== AUTHOR || !POST_KINDS.includes(event.kind) || !await verifyEvent(event)) {
      throw new Error('投稿の署名を確認できなかった');
    }
  }
  return events;
}

async function openUnbuiltPost() {
  const match = /\/posts\/([0-9a-f]{64})\/?$/.exec(location.pathname);
  if (!match || !isHex(match[1])) return false;
  if (!timeline || !status) return false;
  document.body.dataset.page = 'post';
  const retry = document.createElement('button');
  retry.type = 'button';
  retry.className = 'button';
  retry.textContent = '再読み込み';
  reader = new RelayReader();
  const load = async () => {
    retry.disabled = true;
    status.textContent = '投稿を読み込み中…';
    try {
      const events = await reader.queryRaw([{authors: [AUTHOR], kinds: [...POST_KINDS], ids: [match[1]], until: Math.floor(Date.now() / 1000), limit: 1}]);
      if (dead) return;
      if (!events.length) {
        status.textContent = 'この投稿は見つからない。削除されたか、まだリレーに保存されていない可能性がある。';
        return;
      }
      timeline.innerHTML = renderPostHTML(events[0], {basePath, permalink: false});
      mountEmbeds(timeline);
      document.title = `${events[0].content.replace(/\s+/g, ' ').slice(0, 60) || '投稿'} | tonegawa`;
      status.textContent = '';
      retry.remove();
    } catch {
      if (!dead) status.textContent = '投稿を取得できなかった。時間をおいて再読み込みできる。';
    } finally { retry.disabled = false; }
  };
  retry.addEventListener('click', () => void load());
  status.after(retry);
  await load();
  return true;
}

async function init() {
  if (!timeline) return;
  if (document.body.dataset.page === '404') {
    await openUnbuiltPost();
    return;
  }
  if (document.body.dataset.page === 'feed' && toolbar) {
    let day;
    try { day = prepareDateForm(); }
    catch (error) {
      // An invalid URL must not silently fall back to an unrestricted feed.
      markDateView(null);
      timeline.replaceChildren();
      for (const button of toolbar.querySelectorAll('[data-direction]')) {
        button.hidden = button.dataset.direction !== 'older';
        button.disabled = true;
      }
      document.getElementById('feed-date')?.setAttribute('aria-invalid', 'true');
      status.textContent = error.message;
      document.documentElement.removeAttribute('data-date-pending');
      return;
    }
    // A dated view always starts at that day's newest post. Do not verify or
    // hydrate the unrelated static page before discarding it.
    const events = day ? [] : await initialEvents();
    if (dead) return;
    if (day) markDateView(day);
    reader = new RelayReader();
    feed = new FeedView({list: timeline, toolbar, status, start: document.getElementById('feed-start') || toolbar, reader, events, basePath, day});
    document.documentElement.removeAttribute('data-date-pending');
    if (day) await feed.read('older');
  } else {
    await initialEvents();
    if (dead) return;
    mountEmbeds(timeline);
  }
}

void init().catch(error => {
  if (dead) return;
  // Keep readable static HTML when an enhancement is unavailable.
  if (status) status.textContent = `${error.message}。ページを再読み込みして確認できる。`;
});

window.addEventListener('pagehide', event => {
  reader?.close();
  if (!event.persisted) {
    dead = true;
    feed?.dispose();
    disposeEmbeds(document);
  }
});

// A form's edited value is part of a BFCache snapshot. Restore the date from
// the URL so Back/Forward cannot show day A beside day B's submitted input.
window.addEventListener('pageshow', syncDateInput);

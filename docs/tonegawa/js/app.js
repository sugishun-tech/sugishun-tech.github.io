import { AUTHOR, POST_KINDS, LIMITS } from './core/config.js';
import { isHex } from './core/utils.js';
import { verifyEvent, validEventShape } from './core/crypto.js';
import { RelayReader } from './network/relay.js';
import { FeedView } from './feed/view.js';
import { renderPostHTML } from './ui/render.js';
import { mountEmbeds, disposeEmbeds } from './ui/embeds.js';

const script = document.getElementById('initial-events');
const timeline = document.getElementById('timeline');
const status = document.getElementById('feed-status');
const toolbar = document.querySelector('.feed-toolbar');
const basePath = document.body.dataset.base || new URL('../', import.meta.url).pathname;
let reader, feed;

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
      status.textContent = '投稿を取得できなかった。時間をおいて再読み込みできる。';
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
  const events = await initialEvents();
  if (document.body.dataset.page === 'feed' && toolbar) {
    reader = new RelayReader();
    feed = new FeedView({list: timeline, toolbar, status, start: document.getElementById('feed-start') || toolbar, reader, events, basePath});
  } else mountEmbeds(timeline);
}

void init().catch(error => {
  // Keep readable static HTML when an enhancement is unavailable.
  if (status) status.textContent = `${error.message}。ページを再読み込みして確認できる。`;
});

window.addEventListener('pagehide', event => {
  reader?.close();
  if (!event.persisted) {
    feed?.dispose();
    disposeEmbeds(document);
  }
});

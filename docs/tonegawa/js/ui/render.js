import { escapeHTML, isHex } from '../core/utils.js';
import { renderContentHTML } from './content.js';

export function postPath(event, basePath = './') {
  const id = typeof event === 'string' ? event : event?.id;
  if (!isHex(id)) throw new TypeError('Invalid post ID');
  return `${basePath.endsWith('/') ? basePath : `${basePath}/`}posts/${id}/`;
}

const dateFormat = new Intl.DateTimeFormat('ja-JP', {
  timeZone: 'Asia/Tokyo', year: 'numeric', month: '2-digit', day: '2-digit',
  hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
});

export function renderPostHTML(event, {basePath = './', permalink = true} = {}) {
  if (!isHex(event?.id) || !Number.isSafeInteger(event.created_at)) throw new TypeError('Invalid post');
  const time = new Date(event.created_at * 1000);
  if (!Number.isFinite(time.getTime())) throw new TypeError('Invalid post timestamp');
  const datetime = time.toISOString();
  const stamp = `<time datetime="${datetime}" title="${escapeHTML(dateFormat.format(time))} (JST)">${escapeHTML(dateFormat.format(time))}</time>`;
  const date = permalink ? `<a class="post-time" href="${escapeHTML(postPath(event, basePath))}" aria-label="${escapeHTML(dateFormat.format(time))}の投稿を開く">${stamp}</a>` : `<span class="post-time">${stamp}</span>`;
  return `<article class="post" id="post-${event.id}" data-event-id="${event.id}" data-created-at="${event.created_at}"><header class="post-header">${date}</header><div class="post-body">${renderContentHTML(event)}</div></article>`;
}

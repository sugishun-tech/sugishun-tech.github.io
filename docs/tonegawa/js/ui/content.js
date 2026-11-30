import { escapeHTML } from '../core/utils.js';
import { contentLinks, contentPlan, linkHref, referenceHref, CONTENT_LIMITS } from '../content/references.js';

/** Full text stays in the initial HTML. Only the number of link nodes is bounded. */
export function renderTextHTML(value) {
  const text = String(value ?? '');
  const parts = []; let offset = 0, count = 0;
  for (const token of contentLinks(text)) {
    if (count++ >= CONTENT_LIMITS.links) break;
    parts.push(escapeHTML(text.slice(offset, token.index)));
    const href = linkHref(token.raw);
    const attrs = /^nostr:/i.test(href) ? '' : ' target="_blank" rel="noopener noreferrer nofollow" referrerpolicy="no-referrer"';
    parts.push(href ? `<a href="${escapeHTML(href)}"${attrs}>${escapeHTML(token.raw)}</a>` : escapeHTML(token.raw));
    offset = token.end;
  }
  parts.push(escapeHTML(text.slice(offset)));
  return parts.join('');
}

/** A source link survives without JS, provider failure, or a blocked iframe. */
function mediaHTML(embed) {
  if (!embed) return '';
  const type = embed.type;
  if (!['image', 'youtube', 'x'].includes(type)) return '';
  const label = {image:'画像を開く', youtube:'YouTubeで動画を開く', x:'Xで投稿を開く'}[type];
  const src = escapeHTML(embed.href);
  const id = embed.id ? ` data-media-id="${escapeHTML(embed.id)}"` : '';
  const dimensions = embed.width && embed.height ? ` width="${embed.width}" height="${embed.height}"` : '';
  // Images exist in the static document for image discovery and no-JS reading.
  const visual = type === 'image'
    ? `<a href="${src}" target="_blank" rel="noopener noreferrer" class="post-image-link"><img class="post-image" src="${src}" alt="${escapeHTML(embed.alt || '投稿に添付された画像')}" loading="lazy" decoding="async" referrerpolicy="no-referrer"${dimensions}></a>`
    : '';
  return `<div class="content-embed embed-${type}" data-embed="${type}" data-state="pending" data-media-url="${src}"${id}><div class="embed-content">${visual}</div><div class="embed-footer"><span class="embed-status" role="status"></span><a class="embed-source" href="${src}" target="_blank" rel="noopener noreferrer nofollow">${label}</a></div></div>`;
}

export function renderContentHTML(event) {
  const plan = contentPlan(event);
  const text = `<div class="post-text">${renderTextHTML(event.content)}</div>`;
  // q-only links carry post references, never author/profile decorations.
  const references = plan.quotes.map(reference => {
    const href = referenceHref(reference);
    return href ? `<a class="quote-link" href="${escapeHTML(href)}">引用投稿</a>` : '';
  }).filter(Boolean);
  const quotes = references.length ? `<div class="post-references">${references.join(' ')}</div>` : '';
  return text + mediaHTML(plan.embed) + quotes;
}

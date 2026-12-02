import { createHash } from 'node:crypto';
import { APP_NAME, DESCRIPTION, RELAY } from '../../js/core/config.js';
import { escapeHTML } from '../../js/core/utils.js';
import { renderPostHTML } from '../../js/ui/render.js';

// Nostr strings can contain control characters forbidden by XML 1.0.
// With /u, the surrogate range removes lone surrogates, not valid pairs.
export const xml = value => escapeHTML(String(value ?? '').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ud800-\udfff\ufffe\uffff]/gu, ''));
const textEncoder = new TextEncoder();
export const safeJSON = value => JSON.stringify(value).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
export const hash = value => createHash('sha256').update(value).digest('base64');
export const dateISO = event => new Date(event.created_at * 1000).toISOString();
export function excerpt(text, length = 140) {
  if (length <= 0) return '';
  let result = '', count = 0, space = false;
  // Metadata only needs the beginning of a post. Do not allocate a Unicode
  // array for the entire body each time a title or description is rendered.
  for (const character of String(text)) {
    if (/\s/u.test(character)) { space = count > 0; continue; }
    if (space) {
      result += ' '; space = false;
      if (++count >= length) break;
    }
    result += character;
    if (++count >= length) break;
  }
  return result;
}

export function normalizeSiteURL(value = '') {
  if (!value.trim()) return '';
  let url;
  try { url = new URL(value); } catch { throw new Error('SITE_URLには公開サイトの絶対URLを指定してください'); }
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash) {
    throw new Error('SITE_URLには認証情報・クエリ・フラグメントを含まないhttps URLを指定してください');
  }
  url.pathname = url.pathname.replace(/\/+$/, '') + '/';
  return url.href;
}

export function paginatePosts(events, pageSize = 30) {
  const result = [], maxBytes = 450000;
  let page = [], bytes = 0;
  for (const event of events) {
    const size = textEncoder.encode(JSON.stringify(event)).length;
    if (page.length && (page.length >= pageSize || bytes + size > maxBytes)) {
      result.push(page); page = []; bytes = 0;
    }
    page.push(event); bytes += size;
  }
  if (page.length || !result.length) result.push(page);
  return result;
}

export const archivePath = page => page === 1 ? '' : `archive/${page}/`;

function graph({siteUrl, path, title, description, events, page}) {
  if (!siteUrl) return [];
  const site = { '@type': 'WebSite', '@id': `${siteUrl}#website`, name: APP_NAME, url: siteUrl, description: DESCRIPTION, inLanguage: 'ja' };
  const blog = { '@type': 'Blog', '@id': `${siteUrl}#blog`, name: APP_NAME, url: siteUrl, description: DESCRIPTION, inLanguage: 'ja', isPartOf: {'@id': `${siteUrl}#website`} };
  if (page === 'post' && events.length) {
    const event = events[0], url = siteUrl + path;
    return [site, blog, {
      '@type': 'BlogPosting', '@id': url + '#post', mainEntityOfPage: url, url,
      headline: excerpt(event.content, 80) || `${APP_NAME}の投稿`, description,
      datePublished: dateISO(event), inLanguage: 'ja', isPartOf: {'@id': `${siteUrl}#blog`},
    }];
  }
  return [site, blog, {
    '@type': 'CollectionPage', '@id': siteUrl + path, url: siteUrl + path,
    name: title, description, inLanguage: 'ja', isPartOf: {'@id': `${siteUrl}#website`},
    mainEntity: { '@type': 'ItemList', itemListElement: events.map((event, index) => ({
      '@type': 'ListItem', position: index + 1, url: `${siteUrl}posts/${event.id}/`,
    })) },
  }];
}

export function renderDocument({
  siteUrl = '', path = '', basePath = './', events = [], page = 'feed',
  pageNumber = 1, pageCount = 1, noindex = false, error = false,
} = {}) {
  const post = page === 'post' ? events[0] : null;
  const title = post ? `${excerpt(post.content, 64) || '投稿'} | ${APP_NAME}`
    : error ? `ページが見つからない | ${APP_NAME}`
      : pageNumber > 1 ? `過去の投稿 ${pageNumber} | ${APP_NAME}` : APP_NAME;
  const description = post ? (excerpt(post.content, 160) || `${APP_NAME}の投稿。${DESCRIPTION}`)
    : error ? '指定されたページを見つけられなかった。' : pageNumber > 1 ? `${APP_NAME}の過去の投稿 ${pageNumber}。${DESCRIPTION}` : DESCRIPTION;
  const canonical = siteUrl && !error ? siteUrl + path : '';
  const indexable = !!siteUrl && !noindex && !error;
  const schema = safeJSON({'@context': 'https://schema.org', '@graph': graph({siteUrl, path, title, description, events, page})});
  const initial = safeJSON(events);
  const csp = `default-src 'self'; script-src 'self' 'sha256-${hash(schema)}' 'sha256-${hash(initial)}'; style-src 'self'; img-src 'self' https: data:; connect-src 'self' ${RELAY}; frame-src https://www.youtube-nocookie.com https://platform.twitter.com; media-src https:; object-src 'none'; base-uri 'none'; form-action 'self'`;
  const toolbar = page === 'feed' && !error ? `<form id="date-form" class="date-form" method="get" action="${escapeHTML(basePath)}">
      <label for="feed-date">日付（JST）</label>
      <input id="feed-date" name="date" type="text" inputmode="numeric" pattern="[0-9]{8}" maxlength="8" placeholder="20260102" autocomplete="off" spellcheck="false" aria-describedby="date-hint" title="YYYYMMDDの8桁。空欄で日付指定を解除">
      <button type="submit" class="button">表示</button>
      <span id="date-hint" class="date-hint">空欄で全期間</span>
    </form>
    <div id="feed-start" aria-hidden="true"></div>
    <nav class="feed-toolbar" aria-label="投稿の読み込み">
      <button type="button" data-direction="older" title="画面下端から古い投稿を読み込む">下</button>
      <button type="button" data-direction="newer" title="画面上端に近い新しい投稿を読み込む">上</button>
      <button type="button" data-direction="latest" title="最新の投稿を読み直す">最新</button>
    </nav>` : '';
  const nav = page === 'feed' && !error && pageCount > 1 ? `<nav class="archive-navigation" aria-label="過去の投稿のページ">
    ${pageNumber > 1 ? `<a rel="prev" href="${escapeHTML(basePath + archivePath(pageNumber - 1))}">前のページ</a>` : ''}
    <span>${pageNumber} / ${pageCount}</span>
    ${pageNumber < pageCount ? `<a rel="next" href="${escapeHTML(basePath + archivePath(pageNumber + 1))}">次のページ</a>` : ''}
  </nav>` : '';
  const empty = error ? '<p class="empty-state">このページはまだ公開されていないか、削除された可能性がある。</p>'
    : events.length ? '' : '<p class="empty-state">表示できる投稿はまだない。「最新」で投稿を読み込める。</p>';
  return `<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="${escapeHTML(csp)}">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <meta name="theme-color" content="#172b3a">
  <title>${escapeHTML(title)}</title>
  <meta name="description" content="${escapeHTML(description)}">
  <meta name="robots" content="${indexable ? 'index,follow,max-image-preview:large' : 'noindex,follow'}">
  ${canonical ? `<link rel="canonical" href="${escapeHTML(canonical)}">` : ''}
  <meta property="og:type" content="${post ? 'article' : 'website'}">
  <meta property="og:site_name" content="${APP_NAME}">
  <meta property="og:locale" content="ja_JP">
  <meta property="og:title" content="${escapeHTML(title)}">
  <meta property="og:description" content="${escapeHTML(description)}">
  ${canonical ? `<meta property="og:url" content="${escapeHTML(canonical)}">` : ''}
  ${siteUrl ? `<meta property="og:image" content="${escapeHTML(siteUrl + 'assets/og.png')}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="tonegawa">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="${escapeHTML(siteUrl + 'assets/og.png')}">` : '<meta name="twitter:card" content="summary">'}
  <meta name="twitter:title" content="${escapeHTML(title)}">
  <meta name="twitter:description" content="${escapeHTML(description)}">
  ${post ? `<meta property="article:published_time" content="${dateISO(post)}">` : ''}
  <link rel="icon" type="image/svg+xml" href="${escapeHTML(basePath)}assets/logo.svg">
  <link rel="stylesheet" href="${escapeHTML(basePath)}assets/style.css">
  ${page === 'feed' && !error ? `<script src="${escapeHTML(basePath)}js/feed/date-gate.js"></script>` : ''}
  <link rel="alternate" type="application/rss+xml" title="tonegawa" href="${escapeHTML(basePath)}feed.xml">
  <script type="application/ld+json">${schema}</script>
  <script type="module" src="${escapeHTML(basePath)}js/app.js"></script>
</head>
<body data-page="${error ? '404' : page}" data-base="${escapeHTML(basePath)}">
  <a class="skip-link" href="#main-content">本文へ移動</a>
  <div class="site-shell">
    <header class="site-header">
      <a class="brand" href="${escapeHTML(basePath)}"><img src="${escapeHTML(basePath)}assets/logo.svg" width="32" height="32" alt=""><h1>tonegawa</h1></a>
      <p class="site-description">${DESCRIPTION}</p>
    </header>
    <main id="main-content" tabindex="-1">
      ${toolbar}
      <p id="feed-status" class="feed-status" role="status" aria-live="polite"></p>
      <div id="timeline" class="timeline">${events.map(event => renderPostHTML(event, {basePath, permalink: page !== 'post'})).join('\n')}${empty}</div>
      ${nav}
      ${page === 'post' || error ? `<p class="back-link"><a href="${escapeHTML(basePath)}">投稿一覧へ</a></p>` : ''}
      <noscript><p class="noscript-note">表示済みの投稿とページ移動はそのまま利用できる。日付の絞り込み、新しい投稿の読み込み、外部動画の埋め込みにはJavaScriptが必要。</p></noscript>
    </main>
    <footer class="site-footer"><a href="${escapeHTML(basePath)}feed.xml" aria-label="投稿のRSSフィード">RSS</a></footer>
  </div>
  <script type="application/json" id="initial-events">${initial}</script>
</body>
</html>
`;
}

export function renderSitemap(siteUrl, events, pages) {
  if (siteUrl && events.length + pages.length > 50000) {
    throw new RangeError('サイトマップのURL数が50000件を超える。maxPostsを下げるかサイトマップを分割する。');
  }
  const entries = [];
  if (siteUrl) {
    for (let index = 0; index < pages.length; index++) entries.push({path: archivePath(index + 1), event: pages[index][0]});
    for (const event of events) entries.push({path: `posts/${event.id}/`, event});
  }
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${entries.map(item => `  <url><loc>${xml(siteUrl + item.path)}</loc>${item.event ? `<lastmod>${dateISO(item.event)}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`;
}

export function renderRSS(siteUrl, events) {
  if (!siteUrl) return '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>tonegawa</title><link></link><description>公開URL未設定のプレビュー</description></channel></rss>\n';
  return `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>tonegawa</title><link>${xml(siteUrl)}</link><description>${xml(DESCRIPTION)}</description><language>ja</language>
<atom:link href="${xml(siteUrl + 'feed.xml')}" rel="self" type="application/rss+xml"/>
${events.length ? `<lastBuildDate>${new Date(events[0].created_at * 1000).toUTCString()}</lastBuildDate>` : ''}
${events.slice(0, 100).map(event => `<item><title>${xml(excerpt(event.content, 80) || '投稿')}</title><link>${xml(siteUrl + 'posts/' + event.id + '/')}</link><guid isPermaLink="true">${xml(siteUrl + 'posts/' + event.id + '/')}</guid><pubDate>${new Date(event.created_at * 1000).toUTCString()}</pubDate><description>${xml(event.content)}</description></item>`).join('\n')}
</channel></rss>\n`;
}

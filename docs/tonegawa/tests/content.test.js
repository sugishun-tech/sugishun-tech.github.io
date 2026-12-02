import test from 'node:test';
import assert from 'node:assert/strict';
import { encodeKey, encodeAddress } from '../js/core/nip19.js';
import { contentLinks, contentPlan, webReference, imageMetadata, linkHref, referenceHref, quoteReferences } from '../js/content/references.js';
import { renderContentHTML, renderTextHTML } from '../js/ui/content.js';

const make = (content, tags = []) => ({kind:1,content,tags});
const x = 'https://x.com/example/status/1234567890123456789';
const youtube = 'https://youtu.be/M7lc1UVf-VE';
const image = 'https://media.example/photo.png';
const note = 'nostr:' + encodeKey('note', 'ab'.repeat(32));
const npub = 'nostr:' + encodeKey('npub', 'cd'.repeat(32));

test('one media slot follows body order across image, X and YouTube', () => {
  for (const [first, type] of [[image,'image'],[x,'x'],[youtube,'youtube']]) {
    const html = renderContentHTML(make(`${first}\n${image}\n${x}\n${youtube}`));
    assert.equal(contentPlan(make(`${first} ${image} ${x} ${youtube}`)).embed.type,type);
    assert.equal((html.match(/data-embed=/g) ?? []).length,1);
    assert.match(html,new RegExp(`data-embed="${type}"`));
    assert.ok(html.includes(image));
    assert.ok(html.includes(x));
    assert.ok(html.includes(youtube));
  }
});

test('Nostr identity and post references remain protocol links, do not fetch or occupy media slot', () => {
  for (const uri of [note,npub]) {
    assert.equal(linkHref(uri),uri);
    assert.equal(contentPlan(make(uri)).embed,null);
    const html = renderContentHTML(make(`${uri}\n${youtube}`));
    assert.ok(html.includes(`href="${uri}"`));
    assert.equal((html.match(/data-embed=/g) ?? []).length,1);
    assert.match(html,/data-embed="youtube"/);
    assert.doesNotMatch(html,/avatar|identity|profile\/|njump\.me|nprofile\/|data-pubkey/);
  }
});

test('q-only quotes remain bounded public post links', () => {
  const event = make('引用について',[['q','ab'.repeat(32)],['q','ab'.repeat(32)]]);
  assert.equal(quoteReferences(event).length,1);
  assert.equal(contentPlan(event).embed,null);
  assert.equal(referenceHref(quoteReferences(event)[0]),note);
  assert.match(renderContentHTML(event),/class="quote-link"/);
  const address = {kind:30023,pubkey:'cd'.repeat(32),identifier:'記事:日本語'};
  assert.equal(referenceHref(address), '');
  assert.equal(referenceHref({type:'address',...address}), 'nostr:'+encodeAddress(address));
});

for (const host of ['x.com','www.x.com','mobile.x.com','twitter.com','www.twitter.com','mobile.twitter.com']) {
  test(`X host ${host} keeps full string ID and original share link`, () => {
    const url = `https://${host}/example/status/1234567890123456789/photo/2?s=20`;
    const embed = webReference(url);
    assert.equal(embed.type,'x');
    assert.equal(embed.id,'1234567890123456789');
    assert.equal(embed.href,url);
    assert.equal(linkHref(url),url);
  });
}

for (const url of ['https://x.com/i/status/123','https://x.com/i/web/status/123','http://twitter.com/a/status/123']) {
  test(`username-free and legacy HTTP X links: ${url}`,()=>assert.equal(webReference(url).id,'123'));
}

for (const url of [
  'https://youtube.com/watch?v=M7lc1UVf-VE', 'https://m.youtube.com/shorts/M7lc1UVf-VE',
  'https://www.youtube.com/shorts/M7lc1UVf-VE/', youtube,
]) test(`original YouTube normalization: ${url}`, () => {
  assert.equal(webReference(url).id,'M7lc1UVf-VE');
  assert.equal(webReference(url).href,'https://www.youtube.com/watch?v=M7lc1UVf-VE');
});

for (const extension of ['jpg','JPEG','png','webp','gif','avif','apng','bmp']) {
  test(`HTTPS image extension ${extension} supports query strings`, () => {
    const url = `https://media.example/image.${extension}?size=small#fragment`;
    assert.equal(webReference(url).type,'image');
    assert.equal(webReference(url.replace('https:','http:')),null);
  });
}

test('imeta metadata adds extensionless images only when URL appears in text', () => {
  const url = 'https://media.example/content?id=10';
  const tags = [['imeta',`url ${url}`,'m image/jpeg','dim 1200x800','alt 山と川']];
  const embed = contentPlan(make(url,tags)).embed;
  assert.equal(embed.type,'image');
  assert.equal(embed.width,1200);
  assert.equal(embed.height,800);
  assert.equal(embed.alt,'山と川');
  assert.equal(contentPlan(make('本文のみ',tags)).embed,null);
  const html = renderContentHTML(make(url,tags));
  assert.match(html,/width="1200" height="800"/);
  assert.match(html,/loading="lazy"/);
  assert.match(html,/alt="山と川"/);
  assert.ok(html.includes(`<img class="post-image" src="https://media.example/content?id=10"`));
});

test('imeta never reinterprets an X navigation page as an image', () => {
  for (const url of ['https://x.com/home','https://twitter.com/example/photo.png']) {
    assert.equal(contentPlan(make(url,[['imeta',`url ${url}`,'m image/png']])).embed,null);
  }
  assert.equal(webReference('https://pbs.twimg.com/media/photo.jpg').type,'image');
});

test('media selection is independent for each distinct post sharing a URL', () => {
  const first = renderContentHTML(make(image)), second = renderContentHTML(make(image));
  assert.equal(first,second);
  assert.equal((first.match(/<img /g) ?? []).length,1);
  assert.equal((second.match(/<img /g) ?? []).length,1);
});

for (const url of [
  'javascript:alert(1)', 'data:image/png;base64,AAAA', 'https://user:password@x.com/a/status/1',
  'https://x.com.evil.example/a/status/123','https://x.com:9000/a/status/123',
  'https://x.com/a/status/123/unrecognized','https://x.com/a/status/0',
  'https://x.com/a/status/123456789012345678901','https://x.com/home',
  'https://youtube.com.evil.example/watch?v=M7lc1UVf-VE','https://youtube.com/watch?v=M7lc1UVf-VE.bad',
  'https://youtu.be/short','https://media.example/script.svg','https://media.example/movie.mp4',
]) test(`unsupported or unsafe media stays unembedded: ${url}`,()=>assert.equal(webReference(url),null));

test('text rendering escapes executable HTML while retaining original prose', () => {
  const html = renderTextHTML('<script>alert(1)</script>\n<img src=x onerror="alert(1)"> & "\'');
  assert.equal(html,'&lt;script&gt;alert(1)&lt;/script&gt;\n&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; &quot;&#39;');
  assert.doesNotMatch(html,/<script|<img|<iframe/);
  const tagged = renderContentHTML(make(image,[['imeta',`url ${image}`,'m image/png','alt "><script>alert(1)</script>']]));
  assert.doesNotMatch(tagged,/<script>/);
  assert.match(tagged,/alt="&quot;&gt;&lt;script&gt;alert\(1\)&lt;\/script&gt;"/);
});

test('all text remains in static HTML beyond link-node and former text-window limits', () => {
  const content = 'あ'.repeat(70000) + '\n' + Array.from({length:200},(_,i)=>`https://example.com/${i}`).join('\n') + '\n末尾の全文';
  const html = renderTextHTML(content);
  assert.ok(html.startsWith('あ'.repeat(70000)));
  assert.ok(html.endsWith('末尾の全文'));
  assert.equal((html.match(/<a /g) ?? []).length,128);
  assert.ok(html.includes('https://example.com/199'));
  assert.doesNotMatch(html,/続きを表示|text-pages/);
});

test('URL token offsets preserve balanced punctuation and Japanese boundaries', () => {
  const text = '(https://example.com/a_(b).png), https://example.com/a。続き';
  const tokens = [...contentLinks(text)];
  assert.equal(tokens[0].raw,'https://example.com/a_(b).png');
  assert.equal(tokens[1].raw,'https://example.com/a');
  for (const token of tokens) assert.equal(text.slice(token.index,token.end),token.raw);
  const html = renderTextHTML(text);
  assert.ok(html.endsWith('</a>。続き'));
});

test('secret Nostr keys and URL credentials never become href targets', () => {
  for (const value of ['nostr:nsec1secret','https://user:secret@example.com/image.png','javascript:alert(1)']) {
    assert.equal(linkHref(value),'');
    assert.doesNotMatch(renderTextHTML(value),/<a /);
  }
  assert.equal(imageMetadata(make('',[['imeta','url javascript:alert(1)','m image/png']])).size,0);
});

test('public Nostr protocol links preserve their spelling even with a malformed checksum', () => {
  for (const uri of [note, npub, note.toUpperCase(), 'nostr:note1malformed']) {
    assert.equal(linkHref(uri), uri);
    assert.ok(renderTextHTML(uri).includes(`href="${uri}"`));
  }
  assert.equal(linkHref('nostr:note1' + 'a'.repeat(5000)), '');
  assert.equal(linkHref('nostr:nsec1' + 'a'.repeat(58)), '');
});

test('mixed sentence punctuation never becomes part of an image URL', () => {
  for (const suffix of [').', '.)', ')]}', '.,!;:))]]}}']) {
    const text = image + suffix;
    const [token] = contentLinks(text);
    assert.equal(token.raw, image);
    assert.equal(token.end, image.length);
    assert.equal(contentPlan(make(text)).embed?.type, 'image');
    assert.equal(renderTextHTML(text).endsWith('</a>' + suffix), true);
  }
  assert.equal([...contentLinks('https://example.com/a_(b)[c]{d}')][0].raw, 'https://example.com/a_(b)[c]{d}');
});

test('very long closing punctuation keeps the URL and all original text', () => {
  const suffix = ')'.repeat(100000), text = image + suffix;
  const [token] = contentLinks(text);
  assert.deepEqual(token, {raw:image, index:0, end:image.length});
  assert.ok(renderTextHTML(text).endsWith('</a>' + suffix));
});

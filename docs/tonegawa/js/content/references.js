/** Pure content parsing and a single rich-slot policy. Never performs I/O. */
import { decodeKey, encodeKey, encodeAddress } from '../core/nip19.js';
import { isHex, safeURL } from '../core/utils.js';

export const CONTENT_LIMITS = Object.freeze({maxDepth:2, links:128, text:64000, reference:5006, memo:512, timeout:15000});
const TYPES = /^(?:npub|nprofile|note|nevent|naddr)1[0-9a-z]+$/i;
const IMAGES = /\.(?:jpe?g|png|webp|gif|avif|apng|bmp)$/i;
const IMAGE_MIMES = new Set(['image/jpeg','image/jpg','image/png','image/webp','image/gif','image/avif','image/apng','image/bmp']);
const VIDEO_ID = /^[a-zA-Z0-9_-]{11}$/;

function trimURLPunctuation(raw) {
  if (!'.,!;:)]}'.includes(raw.at(-1))) return raw;
  // Count once: repeatedly splitting the whole URL for every trailing ')'
  // makes a single long post block rendering for seconds.
  const excess = {')':0, ']':0, '}':0};
  for (const character of raw) {
    if (character === '(') excess[')']--;
    else if (character === '[') excess[']']--;
    else if (character === '{') excess['}']--;
    else if (character in excess) excess[character]++;
  }
  let end = raw.length;
  while (end) {
    const character = raw[end - 1];
    if (/[.,!;:]/.test(character)) end--;
    else if (excess[character] > 0) { excess[character]--; end--; }
    else break;
  }
  return raw.slice(0, end);
}

/** URLs retain their original spelling. Sentence punctuation is not part of a URL. */
export function* contentLinks(value) {
  const text = String(value ?? '');
  const regex = /https?:\/\/[^\s<>"'`\u3000-\u303f\uff00-\uff65]+|nostr:(?:npub|nprofile|note|nevent|naddr)1[0-9a-z]+/gi;
  for (const match of text.matchAll(regex)) {
    if (match.index && /[\w]/.test(text[match.index-1])) continue;
    let raw = match[0];
    if (/^https?:/i.test(raw)) raw = trimURLPunctuation(raw);
    if (raw) yield {raw, index:match.index, end:match.index+raw.length};
  }
}
export function nostrReference(raw) {
  if (typeof raw !== 'string' || raw.length > CONTENT_LIMITS.reference || !/^nostr:/i.test(raw) || !TYPES.test(raw.slice(6))) return null;
  try {
    const decoded = decodeKey(raw), type = decoded.type;
    return {type: ['npub','nprofile'].includes(type) ? 'profile' : type === 'naddr' ? 'address' : 'event',
      ...(['npub','nprofile'].includes(type) ? {pubkey:decoded.data} : type === 'naddr' ? decoded.data : {id:decoded.data}),
      relays:decoded.relays ?? [], uri:raw, ...(decoded.author ? {author:decoded.author} : {}),
      ...(type === 'nevent' && decoded.kind !== undefined ? {kind:decoded.kind} : {})};
  } catch { return null; }
}
export function referenceURI(reference) {
  try {
    if (reference.type === 'profile') return 'nostr:'+encodeKey('npub',reference.pubkey);
    if (reference.type === 'event') return 'nostr:'+encodeKey('note',reference.id);
    if (reference.type === 'address') return 'nostr:'+encodeAddress(reference);
  } catch { /* Invalid or overlong coordinate: leave it as text. */ }
  return '';
}
/** Public Nostr URIs remain protocol links; never expand identities or relay hints. */
export function referenceHref(reference) {
  const uri = reference.uri || referenceURI(reference);
  return uri && /^nostr:/i.test(uri) && TYPES.test(uri.slice(6)) && uri.length <= CONTENT_LIMITS.reference ? uri : '';
}
export function linkHref(raw) {
  if (/^nostr:/i.test(raw)) {
    // Only public NIP-19 prefixes are allowed, including malformed references
    // as ordinary protocol links. Never link or send an nsec to another service.
    // Validation would return the same URI even for a bad checksum. Avoid
    // decoding every key just to retain its original public protocol link.
    return raw.length <= CONTENT_LIMITS.reference && TYPES.test(raw.slice(6)) ? raw : '';
  }
  return safeURL(raw);
}
export function coordinateReference(value) {
  if (typeof value !== 'string') return null;
  const match = /^(\d{1,5}):([0-9a-f]{64}):(.*)$/s.exec(value);
  if (!match) return null;
  const kind = Number(match[1]), identifier = match[3];
  if (!([0,3].includes(kind) || (kind>=10000&&kind<20000) || (kind>=30000&&kind<40000)) || (kind<30000&&identifier)) return null;
  return {type:'address',kind,pubkey:match[2],identifier};
}
export function tagReference(tag) {
  if (!Array.isArray(tag)) return null;
  const reference = isHex(tag[1]) ? {type:'event',id:tag[1]} : coordinateReference(tag[1]);
  return reference ? {...reference, relays:tag[2] ? [tag[2]] : [], uri:referenceURI(reference)} : null;
}
export function quoteReferences(event) {
  const result=[], seen=new Set();
  for (const tag of event.tags ?? []) {
    if (tag[0] !== 'q') continue;
    const reference=tagReference(tag);
    if (reference && !seen.has(referenceKey(reference))) {
      seen.add(referenceKey(reference)); result.push(reference);
      if (result.length >= CONTENT_LIMITS.links) break;
    }
  }
  return result;
}
export function repostReference(event) {
  if (event.kind === 16) {
    const address=(event.tags??[]).find(t=>t[0]==='a' && coordinateReference(t[1]));
    if (address) return tagReference(address);
  }
  const tag=(event.tags??[]).filter(t=>t[0]==='e' && isHex(t[1])).at(-1);
  return tag ? tagReference(tag) : null;
}
export const referenceKey = ref => ref.type === 'profile' ? 'p:'+ref.pubkey : ref.type === 'address' ? `a:${ref.kind}:${ref.pubkey}:${ref.identifier}` : 'e:'+ref.id;
export function matchesReference(event, reference) {
  if (!event || !reference) return false;
  if (reference.type === 'event') return event.id === reference.id && (!reference.author || event.pubkey === reference.author) &&
    (reference.kind === undefined || event.kind === reference.kind);
  if (reference.type === 'address') return event.kind === reference.kind && event.pubkey === reference.pubkey &&
    (reference.kind < 30000 || (event.tags.find(t=>t[0]==='d')?.[1] ?? '') === reference.identifier);
  return event.kind === 0 && event.pubkey === reference.pubkey;
}
export function imageMetadata(event) {
  const records = new Map();
  for (const tag of event.tags ?? []) {
    if (tag[0] !== 'imeta') continue;
    const fields={};
    for (const entry of tag.slice(1)) {
      const space=entry.indexOf(' '); if (space<1) continue;
      const key=entry.slice(0,space), value=entry.slice(space+1);
      if (['url','m','alt','dim'].includes(key) && !(key in fields)) fields[key]=value;
    }
    const url=safeURL(fields.url,{image:true}); if (!url || records.has(url)) continue;
    const dim=/^(\d{1,6})x(\d{1,6})$/.exec(fields.dim ?? '');
    records.set(url,{mime:fields.m?.toLowerCase(),alt:(fields.alt??'').slice(0,1000),
      ...(dim && +dim[1]>0 && +dim[2]>0 ? {width:+dim[1],height:+dim[2]} : {})});
    if (records.size>=CONTENT_LIMITS.links) break;
  }
  return records;
}
export function webReference(raw, metadata, {images=true}={}) {
  const href=safeURL(raw); if (!href) return null;
  const url=new URL(href);
  // Nonstandard ports are allowed for HTTPS image hosts, never providers.
  const host=url.hostname.toLowerCase();
  // Only post URLs consume a slot; imeta must not turn other X pages into images.
  if (['x.com','www.x.com','twitter.com','www.twitter.com','mobile.twitter.com','mobile.x.com'].includes(host)) {
    const match=!url.port && /^\/(?:[a-zA-Z0-9_]+\/status|i\/web\/status)\/([1-9]\d{0,19})(?:\/(?:photo|video)\/\d+)?\/?$/.exec(url.pathname);
    return match ? {type:'x',id:match[1],href,raw} : null;
  }
  let id;
  if (!url.port && ['youtube.com','www.youtube.com','m.youtube.com'].includes(host)) {
    if (url.pathname==='/watch') id=url.searchParams.get('v');
    else id=/^\/shorts\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  } else if (!url.port && ['youtu.be','www.youtu.be'].includes(host)) id=/^\/([^/]+)\/?$/.exec(url.pathname)?.[1];
  if (id && VIDEO_ID.test(id)) return {type:'youtube',id,href:`https://www.youtube.com/watch?v=${id}`,raw};
  const meta=metadata?.get(href) ?? {};
  if (images && url.protocol==='https:' && (IMAGES.test(url.pathname) || IMAGE_MIMES.has(meta.mime))) {
    return {type:'image',href,raw,...meta};
  }
  return null;
}
/** One rich media slot per post, in body order, just as mikeryan.
 * Nostr references remain links: this reader never expands profiles, other
 * authors, reposts or relay hints. A failed winner never cascades to a later
 * media URL. imeta-only URLs are not fetched.
 */
export function contentPlan(event, {depth=0, images=true}={}) {
  const quotes=quoteReferences(event);
  if (depth>=CONTENT_LIMITS.maxDepth) return {embed:null,quotes};
  const metadata=imageMetadata(event);
  for (const token of contentLinks(event.content)) {
    if (/^nostr:/i.test(token.raw)) continue;
    const embed=webReference(token.raw,metadata,{images});
    if (embed) return {embed,quotes};
  }
  return {embed:null,quotes};
}

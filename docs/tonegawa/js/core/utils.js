export const HEX = /^[0-9a-f]{64}$/;
export const isHex = value => typeof value === 'string' && HEX.test(value);
export const nowSeconds = () => Math.floor(Date.now() / 1000);
export const compareEvents = (a, b) => b.created_at - a.created_at || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
export function sortEvents(events) {
  const unique = new Map();
  for (const event of events) if (event) unique.set(event.id, event);
  return [...unique.values()].sort(compareEvents);
}
export const unique = values => [...new Set(values)];
export function stableJSON(value) {
  if (Array.isArray(value)) return `[${value.map(stableJSON).join(',')}]`;
  if (value && typeof value === 'object') return `{${Object.keys(value).sort().map(key => `${JSON.stringify(key)}:${stableJSON(value[key])}`).join(',')}}`;
  return JSON.stringify(value);
}
export function safeURL(raw, {image = false} = {}) {
  try {
    const url = new URL(String(raw));
    if (!['https:', ...(image ? [] : ['http:'])].includes(url.protocol) || url.username || url.password) return '';
    return url.href;
  } catch { return ''; }
}
export function matchesFilter(event, filter) {
  if (filter.ids && !filter.ids.includes(event.id)) return false;
  if (filter.authors && !filter.authors.includes(event.pubkey)) return false;
  if (filter.kinds && !filter.kinds.includes(event.kind)) return false;
  if (filter.since !== undefined && event.created_at < filter.since) return false;
  if (filter.until !== undefined && event.created_at > filter.until) return false;
  return Object.entries(filter).every(([key, values]) => !key.startsWith('#') || event.tags.some(tag => tag[0] === key.slice(1) && values.includes(tag[1])));
}
export const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, character => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));

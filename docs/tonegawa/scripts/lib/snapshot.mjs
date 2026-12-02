import { AUTHOR, POST_KINDS, LIMITS } from '../../js/core/config.js';
import { sortEvents, matchesFilter } from '../../js/core/utils.js';
import { validEventShape, verifyEvent } from '../../js/core/crypto.js';

/** Import files are public, signed Nostr data, never an alternative author. */
export async function validateSnapshot(value, {verify = verifyEvent, maxPosts = 20000} = {}) {
  const entries = Array.isArray(value) ? value : value?.events;
  if (!Array.isArray(entries)) throw new Error('投稿ファイルはイベント配列、または {"events": [...]} を指定してください');
  if (entries.length > maxPosts) throw new Error(`投稿件数が上限 ${maxPosts} 件を超えています`);
  const output = [];
  for (const event of entries) {
    if (!validEventShape(event) || event.pubkey !== AUTHOR || !POST_KINDS.includes(event.kind)) {
      throw new Error('固定公開鍵のkind:1以外、または不正なイベントが含まれています');
    }
    if (!Number.isFinite(new Date(event.created_at * 1000).getTime())) {
      throw new Error('投稿日時を日付として表示できません');
    }
    if (!await verify(event)) throw new Error(`署名またはイベントIDを確認できません: ${event.id}`);
    output.push(event);
  }
  return sortEvents(output);
}

/**
 * Full, finite snapshot through one relay. The tail second is always read again:
 * an inclusive NIP-01 timestamp is not an exclusive (timestamp,id) cursor.
 * Once a silent result cap is observed, it is carried to the final boundary.
 * No timestamp is skipped merely because a response is shorter than requested.
 */
export async function fetchSnapshot(reader, {
  now = Math.floor(Date.now() / 1000), pageSize = LIMITS.relayMaxLimit, maxPosts = 20000,
  maxQueries = 2400, maxLimit = LIMITS.maxPageLimit,
  relayMaxLimit = LIMITS.relayMaxLimit ?? 100, onProgress = () => {},
} = {}) {
  if (!Number.isSafeInteger(now) || now < 0) throw new Error('スナップショット日時が不正です');
  if (!Number.isSafeInteger(pageSize) || pageSize < 1 || pageSize > maxLimit) throw new Error('ページ件数が不正です');
  const seen = new Map();
  let until = now, limit = pageSize, queries = 0, cap = relayMaxLimit, previous = null;
  let boundaryTime = null, boundaryCount = 0;
  const request = async range => {
    if (++queries > maxQueries) throw new Error('取得回数の上限に達しました。公開中のサイトは更新していません');
    const filter = {authors: [AUTHOR], kinds: [...POST_KINDS], ...range};
    const incoming = await reader.queryRaw([filter]);
    if (!Array.isArray(incoming)) throw new Error('リレーの応答が不正です');
    if (incoming.some(event => !validEventShape(event) || !matchesFilter(event, filter))) {
      throw new Error('取得条件に一致しないイベントが返されました');
    }
    return sortEvents(incoming);
  };
  while (true) {
    const batch = await request({until, limit});
    if (!batch.length) break;
    const samePreviousBatch = previous?.until === until && previous.limit < limit &&
      previous.events.length === batch.length && batch.every((event, index) => event.id === previous.events[index].id);
    if (samePreviousBatch && previous.events.length >= previous.limit) {
      cap = cap === null ? batch.length : Math.min(cap, batch.length);
    }
    const tailTime = batch.at(-1).created_at;
    let added = 0, tailCount = tailTime === boundaryTime ? boundaryCount : 0;
    for (const event of batch) {
      if (!seen.has(event.id)) {
        seen.set(event.id, event); added++;
        if (event.created_at === tailTime) tailCount++;
      }
    }
    if (seen.size > maxPosts) throw new Error(`投稿件数が上限 ${maxPosts} 件を超えました。上限を増やして再実行してください`);
    onProgress({posts: seen.size, queries});
    let hasOlder = false;
    if (batch.length < limit && (cap === null || batch.length < cap)) {
      // A response at the known cap cannot establish exhaustion, regardless
      // of whether an older-second probe is empty. Continue at the inclusive
      // tail directly and save a relay round trip in that saturated case.
      const older = tailTime > 0 ? await request({until: tailTime - 1, limit: 1}) : [];
      hasOlder = older.length > 0;
      if (hasOlder) cap = cap === null ? batch.length : Math.min(cap, batch.length);
      // A known cap still makes a full final second ambiguous. A shorter
      // response than both the request and the observed cap is exhaustive.
      if (!hasOlder && (cap === null || batch.length < cap)) break;
    }
    const nextLimit = Math.min(maxLimit, Math.max(pageSize, tailCount + pageSize,
      tailTime === until && !added ? limit * 2 : 0));
    if (tailTime === until && !added && (nextLimit <= limit ||
        samePreviousBatch)) {
      throw new Error(`同じ秒 (${tailTime}) の投稿をすべて取得できません。リレーの件数制限を確認してください。未取得を飛ばして公開する処理は中断しました`);
    }
    // Only the inclusive boundary can occur again; older seconds have not
    // been visited and newer seconds are outside the next request.
    boundaryTime = tailTime; boundaryCount = tailCount;
    previous = {until, limit, events: batch};
    until = tailTime;
    limit = nextLimit;
  }
  return {events: sortEvents([...seen.values()]), fetchedAt: now, queries};
}

import { AUTHOR, RELAY, POST_KINDS, LIMITS } from '../core/config.js';
import { validEventShape, verifyEvent } from '../core/crypto.js';
import { isHex, matchesFilter, nowSeconds, sortEvents } from '../core/utils.js';
import { readPage, RELAY_RESULT_LIMIT } from './page.js';

const encoder = new TextEncoder();
const MAX_QUEUE = 12;
const MAX_RESPONSE_BYTES = 32 * 1024 * 1024;
const MAX_REQUEST_BYTES = LIMITS.requestBytes;

export function isRelayRefusal(reason) {
  if (typeof reason !== 'string') return false;
  const text = reason.slice(0, 2048).trim();
  return /^(blocked|restricted|auth-required|payment-required|pow|invalid|unsupported|mute|rate-limited):/i.test(text)
    || /\b(?:event[ -]+)?kinds?\b.{0,96}\b(?:not[ -]+(?:allowed|supported|accepted|permitted|allowlisted)|disallowed|unsupported|forbidden|disabled)\b/i.test(text)
    || /\b(?:unsupported|disallowed|forbidden)[ -]+(?:event[ -]+)?kinds?\b/i.test(text)
    || /\b(?:authentication|auth|payment|registration)\s+(?:is\s+)?required\b/i.test(text);
}

export class RelayError extends Error {
  constructor(message, partial = [], { ignored = false, cancelled = false } = {}) {
    super(message);
    this.name = 'RelayError';
    this.relay = RELAY;
    this.partial = partial;
    this.ignored = ignored;
    this.cancelled = cancelled;
    this.retryable = !ignored && !cancelled;
  }
}

/** No caller, URL parameter, or event hint can select another relay or author. */
export function fixedFilters(filters) {
  if (!Array.isArray(filters) || filters.length !== 1) throw new TypeError('投稿の取得条件は1つだけ指定してください');
  const input = filters[0];
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw new TypeError('取得条件が不正です');
  if (input.authors && (!Array.isArray(input.authors) || input.authors.length !== 1 || input.authors[0] !== AUTHOR)) {
    throw new TypeError('表示対象の公開鍵は固定されています');
  }
  if (input.kinds && (!Array.isArray(input.kinds) || input.kinds.length !== 1 || input.kinds[0] !== POST_KINDS[0])) {
    throw new TypeError('このサイトではkind:1の投稿だけを取得します');
  }
  const result = { authors: [AUTHOR], kinds: [...POST_KINDS] };
  for (const key of Object.keys(input)) {
    if (!['authors', 'kinds', 'ids', 'since', 'until', 'limit'].includes(key)) throw new TypeError('未対応の取得条件です');
  }
  for (const key of ['since', 'until']) {
    if (input[key] === undefined) continue;
    if (!Number.isSafeInteger(input[key]) || input[key] < 0) throw new TypeError('取得日時が不正です');
    result[key] = input[key];
  }
  if (result.since !== undefined && result.until !== undefined && result.since > result.until) throw new TypeError('取得期間が不正です');
  if (input.ids !== undefined) {
    if (!Array.isArray(input.ids) || !input.ids.length || input.ids.length > LIMITS.maxPageLimit || !input.ids.every(isHex)) {
      throw new TypeError('投稿IDが不正です');
    }
    result.ids = [...new Set(input.ids)];
  }
  const limit = input.limit ?? LIMITS.page;
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > LIMITS.maxPageLimit) throw new TypeError('取得件数が不正です');
  result.limit = limit;
  if (encoder.encode(JSON.stringify(['REQ', 'tonegawa-9007199254740991', result])).length > MAX_REQUEST_BYTES) {
    throw new TypeError('取得条件がリレーの送信サイズ上限を超えました');
  }
  return [result];
}

/** One lazy connection and one finite REQ at a time. No publishing or storage. */
export class RelayReader {
  constructor({
    WebSocketImpl = globalThis.WebSocket,
    verify = verifyEvent,
    gap = 1200,
    timeout = LIMITS.requestTimeout,
    connectionTimeout = LIMITS.connectionTimeout,
    idleTimeout = LIMITS.idleTimeout,
  } = {}) {
    this.WebSocketImpl = WebSocketImpl;
    this.verify = verify;
    this.gap = gap;
    this.timeout = timeout;
    this.connectionTimeout = connectionTimeout;
    this.idleTimeout = idleTimeout;
    this.resultLimit = RELAY_RESULT_LIMIT;
    this.socket = null;
    this.connecting = null;
    this.cancelConnect = null;
    this.pending = null;
    this.queue = Promise.resolve();
    this.queued = 0;
    this.sequence = 0;
    this.epoch = 0;
    this.lastSent = 0;
    this.idleTimer = null;
    this.delayCancels = new Set();
    this.cooldownUntil = 0;
    this.disposed = false;
    this.stats = { connections: 0, requests: 0, events: 0, invalid: 0, sentBytes: 0, receivedBytes: 0 };
  }

  async query(filters) {
    const epoch = this.epoch;
    const current = () => {
      if (epoch !== this.epoch || this.disposed) throw new RelayError('接続を終了しました', [], { cancelled: true });
    };
    try {
      const [filter] = fixedFilters(filters);
      // Bind every repair/probe to the same read generation. A date change or
      // pagehide may close the reader between two individually queued REQs.
      // The abandoned read must never reconnect to finish its old interval.
      const connection = {
        resultLimit: this.resultLimit,
        queryRaw: filters => { current(); return this.queryRaw(filters); },
      };
      const { events, source } = await readPage(connection, filter);
      current();
      return { events, complete: true, errors: [], ignored: [], sources: [{ ...source, relay: RELAY }] };
    } catch (error) {
      const problem = { relay: RELAY, reason: error.message };
      return { events: error.partial ?? [], complete: false, errors: error.ignored ? [] : [problem],
        ignored: error.ignored ? [problem] : [], sources: [], cancelled: !!error.cancelled };
    }
  }

  queryRaw(filters) {
    let fixed;
    try { fixed = fixedFilters(filters); } catch (error) { return Promise.reject(error); }
    const epoch = this.epoch;
    return this.enqueue(async () => {
      await this.connect();
      // Opening a socket yields. A pagehide/date change may cancel the read
      // after onopen resolves but before this continuation gets to send REQ.
      if (epoch !== this.epoch || this.disposed) throw new RelayError('接続を終了しました', [], { cancelled: true });
      return this.request(fixed);
    });
  }

  enqueue(task) {
    if (this.disposed) return Promise.reject(new RelayError('接続は終了しています', [], { cancelled: true }));
    if (this.queued >= MAX_QUEUE) return Promise.reject(new RelayError('読み込み待ちが多いため、この操作を中断しました'));
    clearTimeout(this.idleTimer);
    const epoch = this.epoch;
    this.queued++;
    const run = this.queue.then(async () => {
      if (epoch !== this.epoch || this.disposed) throw new RelayError('接続を終了しました', [], { cancelled: true });
      if (Date.now() < this.cooldownUntil) throw new RelayError('rate-limited: リレーの制限中です。1分ほど待って再試行してください', [], { ignored: true });
      const delay = this.lastSent + this.gap - Date.now();
      if (delay > 0) await new Promise(resolve => {
        let timer;
        const done = () => { clearTimeout(timer); this.delayCancels.delete(done); resolve(); };
        timer = setTimeout(done, delay);
        this.delayCancels.add(done);
      });
      if (epoch !== this.epoch || this.disposed) throw new RelayError('接続を終了しました', [], { cancelled: true });
      return task();
    });
    this.queue = run.catch(() => {}).finally(() => { this.queued--; this.armIdle(); });
    return run;
  }

  async connect() {
    clearTimeout(this.idleTimer);
    if (this.socket?.readyState === 1) return;
    if (this.connecting) return this.connecting;
    if (typeof this.WebSocketImpl !== 'function') throw new RelayError('この環境はWebSocketに対応していません');
    const operation = new Promise((resolve, reject) => {
      let socket, settled = false;
      const fail = reason => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        reject(reason instanceof Error ? reason : new RelayError(reason));
      };
      const timer = setTimeout(() => {
        fail('リレーへの接続がタイムアウトしました');
        if (this.socket === socket) this.socket = null;
        try { socket?.close(); } catch { /* A connecting browser socket may throw on close. */ }
      }, this.connectionTimeout);
      this.cancelConnect = () => fail(new RelayError('接続を終了しました', [], { cancelled: true }));
      try { socket = new this.WebSocketImpl(RELAY); this.socket = socket; }
      catch (error) { fail(error); return; }
      socket.onopen = () => {
        if (settled || this.socket !== socket) { try { socket.close(); } catch {} return; }
        settled = true;
        clearTimeout(timer);
        this.stats.connections++;
        resolve();
      };
      socket.onmessage = event => { if (this.socket === socket) this.onMessage(event.data); };
      socket.onerror = () => {
        fail('リレーに接続できませんでした');
        if (this.socket === socket && this.pending?.receiving) this.pending.fail('リレーとの通信に失敗しました');
      };
      socket.onclose = () => {
        fail('リレーへの接続が閉じられました');
        if (this.socket !== socket) return;
        this.socket = null;
        if (this.pending?.receiving) this.pending.fail('リレーとの接続が切れました');
      };
    });
    this.connecting = operation;
    try { return await operation; }
    finally { if (this.connecting === operation) { this.connecting = null; this.cancelConnect = null; } }
  }

  send(message) {
    if (this.socket?.readyState !== 1) throw new RelayError('リレーに接続されていません');
    const raw = JSON.stringify(message);
    const bytes = encoder.encode(raw).length;
    if (bytes > MAX_REQUEST_BYTES) throw new RelayError('取得条件がリレーの送信サイズ上限を超えました');
    this.stats.sentBytes += bytes;
    if (message[0] === 'REQ') this.lastSent = Date.now();
    this.socket.send(raw);
  }

  onMessage(raw) {
    if (typeof raw !== 'string') { this.stats.invalid++; if (this.pending?.receiving) this.pending.fail('リレーから不正な形式の応答が届きました'); return; }
    const bytes = raw.length > LIMITS.frameBytes ? raw.length : encoder.encode(raw).length;
    if (bytes > LIMITS.frameBytes) { this.stats.invalid++; if (this.pending?.receiving) this.pending.fail('リレーの応答がサイズ上限を超えました'); return; }
    this.stats.receivedBytes += bytes;
    let message;
    try { message = JSON.parse(raw); } catch {
      this.stats.invalid++;
      if (this.pending?.receiving) this.pending.fail('リレーから不正なJSON応答が届きました');
      return;
    }
    if (!Array.isArray(message)) return;
    if (message[0] === 'NOTICE') {
      if (isRelayRefusal(message[1]) && this.pending?.receiving) this.pending.fail(message[1], { remote: true });
      return;
    }
    // AUTH is deliberately not answered: this is a public read-only viewer.
    const pending = this.pending;
    if (!pending?.receiving || message[1] !== pending.id) return;
    pending.bytes += bytes;
    if (pending.bytes > MAX_RESPONSE_BYTES) { pending.fail('取得結果が受信サイズ上限を超えました'); return; }
    if (message[0] === 'EVENT') pending.event(message[2]);
    else if (message[0] === 'EOSE') pending.eose();
    else if (message[0] === 'CLOSED') pending.fail(
      typeof message[2] === 'string' && message[2] ? message[2].slice(0, 2048) : 'リレーが読み込みを終了しました',
      { remote: true, serverClosed: true });
  }

  request(filters) {
    return new Promise((resolve, reject) => {
      const id = `tonegawa-${++this.sequence}`;
      const found = new Map();
      const seen = new Set();
      let accepting = true, settled = false, closeSent = false, received = 0, invalid = false;
      let verification = Promise.resolve();
      const maximum = Math.min(6000, filters[0].limit * 2 + 16);
      const closeSubscription = serverClosed => {
        if (closeSent) return;
        closeSent = true;
        if (!serverClosed && this.socket?.readyState === 1) {
          try { this.send(['CLOSE', id]); } catch { /* The connection may already have closed. */ }
        }
      };
      const finish = (reason, { remote = false, serverClosed = false, cancelled = false } = {}) => {
        if (settled) return;
        settled = true; accepting = false;
        clearTimeout(timer);
        if (this.pending?.id === id) this.pending = null;
        closeSubscription(serverClosed);
        if (reason) {
          const ignored = remote && isRelayRefusal(reason);
          if (ignored && /^rate-limited:/i.test(reason.trim())) this.cooldownUntil = Date.now() + 60000;
          reject(new RelayError(reason, sortEvents([...found.values()]), { ignored, cancelled }));
        } else resolve(sortEvents([...found.values()]));
      };
      // Retain this timer while EOSE waits for signature checks. Refusal,
      // disconnect and timeout cancel promptly instead of draining a flood.
      const timer = setTimeout(() => finish('投稿の取得または署名検証がタイムアウトしました'), this.timeout);
      this.pending = {
        id, bytes: 0, receiving: true,
        fail: finish,
        eose: () => {
          if (!accepting || settled) return;
          accepting = false;
          if (this.pending?.id === id) this.pending.receiving = false;
          closeSubscription(false);
          verification.then(() => {
            if (!settled) finish(invalid ? '投稿の署名または形式を検証できませんでした。取得位置は維持されます' : null);
          }).catch(() => finish('投稿の署名検証に失敗しました'));
        },
        event: event => {
          if (!accepting || settled) return;
          if (++received > maximum) { finish('リレーの応答件数が上限を超えました'); return; }
          if (event?.pubkey !== AUTHOR || !POST_KINDS.includes(event?.kind)) { this.stats.invalid++; return; }
          if (!validEventShape(event) || event.created_at > nowSeconds() + 600 || encoder.encode(JSON.stringify(event)).length > LIMITS.eventBytes) {
            this.stats.invalid++; invalid = true; return;
          }
          if (!filters.some(filter => matchesFilter(event, filter))) { this.stats.invalid++; return; }
          if (seen.has(event.id)) return;
          seen.add(event.id);
          verification = verification.then(async () => {
            if (settled) return;
            try {
              const valid = await this.verify(event);
              if (settled) return;
              if (valid) { found.set(event.id, event); this.stats.events++; }
              else { this.stats.invalid++; invalid = true; }
            } catch { this.stats.invalid++; invalid = true; }
          });
        },
      };
      try { this.send(['REQ', id, ...filters]); this.stats.requests++; }
      catch (error) { finish(error.message); }
    });
  }

  armIdle() {
    clearTimeout(this.idleTimer);
    if (!this.queued && !this.pending && this.socket && !this.disposed) {
      this.idleTimer = setTimeout(() => this.close(), this.idleTimeout);
      this.idleTimer.unref?.();
    }
  }

  close() {
    clearTimeout(this.idleTimer);
    this.epoch++;
    for (const cancel of [...this.delayCancels]) cancel();
    this.cancelConnect?.();
    this.pending?.fail('接続を終了しました', { cancelled: true });
    const socket = this.socket;
    this.socket = null;
    try { socket?.close(); } catch { /* Best-effort closing of a failed socket. */ }
  }

  dispose() { this.disposed = true; this.close(); }
}

import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { AUTHOR, RELAY, LIMITS } from '../js/core/config.js';
import { RelayReader, RelayError, fixedFilters } from '../js/network/relay.js';
import { verifySchnorr, hexToBytes, verifyEvent } from '../js/core/crypto.js';

const delay = time => new Promise(resolve => setTimeout(resolve, time));
const note = (id, time = 100, extra = {}) => ({
  id: id.toString(16).padStart(64, '0'), pubkey: AUTHOR, kind: 1,
  created_at: time, content: `note ${id}`, tags: [], sig: '0'.repeat(128), ...extra,
});
function harness(handler, options = {}) {
  const sockets = [], sent = [];
  class FakeSocket {
    constructor(url) {
      this.url = url; this.readyState = 0; sockets.push(this);
      queueMicrotask(() => { if (this.readyState === 0) { this.readyState = 1; this.onopen?.(); } });
    }
    send(raw) { const message = JSON.parse(raw); sent.push(message); handler(message, this); }
    receive(message) { this.onmessage?.({ data: JSON.stringify(message) }); }
    close() { if (this.readyState === 3) return; this.readyState = 3; this.onclose?.(); }
  }
  const reader = new RelayReader({ WebSocketImpl: FakeSocket, verify: async () => true,
    gap: 0, timeout: 200, connectionTimeout: 100, idleTimeout: 10000, ...options });
  return { reader, sockets, sent };
}

test('Filters and WebSocket URL always select the one author and relay', async () => {
  const h = harness((message, socket) => { if (message[0] === 'REQ') socket.receive(['EOSE', message[1]]); });
  try {
    assert.deepEqual(await h.reader.queryRaw([{ until: 100, limit: 5 }]), []);
    assert.equal(h.sockets[0].url, RELAY);
    assert.deepEqual(h.sent[0][2], { authors: [AUTHOR], kinds: [1], until: 100, limit: 5 });
    for (const filters of [[{ authors: ['f'.repeat(64)] }], [{ kinds: [0] }], [{ kinds: [1, 0] }],
      [{ search: 'profile' }], [{ limit: 0 }], [{ limit: Infinity }], [{ since: 101, until: 100 }], []]) {
      await assert.rejects(h.reader.queryRaw(filters), TypeError);
    }
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
    assert.equal('publish' in h.reader, false);
    assert.equal('authenticate' in h.reader, false);
  } finally { h.reader.dispose(); }
});

test('EOSE closes the subscription but awaits all pending signature checks', async () => {
  let completeVerification;
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.receive(['EVENT', message[1], note(1)]);
    socket.receive(['EVENT', message[1], note(1)]);
    socket.receive(['EOSE', message[1]]);
    socket.receive(['EVENT', message[1], note(2)]);
  }, { verify: () => new Promise(resolve => { completeVerification = resolve; }) });
  let settled = false;
  const reading = h.reader.queryRaw([{ limit: 1 }]).finally(() => { settled = true; });
  try {
    await delay(0);
    assert.equal(settled, false);
    assert.equal(h.sent.filter(message => message[0] === 'CLOSE').length, 1);
    completeVerification(true);
    assert.deepEqual((await reading).map(event => event.id), [note(1).id]);
    assert.equal(h.reader.stats.events, 1);
  } finally { h.reader.dispose(); }
});

test('Foreign authors, non-post kinds and off-filter events never reach the verifier or UI', async () => {
  const checked = [];
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.receive(['EVENT', message[1], note(1, 100, { pubkey: 'f'.repeat(64) })]);
    socket.receive(['EVENT', message[1], note(2, 100, { kind: 0 })]);
    socket.receive(['EVENT', message[1], note(3, 201)]);
    socket.receive(['EVENT', message[1], note(4)]);
    socket.receive(['EOSE', message[1]]);
  }, { verify: async event => { checked.push(event.id); return true; } });
  try {
    assert.deepEqual((await h.reader.queryRaw([{ until: 200 }])).map(event => event.id), [note(4).id]);
    assert.deepEqual(checked, [note(4).id]);
  } finally { h.reader.dispose(); }
});

test('A forged target-author signature makes the response incomplete, preserving verified partial data', async () => {
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.receive(['EVENT', message[1], note(1)]);
    socket.receive(['EVENT', message[1], note(2)]);
    socket.receive(['EOSE', message[1]]);
  }, { verify: async event => event.id === note(1).id });
  try {
    const result = await h.reader.query([{ until: 200 }]);
    assert.equal(result.complete, false);
    assert.equal(result.errors.length, 1);
    assert.deepEqual(result.events.map(event => event.id), [note(1).id]);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
  } finally { h.reader.dispose(); }
});

test('Timeout never accepts a missing or late EOSE as an empty complete page', async () => {
  let subscription;
  const h = harness((message, socket) => {
    if (message[0] === 'REQ') { subscription = message[1]; socket.receive(['EVENT', message[1], note(1)]); }
  }, { timeout: 20 });
  try {
    const result = await h.reader.query([{ until: 100 }]);
    assert.equal(result.complete, false);
    assert.deepEqual(result.events.map(event => event.id), [note(1).id]);
    h.sockets[0].receive(['EOSE', subscription]);
    assert.equal(h.reader.pending, null);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
  } finally { h.reader.dispose(); }
});

test('The deadline also bounds verification after EOSE', async () => {
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.receive(['EVENT', message[1], note(1)]);
    socket.receive(['EOSE', message[1]]);
  }, { timeout: 20, verify: () => new Promise(() => {}) });
  try {
    await assert.rejects(h.reader.queryRaw([{ limit: 1 }]), /タイムアウト/);
    assert.equal(h.reader.pending, null);
  } finally { h.reader.dispose(); }
});

test('CLOSED refuses immediately, without retry or waiting for queued signature verification', async () => {
  let allow = false;
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    if (allow) { socket.receive(['EOSE', message[1]]); return; }
    socket.receive(['EVENT', message[1], note(1)]);
    socket.receive(['CLOSED', message[1], 'unsupported: kind 1 not allowed']);
  }, { verify: () => new Promise(() => {}) });
  try {
    const result = await h.reader.query([{ limit: 1 }]);
    assert.equal(result.complete, false);
    assert.equal(result.ignored.length, 1);
    assert.equal(result.errors.length, 0);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
    allow = true;
    assert.deepEqual(await h.reader.queryRaw([{ limit: 1 }]), []);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 2, 'a later explicit read may retry');
  } finally { h.reader.dispose(); }
});

test('Rate-limit NOTICE ends this read and subsequent clicks respect a local cooldown', async () => {
  const h = harness((message, socket) => { if (message[0] === 'REQ') socket.receive(['NOTICE', 'rate-limited: slow down']); });
  try {
    assert.equal((await h.reader.query([{ limit: 1 }])).ignored.length, 1);
    assert.equal((await h.reader.query([{ limit: 1 }])).ignored.length, 1);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
  } finally { h.reader.dispose(); }
});

test('Malformed target events and oversize frames fail safely', async () => {
  for (const mode of ['shape', 'frame']) {
    const h = harness((message, socket) => {
      if (message[0] !== 'REQ') return;
      if (mode === 'shape') socket.receive(['EVENT', message[1], note(1, Number.MAX_SAFE_INTEGER)]);
      else socket.onmessage({ data: 'x'.repeat(LIMITS.frameBytes + 1) });
      socket.receive(['EOSE', message[1]]);
    });
    try { assert.equal((await h.reader.query([{ limit: 1 }])).complete, false); }
    finally { h.reader.dispose(); }
  }
});

test('Concurrent reads serialize and reuse one connection', async () => {
  const requestIds = [];
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    requestIds.push(message[1]);
    setTimeout(() => socket.receive(['EOSE', message[1]]), 5);
  });
  try {
    await Promise.all([h.reader.queryRaw([{}]), h.reader.queryRaw([{}]), h.reader.queryRaw([{}])]);
    assert.equal(h.sockets.length, 1);
    assert.equal(new Set(requestIds).size, 3);
    assert.deepEqual(h.sent.map(message => message[0]), ['REQ', 'CLOSE', 'REQ', 'CLOSE', 'REQ', 'CLOSE']);
  } finally { h.reader.dispose(); }
});

test('Oversize request filters are rejected before connecting to the relay', async () => {
  const h = harness(() => {});
  try {
    const ids = Array.from({ length: 20 }, (_, index) => note(index + 1).id);
    await assert.rejects(h.reader.queryRaw([{ ids }]), /送信サイズ上限/);
    assert.equal(h.sockets.length, 0);
    assert.equal(h.sent.length, 0);
  } finally { h.reader.dispose(); }
});

test('A relay close after EOSE does not discard a completed response awaiting verification', async () => {
  let completeVerification;
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.receive(['EVENT', message[1], note(1)]);
    socket.receive(['EOSE', message[1]]);
    socket.receive(['CLOSED', message[1], 'closed after EOSE']);
    socket.close();
  }, { verify: () => new Promise(resolve => { completeVerification = resolve; }) });
  try {
    const reading = h.reader.queryRaw([{ limit: 1 }]);
    await delay(0);
    completeVerification(true);
    assert.deepEqual((await reading).map(event => event.id), [note(1).id]);
    assert.equal(h.reader.socket, null);
  } finally { h.reader.dispose(); }
});

test('Closing cancels both the active and queued request, and explicit reconnect remains possible', async () => {
  let respond = false;
  const h = harness((message, socket) => { if (respond && message[0] === 'REQ') socket.receive(['EOSE', message[1]]); });
  try {
    const first = h.reader.queryRaw([{}]), second = h.reader.queryRaw([{}]);
    const results = Promise.allSettled([first, second]);
    await delay(0);
    h.reader.close();
    for (const result of await results) {
      assert.equal(result.status, 'rejected');
      assert.equal(result.reason.cancelled, true);
    }
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
    respond = true;
    assert.deepEqual(await h.reader.queryRaw([{}]), []);
    assert.equal(h.sockets.length, 2);
    h.reader.dispose();
    await assert.rejects(h.reader.queryRaw([{}]), error => error instanceof RelayError && error.cancelled);
  } finally { h.reader.dispose(); }
});

test('Closing immediately after socket open cancels the pending REQ before it can send', async () => {
  const sent = [];
  let reader, cancelOnOpen = true;
  class Socket {
    constructor() {
      this.readyState = 0;
      queueMicrotask(() => {
        this.readyState = 1;
        this.onopen?.();
        if (cancelOnOpen) reader.close();
      });
    }
    send(raw) {
      const message = JSON.parse(raw);
      sent.push(message);
      if (message[0] === 'REQ') this.onmessage?.({data: JSON.stringify(['EOSE', message[1]])});
    }
    close() { this.readyState = 3; this.onclose?.(); }
  }
  reader = new RelayReader({WebSocketImpl: Socket, gap: 0});
  try {
    await assert.rejects(reader.queryRaw([{}]), error => error.cancelled === true);
    assert.deepEqual(sent, []);
    cancelOnOpen = false;
    assert.deepEqual(await reader.queryRaw([{}]), []);
    assert.deepEqual(sent.map(message => message[0]), ['REQ', 'CLOSE']);
  } finally { reader.dispose(); }
});

test('Closing between a short page and its repair cannot restart the abandoned read', async () => {
  const reader = new RelayReader();
  let requests = 0;
  reader.queryRaw = async () => {
    requests++;
    reader.close();
    return [note(1, 100)];
  };
  try {
    const result = await reader.query([{ until: 200, limit: 30 }]);
    assert.equal(result.complete, false);
    assert.equal(result.cancelled, true);
    assert.equal(requests, 1, 'the cancelled query must not schedule its older-page probe');
  } finally { reader.dispose(); }
});

test('Closing after the last REQ prevents an abandoned page from becoming complete', async () => {
  const reader = new RelayReader();
  reader.queryRaw = async () => { reader.close(); return [note(1)]; };
  try {
    const result = await reader.query([{ until: 200, limit: 1 }]);
    assert.equal(result.complete, false);
    assert.equal(result.cancelled, true);
  } finally { reader.dispose(); }
});

test('Malformed JSON cannot turn a truncated response into a complete page at EOSE', async () => {
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.onmessage({ data: '["EVENT",' });
    socket.receive(['EOSE', message[1]]);
  });
  try {
    const result = await h.reader.query([{ limit: 1 }]);
    assert.equal(result.complete, false);
    assert.equal(h.reader.stats.invalid, 1);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
  } finally { h.reader.dispose(); }
});

test('Leading whitespace in a rate-limit refusal still activates the cooldown', async () => {
  const h = harness((message, socket) => {
    if (message[0] === 'REQ') socket.receive(['CLOSED', message[1], '  rate-limited: slow down']);
  });
  try {
    assert.equal((await h.reader.query([{ limit: 1 }])).ignored.length, 1);
    assert.equal((await h.reader.query([{ limit: 1 }])).ignored.length, 1);
    assert.equal(h.sent.filter(message => message[0] === 'REQ').length, 1);
  } finally { h.reader.dispose(); }
});

test('No login/AUTH response is ever sent for a relay challenge', async () => {
  const h = harness((message, socket) => {
    if (message[0] !== 'REQ') return;
    socket.receive(['AUTH', 'challenge']);
    socket.receive(['EOSE', message[1]]);
  });
  try {
    await h.reader.queryRaw([{}]);
    assert.deepEqual(h.sent.map(message => message[0]), ['REQ', 'CLOSE']);
  } finally { h.reader.dispose(); }
});

test('The bundled BIP-340 verifier passes the official vectors and rejects forged content', async () => {
  const vectors = JSON.parse(await readFile(new URL('./fixtures/bip340.json', import.meta.url), 'utf8'));
  for (const [index, pubkey, message, signature, valid] of vectors) {
    const actual = await verifySchnorr(hexToBytes(message), pubkey, signature);
    assert.equal(actual, valid, `BIP-340 vector ${index}`);
  }
  assert.equal(await verifyEvent(note(1)), false);
});

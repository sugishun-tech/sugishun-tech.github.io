import test from 'node:test';
import assert from 'node:assert/strict';
import { createECDH, createHash } from 'node:crypto';
import { verifySchnorr, verifyEvent, eventHash } from '../js/core/crypto.js';

// Independent test-only signing: OpenSSL supplies both point multiplications.
// No application point arithmetic or application hashing helper signs a case.
const ORDER = 0xfffffffffffffffffffffffffffffffebaaedce6af48a03bbfd25e8cd0364141n;
const hash = value => createHash('sha256').update(value).digest();
const bytes = value => Buffer.from(value.toString(16).padStart(64, '0'), 'hex');
const integer = value => BigInt('0x' + value.toString('hex'));
const scalar = label => integer(hash(label)) % (ORDER - 1n) + 1n;
const point = scalar => {
  const ecdh = createECDH('secp256k1');
  ecdh.setPrivateKey(bytes(scalar));
  return ecdh.getPublicKey(undefined, 'uncompressed');
};
const tag = hash('BIP0340/challenge');
function sign(message, seed) {
  const secret = scalar(`tonegawa-test-key-${seed}`), publicPoint = point(secret);
  const nonce = scalar(`tonegawa-test-nonce-${seed}-${message.toString('hex')}`), noncePoint = point(nonce);
  const pubkey = publicPoint.subarray(1, 33), r = noncePoint.subarray(1, 33);
  const d = publicPoint[64] & 1 ? ORDER - secret : secret;
  const k = noncePoint[64] & 1 ? ORDER - nonce : nonce;
  const challenge = integer(hash(Buffer.concat([tag, tag, r, pubkey, message]))) % ORDER;
  return {pubkey: pubkey.toString('hex'), signature: Buffer.concat([r, bytes((k + challenge * d) % ORDER)]).toString('hex')};
}

test('Generated signatures from independent OpenSSL points accept valid inputs and reject tampering', async () => {
  for (let seed = 0; seed < 48; seed++) {
    const length = [0, 1, 16, 32, 100, 257][seed % 6];
    const message = Buffer.alloc(length);
    for (let offset = 0; offset < length; offset += 32) hash(`message-${seed}-${offset}`).copy(message, offset);
    const {pubkey, signature} = sign(message, seed);
    assert.equal(await verifySchnorr(message, pubkey, signature), true, `valid seed ${seed}`);
    const changed = Buffer.from(signature, 'hex');
    changed[seed % changed.length] ^= 1 << (seed % 8);
    assert.equal(await verifySchnorr(message, pubkey, changed.toString('hex')), false, `signature seed ${seed}`);
    assert.equal(await verifySchnorr(Buffer.concat([message, Buffer.from([0])]), pubkey, signature), false, `message seed ${seed}`);
    assert.equal(await verifySchnorr(message, sign(message, seed + 1000).pubkey, signature), false, `key seed ${seed}`);
  }
});

test('Full event verification retains the content hash and signature checks', async () => {
  const seed = 314;
  const event = {pubkey: sign(Buffer.alloc(0), seed).pubkey, created_at: 1700000000,
    kind: 1, tags: [['t', '利根川'], ['emoji', '🐈']], content: '署名検証\nhttps://example.com/?a=1&b=2'};
  const digest = hash(JSON.stringify([0, event.pubkey, event.created_at, event.kind, event.tags, event.content]));
  event.id = digest.toString('hex');
  event.sig = sign(digest, seed).signature;
  assert.equal(await eventHash(event), event.id);
  assert.equal(await verifyEvent(event), true);
  assert.equal(await verifyEvent({...event, content: event.content + 'x'}), false);
  const forged = {...event, content: '別の本文'};
  forged.id = await eventHash(forged);
  assert.equal(await verifyEvent(forged), false, 'updating the hash does not bypass the signature');
});

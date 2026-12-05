import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {AUTHOR, RELAY, POST_KINDS} from '../js/core/config.js';

const root = fileURLToPath(new URL('..', import.meta.url));
async function files(directory) {
  const out = [];
  for (const entry of await fs.readdir(directory, {withFileTypes:true})) {
    if (['dist', 'node_modules', '.git', '.openai'].includes(entry.name)) continue;
    const location = path.join(directory, entry.name);
    if (entry.isDirectory()) out.push(...await files(location));
    else out.push(location);
  }
  return out;
}
let count = 0;
for (const filename of await files(root)) {
  if (!/\.(?:js|mjs)$/.test(filename)) continue;
  const result = spawnSync(process.execPath, ['--check', filename], {encoding:'utf8'});
  if (result.status !== 0) throw new Error(result.stderr || `${filename}: syntax check failed`);
  const source = await fs.readFile(filename, 'utf8');
  for (const match of source.matchAll(/(?:from\s+|import\s*)['"]([^'"]+)['"]/g)) {
    if (!match[1].startsWith('.')) continue;
    await fs.access(path.resolve(path.dirname(filename), match[1].split('?')[0]));
  }
  count++;
}
assert.equal(AUTHOR, '125d1270811ffb7d9a4ac82a8689780bde22ab9f79e608df23a11683eee5d960');
assert.equal(RELAY, 'wss://relay-jp.nostr.wirednet.jp/');
assert.deepEqual(POST_KINDS, [1]);
const index = await fs.readFile(path.join(root, 'index.html'), 'utf8');
const connectSrc = index.match(/connect-src\s+([^;"]+)/)?.[1];
assert.ok(connectSrc?.split(/\s+/).includes(new URL(RELAY).origin), 'Static CSP must permit the configured relay');
for (const filename of await files(path.join(root, 'js'))) {
  const source = await fs.readFile(filename, 'utf8');
  assert.doesNotMatch(source, /localStorage|sessionStorage|indexedDB|window\.nostr|navigator\.serviceWorker/);
}
console.log(`${count} JavaScript modules checked; fixed author/relay and no persistent browser storage.`);

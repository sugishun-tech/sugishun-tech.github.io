import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { AUTHOR, RELAY, LIMITS } from '../js/core/config.js';
import { RelayReader } from '../js/network/relay.js';
import { sortEvents } from '../js/core/utils.js';
import { fetchSnapshot, validateSnapshot } from './lib/snapshot.mjs';
import { normalizeSiteURL, paginatePosts, renderDocument, renderRSS, renderSitemap, archivePath } from './lib/templates.mjs';

const projectRoot = path.resolve(fileURLToPath(new URL('..', import.meta.url)));

export function parseArguments(argv) {
  const result = {offline: false, events: null, siteUrl: undefined, help: false};
  for (let index = 0; index < argv.length; index++) {
    const flag = argv[index];
    if (flag === '--offline') result.offline = true;
    else if (flag === '--help' || flag === '-h') result.help = true;
    else if (flag === '--events' || flag === '--site-url') {
      const value = argv[++index];
      if (!value || value.startsWith('--')) throw new Error(`${flag}の値が必要です`);
      result[flag === '--events' ? 'events' : 'siteUrl'] = value;
    } else throw new Error(`未対応のオプション: ${flag}`);
  }
  if (result.offline && result.events) throw new Error('--offlineと--eventsは同時に指定できません');
  return result;
}

/** Rendering accepts already validated events. The CLI validates all imports. */
export function* siteFiles(events, {siteUrl = '', pageSize = 30, noindex = false, fetchedAt = null, mode = 'live'} = {}) {
  const ordered = sortEvents(events), pages = paginatePosts(ordered, pageSize);
  for (let index = 0; index < pages.length; index++) {
    const pageNumber = index + 1, route = archivePath(pageNumber), basePath = index ? '../../' : './';
    yield [route + 'index.html', renderDocument({siteUrl, path: route, basePath, events: pages[index], pageNumber, pageCount: pages.length, noindex})];
  }
  for (const event of ordered) {
    const route = `posts/${event.id}/`;
    yield [route + 'index.html', renderDocument({siteUrl, path: route, basePath: '../../', events: [event], page: 'post', noindex})];
  }
  const absoluteBase = siteUrl ? new URL(siteUrl).pathname : '/';
  yield ['404.html', renderDocument({siteUrl, basePath: absoluteBase, error: true, noindex: true})];
  yield ['.nojekyll', ''];
  yield ['robots.txt', siteUrl && !noindex ? `User-agent: *\nAllow: /\nSitemap: ${siteUrl}sitemap.xml\n` : 'User-agent: *\nDisallow: /\n'];
  yield ['sitemap.xml', renderSitemap(noindex ? '' : siteUrl, ordered, pages)];
  yield ['feed.xml', renderRSS(siteUrl, ordered)];
  yield ['build-info.json', JSON.stringify({name: 'tonegawa', mode, complete: mode !== 'offline', fetchedAt,
    posts: ordered.length, pages: pages.length, siteUrl, relay: RELAY, author: AUTHOR}, null, 2) + '\n'];
}

export async function writeSite(events, options, {root = projectRoot, output = path.join(root, 'dist')} = {}) {
  const staging = await fs.mkdtemp(path.join(root, '.tonegawa-dist-'));
  const backup = path.join(root, `.tonegawa-previous-${process.pid}-${Date.now()}`);
  let movedOld = false;
  try {
    for (const item of ['assets', 'js']) await fs.cp(path.join(root, item), path.join(staging, item), {recursive: true});
    await fs.copyFile(path.join(root, 'LICENSE'), path.join(staging, 'LICENSE'));
    let fileCount = 0;
    const batch = [];
    const flush = async () => {
      // A bounded batch overlaps independent filesystem writes without
      // keeping every rendered document in memory. Wait for all operations
      // before cleanup if one fails, so none can recreate the staging tree.
      const results = await Promise.allSettled(batch.splice(0).map(async ([relative, contents]) => {
        const filename = path.join(staging, relative);
        await fs.mkdir(path.dirname(filename), {recursive: true});
        await fs.writeFile(filename, contents);
      }));
      const failed = results.find(result => result.status === 'rejected');
      if (failed) throw failed.reason;
    };
    for (const [relative, contents] of siteFiles(events, options)) {
      batch.push([relative, contents]);
      if (batch.length === 8) await flush();
      fileCount++;
    }
    if (batch.length) await flush();
    try { await fs.rename(output, backup); movedOld = true; }
    catch (error) { if (error.code !== 'ENOENT') throw error; }
    try { await fs.rename(staging, output); }
    catch (error) { if (movedOld) { await fs.rename(backup, output); movedOld = false; } throw error; }
    if (movedOld) await fs.rm(backup, {recursive: true, force: true});
    return {output, files: fileCount};
  } catch (error) {
    await fs.rm(staging, {recursive: true, force: true});
    throw error;
  }
}

export async function main(argv = process.argv.slice(2)) {
  const options = parseArguments(argv);
  if (options.help) {
    console.log('Usage: node scripts/build.mjs [--site-url https://host/path/] [--events signed-events.json | --offline]\nDefault: read a complete, verified snapshot from the fixed relay and write dist/.\n--offline: explicit empty, noindex preview; never used by the Pages workflow.');
    return;
  }
  const config = JSON.parse(await fs.readFile(path.join(projectRoot, 'site.config.json'), 'utf8'));
  const siteUrl = normalizeSiteURL(options.siteUrl ?? process.env.SITE_URL ?? config.siteUrl ?? '');
  const maxPosts = config.maxPosts ?? 20000, pageSize = config.pageSize ?? 30;
  if (!Number.isSafeInteger(maxPosts) || maxPosts < 1 || maxPosts > 45000) throw new Error('maxPostsは1〜45000の整数にしてください');
  if (!Number.isSafeInteger(pageSize) || pageSize < 1 || pageSize > 30) throw new Error('pageSizeは1〜30の整数にしてください');
  if (process.env.GITHUB_ACTIONS === 'true' && (!siteUrl || options.offline)) {
    throw new Error('GitHub Actions公開にはSITE_URLと実投稿のビルドが必要です。空のプレビューは公開しません');
  }
  let events = [], fetchedAt = null, mode = 'offline', queries = 0;
  if (options.events) {
    events = await validateSnapshot(JSON.parse(await fs.readFile(path.resolve(options.events), 'utf8')), {maxPosts});
    fetchedAt = Math.floor(Date.now() / 1000); mode = 'import';
  } else if (!options.offline) {
    const reader = new RelayReader({connectionTimeout: 15000, timeout: 20000});
    try {
      const snapshot = await fetchSnapshot(reader, {pageSize: config.snapshotPageSize ?? LIMITS.relayMaxLimit, maxPosts});
      ({events, fetchedAt, queries} = snapshot); mode = 'live';
      if (!events.length) throw new Error('投稿が0件だったため自動公開を中止しました。リレーの状態を確認してください');
    } finally { reader.dispose(); }
  }
  const noindex = !siteUrl || options.offline;
  const result = await writeSite(events, {siteUrl, pageSize, noindex, fetchedAt, mode});
  console.log(`Built ${events.length} verified posts into ${result.files} files in dist/ (${mode}${queries ? `, ${queries} relay requests` : ''}).`);
  if (noindex) console.log('This output is noindex. Configure SITE_URL and build live data for production.');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(error => { console.error(`Build failed: ${error.message}`); process.exitCode = 1; });
}

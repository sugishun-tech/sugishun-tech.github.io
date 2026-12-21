// SPDX-License-Identifier: GPL-3.0-or-later
// Node >= 22.12: node --test tests/filtering.mjs
// Optional differential benchmark, using a trusted copy of the original:
// UBO_SRC=../ublock/src VBLOCK_BENCH=1 node --test tests/filtering.mjs
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { test } from 'node:test';
import { pathToFileURL } from 'node:url';
import { runInNewContext } from 'node:vm';

const source = new URL('../extension/', import.meta.url);
const read = file => readFileSync(new URL(file, source), 'utf8');
const upstream = process.env.UBO_SRC;
const bench = process.env.VBLOCK_BENCH === '1';
globalThis.self = globalThis;

import { compare, compile, context, field, load, x, y } from './trace.mjs';

const current = await load(source);

test('tab and document domains are independent', () => {
    const c = context(current).setDocDomain('document.test').setTabDomain('tab.test');
    assert.equal(c.getDocDomain(), 'document.test');
    assert.equal(c.getTabDomain(), 'tab.test');
});

test('header / responseheader and requestheader are distinct, including combined rules', () => {
    const engine = compile(current, [
        '||cdn.test/one$header=x-mode:x',
        '||cdn.test/two$requestheader=x-mode:x',
        '||cdn.test/three$requestheader=x-mode:y,responseheader=x-mode:x',
        '||cdn.test/four$header=x-mode',
        '@@||cdn.test/four$header=x-mode:x',
        '||cdn.test/five$header=x-mode,important',
        '@@||cdn.test/five',
    ]);
    const match = (path, res, req) => engine.matchHeaders(context(current, path), res, req);
    assert.equal(match('one', x, y), 1);
    assert.equal(match('one', [], x), 0);
    assert.equal(match('two', x, []), 0);
    assert.equal(match('two', y, x), 1);
    assert.equal(match('three', x, y), 1);
    assert.equal(match('three', y, x), 0);
    assert.equal(match('four', x, []), 2);
    assert.equal(match('four', y, []), 1);
    assert.equal(match('five', x, []), 1);
    assert.equal(match('five', [], []), 0);
});

test('compiled negative header tests survive serialization', async () => {
    const original = compile(current, [
        '||cdn.test/one$script,header=x-mode:~x',
        '||cdn.test/two$script,requestheader=x-mode:~/^z/i',
    ]);
    const restored = new current.StaticNetFilteringEngine();
    assert.equal(await restored.fromSelfie(structuredClone(await original.toSelfie())), true);
    for ( const engine of [ original, restored ] ) {
        const one = context(current, 'one');
        assert.equal(engine.matchHeaders(one, x, []), 0);
        assert.equal(engine.matchHeaders(one, y, []), 1);
        assert.match(engine.toLogData().raw, /x-mode:~x/);
        assert.equal(engine.matchHeaders(one, [], []), 1);
        const two = context(current, 'two');
        assert.equal(engine.matchHeaders(two, x, field('Zinc')), 0);
        assert.equal(engine.matchHeaders(two, [], x), 1);
    }
});

test('no header reads on an unmatched URL and no state retained after errors', () => {
    const engine = compile(current, [ '||cdn.test/yes$script,header=x-mode' ]);
    const bad = [];
    Object.defineProperty(bad, 0, { get() { throw Error('header access'); } });
    assert.equal(engine.matchHeaders(context(current, 'no'), bad, bad), 0);
    const yes = context(current, 'yes');
    assert.throws(() => engine.matchHeaders(yes, bad, []), /header access/);
    assert.equal(engine.matchHeaders(yes, x, []), 1);
    assert.equal(engine.matchHeaders(yes, [], []), 0);
});

test('the same URL is retokenized after replacing rules', () => {
    const c = context(current, 'newTokenHere.png');
    const engine = compile(current, [ '/irrelevant/' ]);
    assert.equal(engine.matchRequest(c), 0);
    engine.reset();
    compile(current, [ '/newTokenHere.png$script' ], engine);
    assert.equal(engine.matchRequest(c), 1);
});

test('session URL rules are isolated, inherited rules stay inherited', () => {
    const permanent = new current.DynamicURLRuleFiltering();
    const session = new current.DynamicURLRuleFiltering();
    const host = 'example.com', url = 'https://cdn.test/', type = 'script';
    permanent.setRule(host, url, type, 2);
    session.assign(permanent);
    session.setRule(host, url, type, 1);
    assert.equal(permanent.mustAllowCellZ(host, url, type), true);
    assert.equal(session.mustAllowCellZ(host, url, type), false);
    permanent.copyRules(session, host, [url], type);
    assert.equal(permanent.evaluateZ(host, url, type), 1);
    session.setRule(host, url, type, 2);
    permanent.copyRules(session, host, [url+'child'], type);
    assert.equal(permanent.evaluateZ(host, url+'child', type), 1);
});

test('persisting an unchanged temporary rule writes the permanent URL store once', () => {
    const permanentURLFiltering = new current.DynamicURLRuleFiltering();
    const sessionURLFiltering = new current.DynamicURLRuleFiltering();
    let writes = 0;
    const µb = { savePermanentURLFilteringRules() { writes++; } };
    const method = read('js/ublock.js').match(/µb\.toggleURLFilteringRule = function[\s\S]+?\n};/);
    runInNewContext(method[0], {
        µb, permanentURLFiltering, sessionURLFiltering,
        cosmeticFilteringEngine: { removeFromSelectorCache() {} },
    });
    const rule = { context: 'example.com', url: 'https://cdn.test/', type: 'script', action: 1 };
    µb.toggleURLFilteringRule(rule);
    assert.equal(writes, 0);
    µb.toggleURLFilteringRule({ ...rule, persist: true });
    µb.toggleURLFilteringRule({ ...rule, persist: true });
    assert.equal(writes, 1);
    assert.equal(permanentURLFiltering.toString(), 'example.com https://cdn.test/ script block');
});

test('local list network decisions and header rules', { skip: !bench && !upstream }, async t => {
    const libraries = [current];
    if ( upstream ) {
        libraries.unshift(await load(pathToFileURL(resolve(upstream) + '/')));
    }
    compare(libraries, read, bench, message => t.diagnostic(message));
});

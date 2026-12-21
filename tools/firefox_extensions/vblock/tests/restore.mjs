// SPDX-License-Identifier: GPL-3.0-or-later
// Run with node --test tests/restore.mjs.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';

// Treat the WebExtension source as an ES module even with older Debian Node.js.
const file = new URL('../extension/js/settings-backup.js', import.meta.url);
const source = await readFile(file, 'utf8');
const { prepareRestore, isBackup } = await import(
    'data:text/javascript;charset=utf-8,' + encodeURIComponent(source)
);

const core = {
    userSettingsDefault: {
        advancedUserEnabled: false, autoUpdate: true, largeMediaSize: 50,
        externalLists: '', importedLists: [], uiTheme: 'auto', userFiltersTrusted: false,
    },
    hiddenSettingsDefault: {
        dnsCacheTTL: 600, popupFontSize: 'unset', differentialUpdate: true,
    },
    hiddenSettingsFromString(raw) {
        return raw === 'dnsCacheTTL 42' ? { dnsCacheTTL: 42 } : {};
    },
    userFiltersPath: 'user-filters',
};
const parse = data => prepareRestore(data, core, version =>
    version === '1.10.0' ? 1010000000 : 1077005009
);
const url = 'https://example.org/custom.txt';
const backup = {
    timeStamp: 1712345678901,
    version: '1.77.5b9',
    userSettings: {
        advancedUserEnabled: true, autoUpdate: false, uiTheme: 'dark',
        largeMediaSize: 0, externalLists: url, importedLists: [url],
    },
    hiddenSettings: { popupFontSize: '16px', differentialUpdate: false },
    selectedFilterLists: ['user-filters', 'easyprivacy', url],
    whitelist: ['moz-extension-scheme', 'example.com', '# テスト'],
    dynamicFilteringString: '* * 3p-script block',
    urlFilteringString: 'example.org https://example.org/ads script block',
    hostnameSwitchesString: 'no-popups: example.org true',
    userFilters: ['! テスト', '', '||example.net^', 'example.org##.ad', ''],
};

test('current uBO backup preserves settings, rules, selected lists, and exact lines', () => {
    const original = structuredClone(backup);
    assert.equal(isBackup(backup), true);
    assert.deepEqual(parse(backup), {
        ...backup.userSettings,
        hiddenSettings: backup.hiddenSettings,
        selectedFilterLists: backup.selectedFilterLists,
        netWhitelist: backup.whitelist,
        dynamicFilteringString: backup.dynamicFilteringString,
        urlFilteringString: backup.urlFilteringString,
        hostnameSwitchesString: backup.hostnameSwitchesString,
        'user-filters': '! テスト\n\n||example.net^\nexample.org##.ad\n',
    });
    assert.deepEqual(backup, original);
});

test('empty selections and explicit false values survive; defaults remain implicit', () => {
    const result = parse({
        ...backup, userSettings: { autoUpdate: false, uiTheme: 'auto' },
        hiddenSettings: { dnsCacheTTL: 600 }, whitelist: [], userFilters: '',
        selectedFilterLists: [],
    });
    assert.deepEqual(result.selectedFilterLists, []);
    assert.deepEqual(result.netWhitelist, []);
    assert.deepEqual(result.hiddenSettings, {});
    assert.equal(result.autoUpdate, false);
    assert.equal(Object.hasOwn(result, 'uiTheme'), false);
    assert.equal(result['user-filters'], '');
});

test('legacy uBO path IDs, string filters, settings, whitelist and disabled lists', () => {
    const legacy = {
        version: '1.10.0',
        userSettings: { externalLists: [url] },
        hiddenSettingsString: 'dnsCacheTTL 42',
        netWhitelist: '# old\r\nexample.com',
        userFilters: '||example.com^\n',
        filterLists: {
            'assets/user/filters.txt': {},
            'assets/ublock/filters.txt': { off: false },
            'assets/ublock/privacy.txt': { off: true },
            'assets/thirdparties/easylist-downloads.adblockplus.org/easylist.txt': {},
            [url]: { off: false },
        },
    };
    const result = parse(legacy);
    assert.deepEqual(result.selectedFilterLists, ['user-filters', 'ublock-filters', 'easylist', url]);
    assert.deepEqual(result.netWhitelist, ['# old', 'example.com']);
    assert.deepEqual(result.hiddenSettings, { dnsCacheTTL: 42 });
    assert.equal(result.externalLists, url);
    assert.equal(result['user-filters'], legacy.userFilters);
    assert.equal(result.hostnameSwitchesString.trim(), 'no-csp-reports: * true');
});

test('top-level external lists, duplicate lists and modern format precedence', () => {
    const result = parse({
        ...backup, userSettings: {}, externalLists: [url, url + '?v=2'],
        selectedFilterLists: ['easylist', 'easylist'], filterLists: { easyprivacy: {} },
    });
    assert.deepEqual(result.selectedFilterLists, ['easylist']);
    assert.equal(result.externalLists, url + '\n' + url + '?v=2');
});

test('ignored and retired properties cannot write internal storage keys', () => {
    const result = parse({
        ...backup,
        userSettings: JSON.parse('{"__proto__":{"v":1},"assetSourceRegistry":{},"version":"0","localStorage":{},"autoUpdate":false}'),
        hiddenSettings: { unrecognized: true },
    });
    assert.equal(Object.getPrototypeOf(result), Object.prototype);
    assert.deepEqual(result.hiddenSettings, {});
    assert.equal(result.autoUpdate, false);
    for ( const key of ['__proto__', 'assetSourceRegistry', 'version', 'localStorage'] ) {
        assert.equal(Object.hasOwn(result, key), false);
    }
});

test('reject malformed imports before restore mutates live data', () => {
    for ( const value of [null, [], false, {}, ''] ) {
        assert.equal(parse(value), undefined);
    }
    for ( const bad of [
        { userSettings: null }, { userSettings: [] }, { userSettings: { uiTheme: [] } },
        { userSettings: { importedLists: [null] } }, { userSettings: { autoUpdate: 'yes' } },
        { userSettings: { externalLists: [[]] } }, { userSettings: { largeMediaSize: Infinity } },
        { whitelist: [null] }, { version: 10 }, { timeStamp: NaN }, { timeStamp: {} },
        { selectedFilterLists: [1] }, { selectedFilterLists: ['__proto__'] },
        { selectedFilterLists: undefined, filterLists: { easylist: null } },
        { selectedFilterLists: undefined, filterLists: { easylist: { off: 'false' } } },
        { userFilters: null }, { userFilters: undefined }, { userFilters: [true] },
        { hiddenSettings: [] }, { hiddenSettings: { popupFontSize: 15 } },
        { hiddenSettingsString: {} }, { dynamicFilteringString: false },
        { urlFilteringString: [] }, { hostnameSwitchesString: {} },
    ] ) {
        assert.equal(parse({ ...backup, ...bad }), undefined, JSON.stringify(bad));
    }
});

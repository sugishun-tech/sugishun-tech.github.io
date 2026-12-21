// SPDX-License-Identifier: GPL-3.0-or-later
// vBlock • Firefox settings import, 2026-12-11
// Legacy list aliases from uBlock Origin 1.14.0, src/js/assets.js
// Copyright (C) 2014-present Raymond Hill and contributors.

// Loaded only when restoring. Everything here runs before any storage write.
const record = value => value !== null && typeof value === 'object' &&
    Array.isArray(value) === false;
const string = value => typeof value === 'string';
const lines = value => Array.isArray(value) && value.every(string);
const optionalString = value => value === undefined || string(value);

export function isBackup(data) {
    if ( record(data) === false || record(data.userSettings) === false ) {
        return false;
    }
    if ( string(data.userFilters) === false && lines(data.userFilters) === false ) {
        return false;
    }
    if ( data.whitelist === undefined
        ? string(data.netWhitelist) === false
        : lines(data.whitelist) === false
    ) { return false; }
    if ( data.selectedFilterLists !== undefined ) {
        if ( lines(data.selectedFilterLists) === false ) { return false; }
    } else {
        if ( record(data.filterLists) === false ) { return false; }
        for ( const entry of Object.values(data.filterLists) ) {
            if ( record(entry) === false ) { return false; }
            if ( entry.off !== undefined && typeof entry.off !== 'boolean' ) {
                return false;
            }
        }
    }
    return (data.timeStamp === undefined ||
            Number.isFinite(data.timeStamp) && Math.abs(data.timeStamp) <= 8640000000000000) &&
        optionalString(data.version) &&
        optionalString(data.dynamicFilteringString) &&
        optionalString(data.urlFilteringString) &&
        optionalString(data.hostnameSwitchesString) &&
        optionalString(data.hiddenSettingsString) &&
        (data.hiddenSettings === undefined || record(data.hiddenSettings));
}

// Older uBO backups used asset paths/URLs as keys, including disabled
// entries. These are identifiers, never remote locations to fetch.
function legacySelection(entries) {
    const aliases = {
        'assets/user/filters.txt': 'user-filters',
        'assets/ublock/filters.txt': 'ublock-filters',
        'assets/ublock/privacy.txt': 'ublock-privacy',
        'assets/ublock/unbreak.txt': 'ublock-unbreak',
        'assets/ublock/badware.txt': 'ublock-badware',
        'assets/ublock/experimental.txt': 'ublock-experimental',
        'https://easylist-downloads.adblockplus.org/easylistchina.txt': 'CHN-0',
        'https://easylist-downloads.adblockplus.org/easylistgermany.txt': 'DEU-0',
        'assets/thirdparties/easylist-downloads.adblockplus.org/easylist.txt': 'easylist',
        'assets/thirdparties/easylist-downloads.adblockplus.org/easyprivacy.txt': 'easyprivacy',
        'https://easylist-downloads.adblockplus.org/fanboy-social.txt': 'fanboy-social',
        'https://easylist-downloads.adblockplus.org/liste_fr.txt': 'FRA-0',
        'http://adblock.gardar.net/is.abp.txt': 'ISL-0',
        'https://easylist-downloads.adblockplus.org/easylistitaly.txt': 'ITA-0',
        'https://easylist-downloads.adblockplus.org/advblock.txt': 'RUS-0',
        'https://easylist-downloads.adblockplus.org/bitblock.txt': 'RUS-1',
        'https://easylist-downloads.adblockplus.org/easylistdutch.txt': 'NLD-0',
        'https://notabug.org/latvian-list/adblock-latvian/raw/master/lists/latvian-list.txt': 'LVA-0',
        'http://adblock.ee/list.php': 'EST-0',
        'https://www.certyficate.it/adblock/adblock.txt': 'POL-0',
        'https://raw.githubusercontent.com/MajkiIT/polish-ads-filter/master/polish-adblock-filters/adblock.txt': 'POL-0',
        'http://adb.juvander.net/Finland_adb.txt': 'FIN-0',
        'https://raw.githubusercontent.com/yous/YousList/master/youslist.txt': 'KOR-1',
        'https://raw.githubusercontent.com/heradhis/indonesianadblockrules/master/subscriptions/abpindo.txt': 'IDN-0',
        'https://raw.githubusercontent.com/ABPindo/indonesianadblockrules/master/subscriptions/abpindo.txt': 'IDN-0',
        'https://easylist-downloads.adblockplus.org/Liste_AR.txt': 'ara-0',
        'http://margevicius.lt/easylistlithuania.txt': 'LTU-0',
        'assets/thirdparties/pgl.yoyo.org/as/serverlist': 'plowe-0',
        'https://raw.githubusercontent.com/easylist/EasyListHebrew/master/EasyListHebrew.txt': 'ISR-0',
        'https://raw.githubusercontent.com/szpeter80/hufilter/master/hufilter.txt': 'HUN-0',
        'https://raw.githubusercontent.com/tomasko126/easylistczechandslovak/master/filters.txt': 'CZE-0',
        'http://someonewhocares.org/hosts/hosts': 'dpollock-0',
        'http://stanev.org/abp/adblock_bg.txt': 'BGR-0',
        'https://www.fanboy.co.nz/fanboy-antifacebook.txt': 'fanboy-thirdparty_social',
        'https://easylist-downloads.adblockplus.org/easylistspanish.txt': 'spa-0',
        'https://filters.adtidy.org/extension/chromium/filters/13.txt': 'TUR-0',
        'https://adguard.com/filter-rules.html?id=13': 'TUR-0',
        'https://www.void.gr/kargig/void-gr-filters.txt': 'GRC-0',
        'https://raw.githubusercontent.com/betterwebleon/slovenian-list/master/filters.txt': 'SVN-0',
    };
    const selected = [];
    for ( const [ key, value ] of Object.entries(entries) ) {
        if ( value.off === true ) { continue; }
        selected.push(Object.hasOwn(aliases, key) ? aliases[key] : key);
    }
    return selected;
}

// Only recognized keys are copied. uBO stores ordinary preferences at the
// top level, so accepting arbitrary keys would also overwrite internal state.
function readSettings(settings, defaults) {
    const out = {};
    for ( const key of Object.keys(defaults) ) {
        if ( Object.hasOwn(settings, key) === false ) { continue; }
        const expected = defaults[key];
        const value = settings[key];
        if ( value === expected ) { continue; }
        if ( Array.isArray(expected) ) {
            if ( lines(value) === false ) { return; }
        } else if ( typeof value !== typeof expected ) {
            return;
        } else if ( typeof value === 'number' && Number.isFinite(value) === false ) {
            return;
        }
        out[key] = value;
    }
    return out;
}

export function prepareRestore(data, core, intFromVersion) {
    if ( isBackup(data) === false ) { return; }

    const userSettings = { ...data.userSettings };
    if ( userSettings.externalLists === undefined && data.externalLists !== undefined ) {
        userSettings.externalLists = data.externalLists;
    }
    if ( Array.isArray(userSettings.externalLists) ) {
        if ( lines(userSettings.externalLists) === false ) { return; }
        userSettings.externalLists = userSettings.externalLists.join('\n');
    }
    if ( lines(userSettings.importedLists) && userSettings.importedLists.length > 0 ) {
        userSettings.externalLists = userSettings.importedLists.join('\n');
    }
    const settings = readSettings(userSettings, core.userSettingsDefault);
    if ( settings === undefined ) { return; }
    const hiddenSettings = readSettings(
        data.hiddenSettings ?? core.hiddenSettingsFromString(data.hiddenSettingsString || ''),
        core.hiddenSettingsDefault
    );
    if ( hiddenSettings === undefined ) { return; }

    const selected = data.selectedFilterLists ?? legacySelection(data.filterLists);
    if ( selected.some(key => key === '' || Object.hasOwn(Object.prototype, key)) ) {
        return;
    }
    let switches = data.hostnameSwitchesString ?? '';
    // Same Firefox migration as uBO, including old Chromium backups.
    if ( data.version && intFromVersion(data.version) <= 1031003011 ) {
        switches += '\nno-csp-reports: * true';
    }
    return {
        ...settings,
        hiddenSettings,
        netWhitelist: data.whitelist ?? data.netWhitelist.split(/\r?\n/),
        selectedFilterLists: Array.from(new Set(selected)),
        dynamicFilteringString: data.dynamicFilteringString ?? '',
        urlFilteringString: data.urlFilteringString ?? '',
        hostnameSwitchesString: switches,
        [core.userFiltersPath]: string(data.userFilters)
            ? data.userFilters
            : data.userFilters.join('\n'),
    };
}

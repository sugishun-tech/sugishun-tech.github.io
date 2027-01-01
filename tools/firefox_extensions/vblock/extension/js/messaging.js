/*******************************************************************************

    uBlock Origin - a comprehensive, efficient content blocker
    Copyright (C) 2014-present Raymond Hill

    This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with this program.  If not, see {http://www.gnu.org/licenses/}.

    Home: https://github.com/gorhill/uBlock
*/

import * as frameManager from './vapi-contexts.js';
import * as sfp from './static-filtering-parser.js';

import {
    domainFromHostname,
    domainFromURI,
    hostnameFromURI,
    isNetworkURI,
} from './uri-utils.js';

import {
    permanentFirewall,
    permanentSwitches,
    permanentURLFiltering,
    sessionFirewall,
    sessionSwitches,
    sessionURLFiltering,
} from './filtering-engines.js';

import cacheStorage from './cachestorage.js';
import cosmeticFilteringEngine from './cosmetic-filtering.js';
import { filteringBehaviorChanged } from './broadcast.js';
import { getTrustedTokens } from './trusted-tokens.js';
import { i18n$ } from './i18n.js';
import io from './assets.js';
import logger from './logger.js';
import publicSuffixList from './publicsuffix.js';
import punycode from '../lib/punycode.js';
import { redirectEngine } from './redirect-engine.js';
import scriptletFilteringEngine from './scriptlet-filtering.js';
import { staticFilteringReverseLookup } from './reverselookup.js';
import webRequest from './traffic.js';
import µb from './background.js';

/******************************************************************************/

// https://github.com/uBlockOrigin/uBlock-issues/issues/710
//   Listeners have a name and a "privileged" status.
//   The nameless default handler is always deemed "privileged".
//   Messages from privileged ports must never relayed to listeners
//   which are not privileged.

/******************************************************************************/
/******************************************************************************/

const browser = globalThis.browser ?? globalThis.chrome;

// Default handler
//      privileged

{
// >>>>> start of local scope

function clickToLoad(request, sender) {
    const { tabId, frameId } = sender;
    if ( tabId === undefined || frameId === undefined ) { return false; }
    const pageStore = µb.pageStoreFromTabId(tabId);
    if ( pageStore === null ) { return false; }
    pageStore.clickToLoad(frameId, request.frameURL);
    return true;
}

function getDomainNames(targets) {
    return targets.map(target => {
        if ( typeof target !== 'string' ) { return ''; }
        return target.indexOf('/') !== -1
            ? domainFromURI(target) || ''
            : domainFromHostname(target) || target;
    });
}

async function onMessage(request, sender) {
    switch ( request.what ) {
    case 'getAssetContent': {
        if ( !Object.hasOwn(µb.availableFilterLists, request.url) ) {
            return { content: '' };
        }
        const result = await io.get(request.url, {
            dontCache: true,
            needSourceURL: true,
        });
        result.trustedSource = µb.isTrustedList(result.assetKey);
        return result;
    }

    case 'listsFromNetFilter':
        return staticFilteringReverseLookup.fromNetFilter(request.rawFilter);

    case 'listsFromCosmeticFilter':
        return staticFilteringReverseLookup.fromExtendedFilter(request);

    case 'reloadAllFilters':
        await µb.loadFilterLists();
        return true;

    case 'scriptlet': {
        if ( request.scriptlet !== 'dom-inspector' ) { return; }
        return vAPI.tabs.executeScript(request.tabId, {
            file: `/js/scriptlets/${request.scriptlet}.js`
        });
    }

    case 'applyFilterListSelection':
        await µb.applyFilterListSelection(request);
        return true;

    case 'clickToLoad':
        return clickToLoad(request, sender);

    case 'createUserFilter':
        µb.createUserFilters(request);
        break;

    case 'getDomainNames':
        return getDomainNames(request.targets);

    case 'getTrustedTokens':
        return Array.from(getTrustedTokens());

    case 'getWhitelist':
        return {
            whitelist: µb.trustedSites.toLines(),
            whitelistDefault: µb.defaultTrustedSiteDirectives,
        };

    case 'launchElementPicker':
        // Launched from some auxiliary pages, clear context menu coords.
        µb.epickerArgs.mouse = false;
        µb.elementPickerExec(request.tabId, 0, request.targetURL, request.zap);
        break;

    case 'loggerDisabled':
        µb.clearInMemoryFilters();
        break;

    case 'gotoURL':
        µb.openNewTab(request.details);
        break;

    // https://github.com/uBlockOrigin/uBlock-issues/issues/1954
    //   In case of document-blocked page, navigate to blocked URL instead
    //   of forcing a reload.
    case 'reloadTab': {
        if ( request.tabId === frameManager.TAB_ID_NONE ) { break; }
        const { tabId, bypassCache, url, select } = request;
        const tab = await vAPI.tabs.get(tabId);
        if ( url && tab && url !== tab.url ) {
            vAPI.tabs.replace(tabId, url);
        } else {
            vAPI.tabs.reload(tabId, bypassCache === true);
        }
        if ( select && vAPI.tabs.select ) {
            vAPI.tabs.select(tabId);
        }
        break;
    }
    case 'setWhitelist':
        µb.trustedSites.fromText(request.whitelist);
        µb.saveWhitelist();
        filteringBehaviorChanged();
        break;

    case 'toggleHostnameSwitch':
        µb.toggleHostnameSwitch(request);
        break;

    case 'uiAccentStylesheet':
        µb.uiAccentStylesheet = request.stylesheet;
        break;

    case 'uiStyles':
        return {
            uiAccentCustom: µb.userSettings.uiAccentCustom,
            uiAccentCustom0: µb.userSettings.uiAccentCustom0,
            uiAccentStylesheet: µb.uiAccentStylesheet,
            uiStyles: µb.hiddenSettings.uiStyles,
            uiTheme: µb.userSettings.uiTheme,
        };

    case 'userSettings': {
        const response = µb.changeUserSettings(request.name, request.value);
        if ( response instanceof Object ) {
            if ( vAPI.net.canUncloakCnames !== true ) {
                response.cnameUncloakEnabled = undefined;
            }
            response.canLeakLocalIPAddresses =
                vAPI.browserSettings.canLeakLocalIPAddresses === true;
        }
        return response;
    }

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.setup(onMessage);

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      popupPanel
//      privileged

{
// >>>>> start of local scope

function createCounts() {
    return {
        blocked: { any: 0, frame: 0, script: 0 },
        allowed: { any: 0, frame: 0, script: 0 },
    };
}

function getHostnameDict(hostnameDetailsMap, out) {
    const hnDict = Object.create(null);
    const cnMap = [];

    const createDictEntry = (domain, hostname, details) => {
        if ( details.cname ) {
            cnMap.push([ details.cname, hostname ]);
        }
        hnDict[hostname] = { domain, counts: details.counts };
    };

    for ( const hnDetails of hostnameDetailsMap.values() ) {
        const hostname = hnDetails.hostname;
        if ( hnDict[hostname] !== undefined ) { continue; }
        const domain = domainFromHostname(hostname) || hostname;
        const dnDetails =
            hostnameDetailsMap.get(domain) || { counts: createCounts() };
        if ( hnDict[domain] === undefined ) {
            createDictEntry(domain, domain, dnDetails);
        }
        if ( hostname === domain ) { continue; }
        createDictEntry(domain, hostname, hnDetails);
    }

    out.hostnameDict = hnDict;
    out.cnameMap = cnMap;
}

const firewallRuleTypes = [
    '*',
    'image',
    '3p',
    'inline-script',
    '1p-script',
    '3p-script',
    '3p-frame',
];

function getFirewallRules(src, out) {
    const ruleset = out.firewallRules = {};
    const df = sessionFirewall;

    for ( const type of firewallRuleTypes ) {
        const r = df.lookupRuleData('*', '*', type);
        if ( r === undefined ) { continue; }
        ruleset[`/ * ${type}`] = r;
    }
    if ( typeof src !== 'string' ) { return; }

    for ( const type of firewallRuleTypes ) {
        const r = df.lookupRuleData(src, '*', type);
        if ( r === undefined ) { continue; }
        ruleset[`. * ${type}`] = r;
    }

    const { hostnameDict } = out;
    for ( const des in hostnameDict ) {
        let r = df.lookupRuleData('*', des, '*');
        if ( r !== undefined ) { ruleset[`/ ${des} *`] = r; }
        r = df.lookupRuleData(src, des, '*');
        if ( r !== undefined ) { ruleset[`. ${des} *`] = r; }
    }
}

function popupDataFromTabId(tabId, tabTitle) {
    const topURL = frameManager.getTopURL(tabId) ?? 'https://behind-the-scene/';
    const normalizedURL = µb.normalizeTabURL(topURL, tabId);
    const rootHostname = hostnameFromURI(normalizedURL);
    const µbus = µb.userSettings;
    const µbhs = µb.hiddenSettings;
    const r = {
        advancedUserEnabled: µbus.advancedUserEnabled,
        appName: vAPI.app.name,
        appVersion: vAPI.app.version,
        colorBlindFriendly: µbus.colorBlindFriendly,
        cosmeticFilteringSwitch: false,
        firewallPaneMinimized: µbus.firewallPaneMinimized,
        globalAllowedRequestCount: µb.requestStats.allowedCount,
        globalBlockedRequestCount: µb.requestStats.blockedCount,
        fontSize: µbhs.popupFontSize,
        godMode: µbhs.filterAuthorMode,
        isTrustedSite: true,
        userFiltersAreEnabled: µb.userFiltersAreEnabled(),
        rawURL: topURL,
        pageURL: normalizedURL,
        pageHostname: rootHostname,
        pageDomain: domainFromHostname(rootHostname),
        popupBlockedCount: 0,
        popupPanelSections: µbus.popupPanelSections,
        popupPanelDisabledSections: µbhs.popupPanelDisabledSections,
        popupPanelLockedSections: µbhs.popupPanelLockedSections,
        popupPanelHeightMode: µbhs.popupPanelHeightMode,
        popupPanelOrientation: µbhs.popupPanelOrientation,
        tabId,
        tabTitle,
        tooltipsDisabled: µbus.tooltipsDisabled,
    };

    if ( µbhs.uiPopupConfig !== 'unset' ) {
        r.uiPopupConfig = µbhs.uiPopupConfig;
    }

    const pageStore = µb.pageStoreFromTabId(tabId);
    if ( pageStore ) {
        r.hasUnprocessedRequest = pageStore.hasUnprocessedRequest;
        r.pageCounts = pageStore.counts;
        r.isTrustedSite = pageStore.isTrusted();
        getHostnameDict(pageStore.getAllHostnameDetails(), r);
        r.contentLastModified = pageStore.contentLastModified;
        getFirewallRules(rootHostname, r);
        r.canElementPicker = isNetworkURI(r.rawURL);
        r.noPopups = sessionSwitches.evaluateZ(
            'no-popups',
            rootHostname
        );
        r.popupBlockedCount = pageStore.popupBlockedCount;
        r.noCosmeticFiltering = sessionSwitches.evaluateZ(
            'no-cosmetic-filtering',
            rootHostname
        );
        r.noLargeMedia = sessionSwitches.evaluateZ(
            'no-large-media',
            rootHostname
        );
        r.largeMediaCount = pageStore.largeMediaCount;
        r.noRemoteFonts = sessionSwitches.evaluateZ(
            'no-remote-fonts',
            rootHostname
        );
        r.remoteFontCount = pageStore.remoteFontCount;
        r.noScripting = sessionSwitches.evaluateZ(
            'no-scripting',
            rootHostname
        );
    } else {
        r.hostnameDict = {};
        getFirewallRules(undefined, r);
    }

    r.matrixIsDirty = sessionFirewall.hasSameRules(
        permanentFirewall,
        rootHostname,
        r.hostnameDict
    ) === false;
    if ( r.matrixIsDirty === false ) {
        r.matrixIsDirty = sessionSwitches.hasSameRules(
            permanentSwitches,
            rootHostname
        ) === false;
    }
    return r;
}

async function popupDataFromRequest(request) {
    if ( request.tabId ) {
        return popupDataFromTabId(request.tabId, '');
    }

    // Still no target tab id? Use currently selected tab.
    const tab = await vAPI.tabs.getCurrent();
    let tabId = '';
    let tabTitle = '';
    if ( tab instanceof Object ) {
        tabId = tab.id;
        tabTitle = tab.title || '';
    }
    return popupDataFromTabId(tabId, tabTitle);
}

async function getElementCount(tabId, what) {
    const results = await vAPI.tabs.executeScript(tabId, {
        allFrames: true,
        file: `/js/scriptlets/dom-survey-${what}.js`,
        runAt: 'document_end',
    });

    let total = 0;
    for ( const count of results ) {
        if ( typeof count !== 'number' ) { continue; }
        if ( count === -1 ) { return -1; }
        total += count;
    }

    return total;
}

async function onMessage(request) {
    switch ( request.what ) {
    case 'getHiddenElementCount':
        return getElementCount(request.tabId, 'elements');

    case 'getScriptCount':
        return getElementCount(request.tabId, 'scripts');

    case 'getPopupData':
        return popupDataFromRequest(request);

    case 'dismissUnprocessedRequest': {
        const pageStore = µb.pageStoreFromTabId(request.tabId);
        if ( pageStore === null ) { break; }
        pageStore.hasUnprocessedRequest = false;
        µb.updateToolbarIcon(request.tabId, 0b110);
        break;
    }

    case 'hasPopupContentChanged': {
        const pageStore = µb.pageStoreFromTabId(request.tabId);
        const lastModified = pageStore?.contentLastModified ?? 0;
        return lastModified !== request.contentLastModified;
    }

    case 'revertFirewallRules':
        // TODO: use Set() to message around sets of hostnames
        sessionFirewall.copyRules(
            permanentFirewall,
            request.srcHostname,
            Object.assign(Object.create(null), request.desHostnames)
        );
        sessionSwitches.copyRules(
            permanentSwitches,
            request.srcHostname
        );
        // https://github.com/gorhill/uBlock/issues/188
        cosmeticFilteringEngine.removeFromSelectorCache(
            request.srcHostname,
            'net'
        );
        µb.updateToolbarIcon(request.tabId, 0b100);
        return popupDataFromTabId(request.tabId);

    case 'saveFirewallRules':
        // TODO: use Set() to message around sets of hostnames
        if (
            permanentFirewall.copyRules(
                sessionFirewall,
                request.srcHostname,
                Object.assign(Object.create(null), request.desHostnames)
            )
        ) {
            µb.savePermanentFirewallRules();
        }
        if (
            permanentSwitches.copyRules(
                sessionSwitches,
                request.srcHostname
            )
        ) {
            µb.saveHostnameSwitches();
        }
        break;

    case 'toggleHostnameSwitch':
        µb.toggleHostnameSwitch(request);
        return popupDataFromTabId(request.tabId);

    case 'toggleFirewallRule':
        µb.toggleFirewallRule(request);
        return popupDataFromTabId(request.tabId);

    case 'toggleTrustedStatus': {
        const pageStore = µb.pageStoreFromTabId(request.tabId);
        if ( pageStore ) {
            pageStore.toggleTrustedStatus(request.url, request.scope, request.state);
            µb.updateToolbarIcon(request.tabId, 0b111);
        }
        break;
    }
    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'popupPanel',
    listener: onMessage,
    privileged: true,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      contentscript
//      unprivileged

{
// >>>>> start of local scope

async function retrieveContentScriptParameters(sender, request) {
    if ( µb.readyToFilter !== true ) { return; }
    const { tabId, frameId } = sender;
    if ( tabId === undefined || frameId === undefined ) { return; }

    const pageStore = µb.pageStoreFromTabId(tabId);
    if ( pageStore === null || pageStore.isTrusted() ) { return; }

    // A content script may not always be able to successfully look up the
    // effective context, hence in such case we try again to look up here
    // using cached information about embedded frames.
    if ( frameId !== 0 ) {
        request.url = frameManager.getEffectiveURL(tabId, frameId);
    }

    const cosmeticFiltering = pageStore.getCosmeticFiltering(frameId);
    const response = {
        collapseBlocked: µb.userSettings.collapseBlocked,
        noGenericCosmeticFiltering: cosmeticFiltering.generic !== true,
        noSpecificCosmeticFiltering: cosmeticFiltering.specific !== true,
    };

    request.tabId = tabId;
    request.frameId = frameId;
    request.hostname = hostnameFromURI(request.url);
    request.domain = domainFromHostname(request.hostname);
    request.ancestors = frameManager.getAncestors({ tabId, frameId }).map(a => {
        a.hostname = hostnameFromURI(a.url);
        a.domain = domainFromHostname(a.hostname);
    });

    const scf = response.specificCosmeticFilters =
        cosmeticFilteringEngine.retrieveSpecificSelectors(request, response);

    // The procedural filterer's code is loaded only when needed and must be
    // present before returning response to caller.
    if (
        scf.proceduralFilters.length !== 0 || (
            logger.enabled && (
                scf.convertedProceduralFilters.length !== 0 ||
                scf.exceptedFilters.length !== 0                
            )
        )
    ) {
        await vAPI.tabs.executeScript(tabId, {
            allFrames: false,
            file: '/js/contentscript-extra.js',
            frameId,
            matchAboutBlank: true,
            runAt: 'document_start',
        });
    }

    // https://github.com/NanoMeow/QuickReports/issues/6#issuecomment-414516623
    //   Inject as early as possible to make the cosmetic logger code less
    //   sensitive to the removal of DOM nodes which may match injected
    //   cosmetic filters.
    if ( logger.enabled ) {
        const filters = scriptletFilteringEngine.retrieve(request);
        if ( filters ) {
            scriptletFilteringEngine.toLogger(request, filters);
        }
        if ( cosmeticFiltering.specific || cosmeticFiltering.generic ) {
            vAPI.tabs.executeScript(tabId, {
                allFrames: false,
                file: '/js/scriptlets/cosmetic-logger.js',
                frameId,
                matchAboutBlank: true,
                runAt: 'document_start',
            });
        }
    }

    return response;
}

async function onMessage(request, sender) {
    const pageStore = µb.pageStoreFromTabId(sender.tabId);

    switch ( request.what ) {
    case 'retrieveContentScriptParameters':
        return retrieveContentScriptParameters(sender, request);

    case 'cosmeticFiltersInjected':
        cosmeticFilteringEngine.addToSelectorCache(request);
        break;

    case 'disableGenericCosmeticFilteringSurveyor':
        cosmeticFilteringEngine.disableSurveyor(request);
        break;

    case 'getCollapsibleBlockedRequests': {
        const response = {
            id: request.id,
            hash: request.hash,
            netSelectorCacheCountMax:
                cosmeticFilteringEngine.netSelectorCacheCountMax,
        };
        if ( µb.userSettings.collapseBlocked ) {
            if ( pageStore && pageStore.isNotTrusted() ) {
                pageStore.getBlockedResources(request, response);
            }
        }
        return response;
    }

    case 'maybeGoodPopup':
        µb.maybeGoodPopup.tabId = sender.tabId;
        µb.maybeGoodPopup.url = request.url;
        break;

    case 'messageToLogger':
        if ( logger.enabled !== true ) { break; }
        logger.writeOne({
            tabId: sender.tabId,
            realm: 'message',
            type: request.type || 'info',
            keywords: [ 'scriptlet' ],
            text: request.text,
        });
        break;

    case 'shouldRenderNoscriptTags': {
        if ( pageStore === null ) { break; }
        if ( µb.hiddenSettings.noScriptingCSP !== µb.hiddenSettingsDefault.noScriptingCSP ) {
            break;
        }
        const fctxt = µb.filteringContext.fromTabId(sender.tabId);
        if ( pageStore.filterScripting(fctxt) ) {
            vAPI.tabs.executeScript(sender.tabId, {
                file: '/js/scriptlets/noscript-spoof.js',
                frameId: sender.frameId,
                runAt: 'document_end',
            });
        }
        break;
    }
    case 'retrieveGenericCosmeticSelectors':
        request.tabId = sender.tabId;
        request.frameId = sender.frameId;
        return {
            result: cosmeticFilteringEngine.retrieveGenericSelectors(request),
        };

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'contentscript',
    listener: onMessage,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      elementPicker
//      unprivileged

{
// >>>>> start of local scope

// Pairing content script with extension page (picker user interface):
// 1. Content script requests pairing
// 2. Main process receives request from content script and stores data
//    required to message back content script directly
// 3. Extension page (picker user interface) requests pairing
// 4. Main process receives request from extension page: message back
//    pending content script that the extension page is paired
// 5. Content script established direct communication with extension page
//    using unique one-time pairing password
// This avoids having to rely on `onload` events to establish communication.
const contextPairing = {
    password: '',
    tabId: 0,
    frameId: 0,
    time: 0
};

async function onMessage(request, sender) {
    switch ( request.what ) {
    // The procedural filterer must be present in case the user wants to
    // type-in custom filters.
    case 'elementPickerArguments': {
        await vAPI.tabs.executeScript(sender.tabId, {
            allFrames: false,
            file: '/js/contentscript-extra.js',
            frameId: sender.frameId,
            matchAboutBlank: true,
            runAt: 'document_start',
        });
        const response = {
            target: µb.epickerArgs.target,
            mouse: µb.epickerArgs.mouse,
            zap: µb.epickerArgs.zap,
            eprom: µb.epickerArgs.eprom,
            url: `${vAPI.net.getWarURL('epicker-ui.html')}`,
        };
        µb.epickerArgs.target = '';
        return response;
    }

    case 'elementPickerPairing': {
        const now = Date.now();
        if ( request.contentScript ) {
            contextPairing.password = self.crypto.randomUUID();
            contextPairing.tabId = sender.tabId;
            contextPairing.frameId = sender.frameId;
            contextPairing.time = now;
            return { password: contextPairing.password };
        }
        const succeed = (now - contextPairing.time) < 2000;
        if ( succeed === false ) { return; }
        browser.tabs.sendMessage(contextPairing.tabId,
            { what: 'elementPickerPairing', succeed },
            { frameId: contextPairing.frameId }
        );
        return { password: contextPairing.password };
    }
    case 'elementPickerEprom':
        µb.epickerArgs.eprom = request;
        break;

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'elementPicker',
    listener: onMessage,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      dashboard
//      privileged

{
// >>>>> start of local scope

// Settings
async function getLocalData() {
    const data = Object.assign({}, µb.restoreBackupSettings);
    data.storageUsed = await µb.getBytesInUse();
    data.privacySettingsSupported = µb.privacySettingsSupported;
    return data;
}

async function backupUserData() {
    const userFilters = await µb.loadUserFilters();

    const userData = {
        timeStamp: Date.now(),
        version: vAPI.app.version,
        userSettings:
            µb.getModifiedSettings(µb.userSettings, µb.userSettingsDefault),
        selectedFilterLists: µb.selectedFilterLists,
        hiddenSettings:
            µb.getModifiedSettings(µb.hiddenSettings, µb.hiddenSettingsDefault),
        whitelist: µb.trustedSites.toLines(),
        dynamicFilteringString: permanentFirewall.toString(),
        urlFilteringString: permanentURLFiltering.toString(),
        hostnameSwitchesString: permanentSwitches.toString(),
        userFilters: userFilters.content.split('\n'),
    };

    const filename = i18n$('aboutBackupFilename')
        .replace('{{datetime}}', µb.dateNowToSensibleString())
        .replace(/ +/g, '_');
    µb.restoreBackupSettings.lastBackupFile = filename;
    µb.restoreBackupSettings.lastBackupTime = Date.now();
    await vAPI.storage.set(µb.restoreBackupSettings);

    const localData = await getLocalData();

    return { localData, userData };
}

// Prevent two dashboard tabs from resetting/restoring over each other.
let replacingSettings = false;

async function replaceUserData(request) {
    if ( replacingSettings ) { return false; }
    replacingSettings = true;
    let restarting = false;
    try {
        await µb.isReadyPromise;
        if ( request.what === 'resetUserData' ) {
            // The cache and preferences share browser.storage.local.
            µb.allowRemoteLists = false;
            io.updateStop();
            await cacheStorage.clear();
            await µb.saveLocalSettings();
        } else {
            const { prepareRestore } = await import('./settings-backup.js');
            const data = prepareRestore(request.userData, µb, vAPI.app.intFromVersion);
            if ( data === undefined ) { return false; }

            // Discard cached assets and compiled filters, never the settings.
            // A failed import must not leave an empty profile behind.
            µb.allowRemoteLists = false;
            io.updateStop();
            await io.rmrf();
            await cacheStorage.remove([
                'assetSourceRegistry', 'assetCacheRegistry',
                'compiledMagic', 'selfieMagic', 'makescriptletsCommitResult',
            ]);

            // Use Firefox's native promise: vAPI.storage.set swallows errors.
            // Write every supported preference in a single operation including
            // defaults omitted by uBO's incremental backup format.
            await browser.storage.local.set({
                ...µb.userSettingsDefault,
                ...data,
                allowRemoteLists: false,
                availableFilterLists: {},
                localStorage: {},
                lastRestoreFile: request.file || '',
                lastRestoreTime: Date.now(),
                lastBackupFile: '',
                lastBackupTime: 0,
            });
            // Follow future changes to defaults for unmodified settings.
            const unused = Object.keys(µb.userSettingsDefault).filter(key =>
                Object.hasOwn(data, key) === false
            );
            if ( unused.length !== 0 ) { await vAPI.storage.remove(unused); }
            await µb.saveLocalSettings();
        }
        // Let Firefox deliver the response before unloading the dashboard.
        vAPI.setTimeout(() => vAPI.app.restart(), 60);
        restarting = true;
        return true;
    } catch (reason) {
        console.error('Could not replace settings', reason);
        return false;
    } finally {
        if ( !restarting ) { replacingSettings = false; }
    }
}

// Filter lists
function prepListEntries(entries) {
    for ( const k in entries ) {
        if ( Object.hasOwn(entries, k) === false ) { continue; }
        const entry = entries[k];
        if ( typeof entry.supportURL === 'string' && entry.supportURL !== '' ) {
            entry.supportName = hostnameFromURI(entry.supportURL);
        } else if ( typeof entry.homeURL === 'string' && entry.homeURL !== '' ) {
            const hn = hostnameFromURI(entry.homeURL);
            entry.supportURL = `https://${hn}/`;
            entry.supportName = domainFromHostname(hn);
        }
    }
}

async function getLists() {
    const r = {
        allowRemoteLists: µb.allowRemoteLists,
        autoUpdate: µb.userSettings.autoUpdate,
        available: null,
        cache: null,
        cosmeticFilterCount: cosmeticFilteringEngine.getFilterCount(),
        current: µb.availableFilterLists,
        ignoreGenericCosmeticFilters: µb.userSettings.ignoreGenericCosmeticFilters,
        isUpdating: io.isUpdating(),
        netFilterCount: µb.staticNetFilteringEngine.getFilterCount(),
        parseCosmeticFilters: µb.userSettings.parseAllABPHideFilters,
        suspendUntilListsAreLoaded: µb.userSettings.suspendUntilListsAreLoaded,
        userFiltersPath: µb.userFiltersPath
    };
    const [ lists, metadata ] = await Promise.all([
        µb.getAvailableLists(),
        io.metadata(),
    ]);
    r.available = lists;
    prepListEntries(r.available);
    r.cache = metadata;
    prepListEntries(r.cache);
    return r;
}

// My filters

// TODO: also return origin of embedded frames?
function getOriginHints() {
    const out = new Set();
    for ( const tabId of µb.pageStores.keys() ) {
        if ( tabId === -1 ) { continue; }
        const topURL = frameManager.getTopURL(tabId);
        if ( Boolean(topURL) === false ) { continue; }
        const rootHostname = hostnameFromURI(topURL);
        const rootDomain = domainFromHostname(rootHostname);
        if ( rootDomain.endsWith('-scheme') ) { continue; }
        const isPunycode = rootHostname.includes('xn--');
        out.add(isPunycode ? punycode.toUnicode(rootDomain) : rootDomain);
        if ( rootHostname === rootDomain ) { continue; }
        out.add(isPunycode ? punycode.toUnicode(rootHostname) : rootHostname);
    }
    return Array.from(out);
}

// My rules
function getRules() {
    return {
        permanentRules:
            permanentFirewall.toArray().concat(
                permanentSwitches.toArray(),
                permanentURLFiltering.toArray()
            ),
        sessionRules:
            sessionFirewall.toArray().concat(
                sessionSwitches.toArray(),
                sessionURLFiltering.toArray()
            ),
        pslSelfie: publicSuffixList.toSelfie?.(),
    };
}

function modifyRuleset(details) {
    let swRuleset, hnRuleset, urlRuleset;
    if ( details.permanent ) {
        swRuleset = permanentSwitches;
        hnRuleset = permanentFirewall;
        urlRuleset = permanentURLFiltering;
    } else {
        swRuleset = sessionSwitches;
        hnRuleset = sessionFirewall;
        urlRuleset = sessionURLFiltering;
    }
    let toRemove = new Set(details.toRemove.trim().split(/\s*[\n\r]+\s*/));
    for ( let rule of toRemove ) {
        if ( rule === '' ) { continue; }
        let parts = rule.split(/\s+/);
        if ( hnRuleset.removeFromRuleParts(parts) === false ) {
            if ( swRuleset.removeFromRuleParts(parts) === false ) {
                urlRuleset.removeFromRuleParts(parts);
            }
        }
    }
    let toAdd = new Set(details.toAdd.trim().split(/\s*[\n\r]+\s*/));
    for ( let rule of toAdd ) {
        if ( rule === '' ) { continue; }
        let parts = rule.split(/\s+/);
        if ( hnRuleset.addFromRuleParts(parts) === false ) {
            if ( swRuleset.addFromRuleParts(parts) === false ) {
                urlRuleset.addFromRuleParts(parts);
            }
        }
    }
    if ( details.permanent ) {
        if ( swRuleset.changed ) {
            µb.saveHostnameSwitches();
            swRuleset.changed = false;
        }
        if ( hnRuleset.changed ) {
            µb.savePermanentFirewallRules();
            hnRuleset.changed = false;
        }
        if ( urlRuleset.changed ) {
            µb.savePermanentURLFilteringRules();
            urlRuleset.changed = false;
        }
    }
}

async function onMessage(request) {
    switch ( request.what ) {
    case 'backupUserData':
        return backupUserData();

    case 'getLists':
        await µb.isReadyPromise;
        return getLists();

    case 'getLocalData':
        return getLocalData();

    case 'readUserFilters': {
        const result = await µb.loadUserFilters();
        result.enabled = µb.selectedFilterLists.includes(µb.userFiltersPath);
        result.trusted = µb.isTrustedList(µb.userFiltersPath);
        return result;
    }

    case 'writeUserFilters':
        if ( request.enabled ) {
            µb.applyFilterListSelection({
                toSelect: [ µb.userFiltersPath ],
                merge: true,
            });
        } else {
            µb.applyFilterListSelection({
                toRemove: [ µb.userFiltersPath ],
            });
        }
        µb.changeUserSettings('userFiltersTrusted', request.trusted || false);
        return µb.saveUserFilters(request.content);

    case 'dashboardConfig':
        await µb.isReadyPromise;
        return {
            noDashboard: µb.noDashboard,
            lastPane: await vAPI.localStorage.getItemAsync('dashboardLastVisitedPane'),
        };

    case 'getAutoCompleteDetails': {
        const response = {};
        if ( (request.hintUpdateToken || 0) === 0 ) {
            response.redirectResources = redirectEngine.getResourceDetails();
            response.preparseDirectiveEnv = vAPI.webextFlavor.env.slice();
            response.preparseDirectiveHints = sfp.utils.preparser.getHints();
        }
        if ( request.hintUpdateToken !== µb.pageStoresToken ) {
            response.originHints = getOriginHints();
            response.hintUpdateToken = µb.pageStoresToken;
        }
        return response;
    }

    case 'getRules':
        return getRules();

    case 'modifyRuleset':
        // https://github.com/chrisaljoudi/uBlock/issues/772
        cosmeticFilteringEngine.removeFromSelectorCache('*');
        modifyRuleset(request);
        return getRules();

    case 'allowRemoteLists': {
        const allowRemoteLists = request.value === true;
        await browser.storage.local.set({ allowRemoteLists });
        µb.allowRemoteLists = allowRemoteLists;
        if ( !allowRemoteLists ) { io.updateStop(); }
        await µb.scheduleAssetUpdater({ updateDelay: 2000 });
        return allowRemoteLists;
    }

    case 'listsUpdateNow': {
        if ( !µb.allowRemoteLists ) { return; }
        const { assetKeys, preferOrigin = false } = request;
        if ( assetKeys.length === 0 ) { return; }
        for ( const assetKey of assetKeys ) {
            io.purge(assetKey);
        }
        µb.scheduleAssetUpdater({ now: true, fetchDelay: 100, auto: preferOrigin !== true });
        break;
    }

    case 'readHiddenSettings':
        return {
            'default': µb.hiddenSettingsDefault,
            'admin': µb.hiddenSettingsAdmin,
            'current': µb.hiddenSettings,
        };

    case 'restoreUserData':
    case 'resetUserData':
        return replaceUserData(request);

    case 'updateNow':
        if ( !µb.allowRemoteLists ) { return false; }
        // Expire timestamps only. Keep cached content if the fetch fails.
        await io.purge(µb.selectedFilterLists.filter(key => key !== µb.userFiltersPath));
        await µb.scheduleAssetUpdater({ now: true, fetchDelay: 100, auto: true });
        return µb.allowRemoteLists;

    case 'writeHiddenSettings':
        µb.changeHiddenSettings(µb.hiddenSettingsFromString(request.content));
        break;

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'dashboard',
    listener: onMessage,
    privileged: true,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      loggerUI
//      privileged

{
// >>>>> start of local scope

const extensionOriginURL = vAPI.getURL('');
const documentBlockedURL = vAPI.getURL('document-blocked.html');

async function getLoggerData(details, activeTabId) {
    const response = {
        activeTabId,
        colorBlind: µb.userSettings.colorBlindFriendly,
        entries: logger.readAll(details.ownerId),
        tabIdsToken: µb.pageStoresToken,
        tooltips: µb.userSettings.tooltipsDisabled === false
    };
    if ( µb.pageStoresToken !== details.tabIdsToken ) {
        response.tabIds = [];
        for ( const [ tabId, pageStore ] of µb.pageStores ) {
            const { rawURL, title } = pageStore;
            if ( rawURL.startsWith(extensionOriginURL) ) {
                if ( rawURL.startsWith(documentBlockedURL) === false ) { continue; }
            }
            response.tabIds.push([ tabId, title ]);
        }
    }
    if ( activeTabId ) {
        const pageStore = µb.pageStoreFromTabId(activeTabId);
        const rawURL = pageStore && pageStore.rawURL;
        if (
            rawURL === null ||
            rawURL.startsWith(extensionOriginURL) &&
                rawURL.startsWith(documentBlockedURL) === false
        ) {
            response.activeTabId = undefined;
        }
    }
    if ( details.popupLoggerBoxChanged && vAPI.windows instanceof Object ) {
        const tabs = await vAPI.tabs.query({
            url: vAPI.getURL('/logger-ui.html?popup=1')
        });
        if ( tabs.length !== 0 ) {
            const win = await vAPI.windows.get(tabs[0].windowId);
            if ( win === null ) { return; }
            vAPI.localStorage.setItem('popupLoggerBox', JSON.stringify({
                left: win.left,
                top: win.top,
                width: win.width,
                height: win.height,
            }));
        }
    }
    return response;
}

function getURLFilteringData(details) {
    const colors = {};
    const response = {
        dirty: false,
        colors: colors
    };
    const suf = sessionURLFiltering;
    const puf = permanentURLFiltering;
    const urls = details.urls;
    const context = details.context;
    const type = details.type;
    for ( const url of urls ) {
        const colorEntry = colors[url] = { r: 0, own: false };
        if ( suf.evaluateZ(context, url, type).r !== 0 ) {
            colorEntry.r = suf.r;
            colorEntry.own = suf.r !== 0 &&
                             suf.context === context &&
                             suf.url === url &&
                             suf.type === type;
        }
        if ( response.dirty ) { continue; }
        puf.evaluateZ(context, url, type);
        const pown = (
            puf.r !== 0 &&
            puf.context === context &&
            puf.url === url &&
            puf.type === type
        );
        response.dirty = colorEntry.own !== pown || colorEntry.r !== puf.r;
    }
    return response;
}

async function onMessage(request) {
    switch ( request.what ) {
    case 'readAll': {
        if ( logger.ownerId !== undefined && logger.ownerId !== request.ownerId ) {
            return { unavailable: true };
        }
        const tab = await vAPI.tabs.getCurrent();
        return getLoggerData(request, tab && tab.id);
    }

    case 'toggleInMemoryFilter':
        return µb.hasInMemoryFilter(request.filter)
            ? µb.removeInMemoryFilter(request.filter)
            : µb.addInMemoryFilter(request.filter);

    case 'hasInMemoryFilter':
        return µb.hasInMemoryFilter(request.filter);

    case 'releaseView':
        if ( request.ownerId !== logger.ownerId ) { break; }
        logger.ownerId = undefined;
        µb.clearInMemoryFilters();
        break;

    case 'saveURLFilteringRules': {
        const response = permanentURLFiltering.copyRules(
            sessionURLFiltering,
            request.context,
            request.urls,
            request.type
        );
        if ( response ) {
            µb.savePermanentURLFilteringRules();
        }
        return response;
    }

    case 'setURLFilteringRule':
        µb.toggleURLFilteringRule(request);
        break;

    case 'getURLFilteringData':
        return getURLFilteringData(request);

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'loggerUI',
    listener: onMessage,
    privileged: true,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      domInspectorContent
//      unprivileged

{
// >>>>> start of local scope

async function onMessage(request, sender) {
    switch ( request.what ) {
    case 'getInspectorArgs': {
        const bc = new globalThis.BroadcastChannel('contentInspectorChannel');
        bc.postMessage({
            what: 'contentInspectorChannel',
            tabId: sender.tabId ?? 0,
            frameId: sender.frameId ?? 0,
        });
        return {
            url: `${vAPI.net.getWarURL('dom-inspector.html')}`,
        };
    }
    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'domInspectorContent',
    listener: onMessage,
    rivileged: false,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      documentBlocked
//      privileged

{
// >>>>> start of local scope

async function onMessage(request, sender) {
    const tabId = sender.tabId ?? 0;

    switch ( request.what ) {
    case 'closeThisTab':
        vAPI.tabs.remove(tabId);
        break;

    case 'temporarilyWhitelistDocument':
        webRequest.strictBlockBypass(request.hostname);
        break;

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'documentBlocked',
    listener: onMessage,
    privileged: true,
});

// <<<<< end of local scope
}

/******************************************************************************/
/******************************************************************************/

// Channel:
//      scriptlets
//      unprivileged

{
// >>>>> start of local scope

function logCosmeticFilters(tabId, details) {
    if ( logger.enabled === false ) { return; }

    const filter = { source: 'cosmetic', raw: '' };
    const fctxt = µb.filteringContext.duplicate();
    fctxt.fromTabId(tabId)
         .setRealm('cosmetic')
         .setType('dom')
         .setURL(details.frameURL)
         .setDocOriginFromURL(details.frameURL)
         .setFilter(filter);
    for ( const selector of details.matchedSelectors.sort() ) {
        filter.raw = selector;
        fctxt.toLogger();
    }
}

function logCSPViolations(pageStore, request) {
    if ( pageStore === null ) { return false; }
    if ( request.violations.length === 0 ) { return false; }

    const fctxt = µb.filteringContext.duplicate();
    fctxt.fromTabId(pageStore.tabId)
         .setRealm('network')
         .setDocOriginFromURL(request.docURL)
         .setURL(request.docURL);

    let cspData = pageStore.extraData.get('cspData');
    if ( cspData === undefined ) {
        cspData = new Map();

        const staticDirectives =
            µb.staticNetFilteringEngine.matchAndFetchModifiers(fctxt, 'csp');
        if ( staticDirectives !== undefined ) {
            for ( const directive of staticDirectives ) {
                if ( directive.result !== 1 ) { continue; }
                cspData.set(directive.value, directive.logData());
            }
        }

        fctxt.type = 'inline-script';
        fctxt.filter = undefined;
        if ( pageStore.filterRequest(fctxt) === 1 ) {
            cspData.set(µb.cspNoInlineScript, fctxt.filter);
        }

        fctxt.type = 'script';
        fctxt.filter = undefined;
        if ( pageStore.filterScripting(fctxt, false) === 1 ) {
            cspData.set(µb.hiddenSettings.noScriptingCSP, fctxt.filter);
            pageStore.journalAddRequest(fctxt, 1);
        }
    
        fctxt.type = 'inline-font';
        fctxt.filter = undefined;
        if ( pageStore.filterRequest(fctxt) === 1 ) {
            cspData.set(µb.cspNoInlineFont, fctxt.filter);
        }

        if ( cspData.size === 0 ) { return false; }

        pageStore.extraData.set('cspData', cspData);
    }

    const typeMap = logCSPViolations.policyDirectiveToTypeMap;
    for ( const json of request.violations ) {
        const violation = JSON.parse(json);
        let type = typeMap.get(violation.directive);
        if ( type === undefined ) { continue; }
        const logData = cspData.get(violation.policy);
        if ( logData === undefined ) { continue; }
        if ( /^[\w.+-]+:\/\//.test(violation.url) === false ) {
            violation.url = request.docURL;
            if ( type === 'script' ) { type = 'inline-script'; }
            else if ( type === 'font' ) { type = 'inline-font'; }
        }
        // The resource was blocked as a result of applying a CSP directive
        // elsewhere rather than to the resource itself.
        logData.modifier = undefined;
        fctxt.setURL(violation.url)
             .setType(type)
             .setFilter(logData)
             .toLogger();
    }

    return true;
}

logCSPViolations.policyDirectiveToTypeMap = new Map([
    [ 'img-src', 'image' ],
    [ 'connect-src', 'xmlhttprequest' ],
    [ 'font-src', 'font' ],
    [ 'frame-src', 'sub_frame' ],
    [ 'media-src', 'media' ],
    [ 'object-src', 'object' ],
    [ 'script-src', 'script' ],
    [ 'script-src-attr', 'script' ],
    [ 'script-src-elem', 'script' ],
    [ 'style-src', 'stylesheet' ],
    [ 'style-src-attr', 'stylesheet' ],
    [ 'style-src-elem', 'stylesheet' ],
]);

async function onMessage(request, sender) {
    const tabId = sender.tabId ?? 0;
    const pageStore = µb.pageStoreFromTabId(tabId);

    switch ( request.what ) {
    case 'inlinescriptFound':
        if ( logger.enabled && pageStore !== null ) {
            const fctxt = µb.filteringContext.duplicate();
            fctxt.fromTabId(tabId)
                .setType('inline-script')
                .setURL(request.docURL)
                .setDocOriginFromURL(request.docURL);
            if ( pageStore.filterRequest(fctxt) === 0 ) {
                fctxt.setRealm('network').toLogger();
            }
        }
        break;

    case 'logCosmeticFilteringData':
        logCosmeticFilters(tabId, request);
        break;

    case 'securityPolicyViolation':
        return logCSPViolations(pageStore, request);

    case 'temporarilyAllowLargeMediaElement':
        if ( pageStore === null ) { break; }
        pageStore.allowLargeMediaElementsUntil = Date.now() + 5000;
        break;

    default:
        return vAPI.messaging.UNHANDLED;
    }
}

vAPI.messaging.listen({ name: 'scriptlets',
    listener: onMessage,
});

// <<<<< end of local scope
}


/******************************************************************************/
/******************************************************************************/

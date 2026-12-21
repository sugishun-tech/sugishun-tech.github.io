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

// vBlock: validate patch structure before allocation, and apply RCS -n
// commands in a single forward pass over the original lines.
import { fetchTextHTTPS, MAX_TEXT_BYTES } from './remote-text.js';

/******************************************************************************/

const patches = new Map();
const encoder = new TextEncoder();
const MAX_LINES = 1 << 20;

/******************************************************************************/

const shuffleArray = arr => {
    const out = arr.slice();
    for ( let i = 0, n = out.length; i < n; i++ ) {
        const j = Math.floor(Math.random() * n);
        if ( j === i ) { continue; }
        [ out[j], out[i] ] = [ out[i], out[j] ];
    }
    return out;
};

const resolveURL = (path, url) => {
    try {
        if ( typeof path !== 'string' || path === '' ) { return; }
        const base = new URL(url);
        const target = new URL(path, base);
        if ( target.protocol !== 'https:' || target.origin !== base.origin ||
             target.username || target.password ) { return; }
        return target;
    } catch {
    }
};

const expectedTimeFromPatch = assetDetails => {
    const match = /(\d+)\.(\d+)\.(\d+)\.(\d+)/.exec(assetDetails.patchPath);
    if ( match === null ) { return 0; }
    const date = new Date();
    date.setUTCFullYear(
        parseInt(match[1], 10),
        parseInt(match[2], 10) - 1,
        parseInt(match[3], 10)
    );
    date.setUTCHours(0, parseInt(match[4], 10), 0, 0);
    return date.getTime() + assetDetails.diffExpires;
};

function parsePatch(patch) {
    const patchDetails = new Map();
    const lines = patch.split('\n', MAX_LINES + 1);
    if ( lines.length > MAX_LINES ) { return; }
    if ( lines.at(-1) === '' ) { lines.pop(); }
    for ( let i = 0; i < lines.length; ) {
        const header = lines[i++];
        if ( header.startsWith('diff ') === false ) { continue; }
        if ( header.length > 4096 ) { return; }
        const block = {};
        for ( const field of header.split(/\s+/) ) {
            const pos = field.indexOf(':');
            if ( pos <= 0 ) { continue; }
            const key = field.slice(0, pos);
            if ( key !== 'name' && key !== 'checksum' && key !== 'lines' ) { continue; }
            if ( Object.hasOwn(block, key) ) { return; }
            block[key] = field.slice(pos + 1);
        }
        if ( !block.name || patchDetails.has(block.name) ||
             !/^[a-f0-9]{10,40}$/i.test(block.checksum) ||
             !/^\d+$/.test(block.lines) ) { return; }
        const count = Number(block.lines);
        if ( !Number.isSafeInteger(count) || count < 1 || count > lines.length - i ) {
            return;
        }
        block.checksum = block.checksum.toLowerCase();
        block.diff = lines.slice(i, i + count).join('\n');
        patchDetails.set(block.name, block);
        i += count;
    }
    if ( patchDetails.size !== 0 ) { return patchDetails; }
}

function applyPatch(text, diff) {
    // RCS -n positions refer to the original text. Copy unchanged runs as
    // substrings, never split the full list or shift its tail per edit.
    if ( text.length > MAX_TEXT_BYTES || diff.length > MAX_TEXT_BYTES ) { return; }
    const edits = diff.split('\n', MAX_LINES + 1);
    if ( edits.length > MAX_LINES ) { return; }
    const output = [];
    const source = text + '\n'; // Include the last line even if unterminated.
    let cursor = 0, line = 0;
    const advance = target => {
        if ( target < line || target > source.length ) { return false; }
        while ( line < target ) {
            cursor = source.indexOf('\n', cursor) + 1;
            if ( cursor === 0 ) { return false; }
            line++;
        }
        return true;
    };
    for ( let i = 0; i < edits.length; ) {
        const match = /^([ad])(\d+) (\d+)$/.exec(edits[i++]);
        if ( match === null ) { return; }
        const remove = match[1] === 'd';
        const start = Number(match[2]) - (remove ? 1 : 0);
        const count = Number(match[3]);
        if ( !Number.isSafeInteger(start) ||
             !Number.isSafeInteger(count) || count <= 0 ) { return; }
        const from = cursor;
        if ( !advance(start) ) { return; }
        if ( cursor !== from ) { output.push(source.slice(from, cursor)); }
        if ( remove ) {
            if ( !advance(start + count) ) { return; }
        } else {
            if ( count > edits.length - i ) { return; }
            for ( let j = 0; j < count; j++ ) { output.push(edits[i++], '\n'); }
        }
    }
    output.push(source.slice(cursor));
    return output.join('').slice(0, -1); // Drop the synthetic last delimiter.
}

function getCanonicalPatchURL(assetDetails) {
    const { patchPath, cdnURLs, patchURLs } = assetDetails;
    if ( Array.isArray(cdnURLs) === false ) { return; }
    if ( cdnURLs.length === 0 ) { return; }
    const canonicalPatchURL = resolveURL(patchPath, patchURLs?.[0] || cdnURLs[0]);
    if ( Boolean(canonicalPatchURL) === false ) { return; }
    return canonicalPatchURL.href.replace(/#.*$/, '');
}

function hasPatchDetails(assetDetails) {
    const canonicalPatchURL = getCanonicalPatchURL(assetDetails);
    return canonicalPatchURL && patches.has(canonicalPatchURL);
}

/******************************************************************************/

// Async

async function applyPatchAndValidate(assetDetails, diffDetails) {
    const { text } = assetDetails;
    const { diff, checksum } = diffDetails;
    if ( typeof checksum !== 'string' || checksum.length < 10 ) {
        assetDetails.error = 'badchecksum';
        return false;
    }
    const textAfter = applyPatch(text, diff);
    if ( typeof textAfter !== 'string' || textAfter.trim() === '' ) {
        assetDetails.error = 'baddiff';
        return false;
    }
    const crypto = globalThis.crypto;
    if ( typeof crypto !== 'object' ) {
        assetDetails.error = 'nocrypto';
        return false;
    }
    const arrayin = encoder.encode(textAfter);
    if ( arrayin.byteLength > MAX_TEXT_BYTES ) {
        assetDetails.error = 'oversized';
        return false;
    }
    const arraybuffer = await crypto.subtle.digest('SHA-1', arrayin);
    const arrayout = new Uint8Array(arraybuffer);
    const sha1Full = Array.from(arrayout).map(i =>
        i.toString(16).padStart(2, '0')
    ).join('');
    if ( sha1Full.startsWith(checksum) === false ) {
        assetDetails.error = `badchecksum: expected ${checksum}, computed ${sha1Full.slice(0, checksum.length)}`;
        return false;
    }
    assetDetails.text = textAfter;
    return true;
}

async function fetchPatchDetailsFromCDNs(assetDetails) {
    const { patchPath, cdnURLs, patchURLs } = assetDetails;
    for ( const cdnURL of shuffleArray(patchURLs || cdnURLs) ) {
        const patchURL = resolveURL(patchPath, cdnURL);
        if ( patchURL === undefined ) { continue; }
        let patchText;
        try {
            patchText = await fetchTextHTTPS(patchURL);
        } catch ( error ) {
            if ( error.status === 404 ) { break; }
            continue;
        }
        const patchDetails = parsePatch(patchText);
        if ( patchDetails === undefined ) { continue; }
        if ( patchURL.hash.length > 1 ) {
            assetDetails.diffName = patchURL.hash.slice(1);
            patchURL.hash = '';
        }
        return {
            patchURL: patchURL.href,
            patchSize: `${(patchText.length / 1000).toFixed(1)} KB`,
            patchDetails,
        };
    }
    return null;
}

async function fetchPatchDetails(assetDetails) {
    const canonicalPatchURL = getCanonicalPatchURL(assetDetails);
    if ( Boolean(canonicalPatchURL) === false ) { return null; }
    if ( patches.has(canonicalPatchURL) ) {
        return patches.get(canonicalPatchURL);
    }
    const patchDetailsPromise = fetchPatchDetailsFromCDNs(assetDetails);
    patches.set(canonicalPatchURL, patchDetailsPromise);
    return patchDetailsPromise;
}

async function fetchAndApplyAllPatches(assetDetails) {
    if ( assetDetails.fetch === false ) {
        if ( hasPatchDetails(assetDetails) === false ) {
            assetDetails.status = 'nodiff';
            return assetDetails;
        }
    }
    // uBO-specific, to avoid pointless fetches which are likely to fail
    // because the patch has not yet been created
    const patchTime = expectedTimeFromPatch(assetDetails);
    if ( patchTime > Date.now() ) {
        assetDetails.status = 'nopatch-yet';
        return assetDetails;
    }
    const patchData = await fetchPatchDetails(assetDetails);
    if ( patchData === null ) {
        assetDetails.status = (Date.now() - patchTime) < (4 * assetDetails.diffExpires)
            ? 'nopatch-yet'
            : 'nopatch';
        return assetDetails;
    }
    const { patchDetails } = patchData;
    if ( patchDetails instanceof Map === false ) {
        assetDetails.status = 'nodiff';
        return assetDetails;
    }
    const diffDetails = patchDetails.get(assetDetails.diffName);
    if ( diffDetails === undefined ) {
        assetDetails.status = 'nodiff';
        return assetDetails;
    }
    if ( assetDetails.text === undefined ) {
        assetDetails.status = 'needtext';
        return assetDetails;
    }
    const outcome = await applyPatchAndValidate(assetDetails, diffDetails);
    if ( outcome !== true ) { return assetDetails; }
    assetDetails.status = 'updated';
    assetDetails.patchURL = patchData.patchURL;
    assetDetails.patchSize = patchData.patchSize;
    return assetDetails;
}

/******************************************************************************/

const self = globalThis;

self.onmessage = ev => {
    const message = ev.data || {};
    switch ( message.what ) {
    case 'update':
        fetchAndApplyAllPatches(message).then(response => {
            self.postMessage(response);
        }).catch(error => {
            self.postMessage({ what: 'broken', error });
        });
        break;
    }
};

self.postMessage({ what: 'ready' });

/******************************************************************************/

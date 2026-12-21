/*******************************************************************************

    uBlock Origin - a comprehensive, efficient content blocker
    Copyright (C) 2023-present Raymond Hill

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

/* globals CodeMirror, uBlockDashboard, beautifier */

import { dom, qs$ } from './dom.js';
import { getActualTheme } from './theme.js';
import { i18n$ } from './i18n.js';
import { fetchTextHTTPS } from './remote-text.js';

/******************************************************************************/

const urlToDocMap = new Map();
const inputURL = qs$('#header input[type="url"]');
const reload = qs$('#reloadURL');
let revision = 0;
let currentURL = '';

const cmEditor = new CodeMirror(qs$('#content'), {
    autofocus: false,
    readOnly: true,
    gutters: [ 'CodeMirror-linenumbers' ],
    lineNumbers: true,
    lineWrapping: true,
    maximizable: false,
    matchBrackets: true,
    styleActiveLine: {
        nonEmpty: true,
    },
});

uBlockDashboard.patchCodeMirrorEditor(cmEditor);

vAPI.messaging.send('dom', { what: 'uiStyles' }).then(response => {
    if ( typeof response !== 'object' || response === null ) { return; }
    if ( getActualTheme(response.uiTheme) === 'dark' ) {
        dom.cl.add('#content .cm-s-default', 'cm-s-night');
        dom.cl.remove('#content .cm-s-default', 'cm-s-default');
    }
});

// Convert resource URLs into clickable links to code viewer
cmEditor.addOverlay({
    re: /\b(?:href|src)=["']([^"']+)["']/g,
    match: null,
    token: function(stream) {
        if ( stream.sol() ) {
            this.re.lastIndex = 0;
            this.match = this.re.exec(stream.string);
        }
        if ( this.match === null ) {
            stream.skipToEnd();
            return null;
        }
        const end = this.re.lastIndex - 1;
        const beg = end - this.match[1].length;
        if ( stream.pos < beg ) {
            stream.pos = beg;
            return null;
        }
        if ( stream.pos < end ) {
            stream.pos = end;
            return 'href';
        }
        if ( stream.pos < this.re.lastIndex ) {
            stream.pos = this.re.lastIndex;
            this.match = this.re.exec(stream.string);
            return null;
        }
        stream.skipToEnd();
        return null;
    },
});

cmEditor.setValue('↻  ' + i18n$('clickToLoad') + '  (HTTPS)');
urlToDocMap.set('', cmEditor.getDoc());

/******************************************************************************/

// Format locally for display only. Large responses skip beautification.
function documentFor(url, text) {
    let mime = '';
    if ( text.length <= 1024 * 1024 ) {
        const ext = url.pathname.split('.').at(-1).toLowerCase();
        const options = { end_with_newline: true, indent_size: 3, js: { max_preserve_newlines: 3 } };
        try {
            if ( ext === 'css' ) {
                text = beautifier.css(text, options);
                mime = 'text/css';
            } else if ( /^(?:html?|xhtml|svg|xml)$/.test(ext) ) {
                text = beautifier.html(text, options);
                mime = 'text/html';
            } else if ( /^(?:[cm]?js|json)$/.test(ext) ) {
                text = beautifier.js(text, options);
                mime = 'text/javascript';
            }
        } catch {
            // Malformed files remain available as plain text.
        }
    }
    return new CodeMirror.Doc(text, mime);
}

/******************************************************************************/

function addPastURLs(url) {
    const list = qs$('#pastURLs');
    let current;
    for ( let i = 0; i < list.children.length; i++ ) {
        const span = list.children[i];
        dom.cl.remove(span, 'selected');
        if ( span.textContent !== url ) { continue; }
        current = span;
    }
    if ( url === '' ) { return; }
    if ( current === undefined ) {
        current = document.createElement('span');
        current.textContent = url;
        list.prepend(current);
    }
    dom.cl.add(current, 'selected');
}

/******************************************************************************/

function parseURL(value, base) {
    if ( !value ) { return; }
    try {
        const url = new URL(value.replace(/^(["'])(.+)\1$/, '$2'), base);
        if ( url.protocol !== 'https:' || url.username || url.password ) { return; }
        url.hash = '';
        return url;
    } catch {
    }
}

// History, incoming query strings and source links are inert. Only the
// viewer's own load control may initiate a request.
function selectURL(value) {
    revision++;
    inputURL.value = value;
    inputURL.setCustomValidity('');
    currentURL = urlToDocMap.has(value) ? value : '';
    swapDoc(urlToDocMap.get(currentURL));
    addPastURLs(currentURL);
}

async function loadOnClick(ev) {
    if ( ev.isTrusted !== true || reload.hasAttribute('aria-busy') ) { return; }
    const url = parseURL(inputURL.value);
    if ( url === undefined ) {
        inputURL.setCustomValidity('HTTPS');
        inputURL.reportValidity();
        return;
    }
    inputURL.setCustomValidity('');
    const id = ++revision;
    reload.setAttribute('aria-busy', 'true');
    try {
        const text = await fetchTextHTTPS(url);
        if ( revision !== id ) { return; }
        urlToDocMap.set(url.href, documentFor(url, text));
        selectURL(url.href);
        cmEditor.focus();
    } catch (reason) {
        if ( revision !== id ) { return; }
        inputURL.setCustomValidity(i18n$('errorCantConnectTo').replace('{{msg}}', String(reason)));
        inputURL.reportValidity();
    } finally {
        reload.removeAttribute('aria-busy');
    }
}

/******************************************************************************/

function removeURL(url) {
    if ( url === '' ) { return; }
    const list = qs$('#pastURLs');
    let foundAt = -1;
    for ( let i = 0; i < list.children.length; i++ ) {
        const span = list.children[i];
        if ( span.textContent !== url ) { continue; }
        foundAt = i;
    }
    if ( foundAt === -1 ) { return; }
    list.children[foundAt].remove();
    if ( foundAt >= list.children.length ) {
        foundAt = list.children.length - 1;
    }
    const afterURL = foundAt !== -1
        ? list.children[foundAt].textContent
        : '';
    selectURL(afterURL);
    urlToDocMap.delete(url);
}

/******************************************************************************/

function swapDoc(doc) {
    const r = cmEditor.swapDoc(doc);
    if ( self.searchThread ) {
        self.searchThread.setHaystack(cmEditor.getValue());
    }
    const input = qs$('.cm-search-widget-input input[type="search"]');
    if ( input.value !== '' ) {
        qs$('.cm-search-widget').dispatchEvent(new Event('input'));
    }
    return r;
}

/******************************************************************************/

function start() {
    const params = new URLSearchParams(document.location.search);
    inputURL.value = parseURL(params.get('url'))?.href ?? '';
    inputURL.autocomplete = 'off';
    inputURL.placeholder = 'https://';
    dom.on(inputURL, 'input', ( ) => {
        revision++;
        inputURL.setCustomValidity('');
    });
    reload.title = i18n$('clickToLoad') + ' (HTTPS)';
    reload.setAttribute('aria-label', reload.title);
    dom.on(reload, 'click', loadOnClick);
    if ( reload.tagName !== 'BUTTON' ) {
        reload.setAttribute('role', 'button');
        reload.tabIndex = 0;
        dom.on(reload, 'keydown', ev => {
            if ( ev.repeat || (ev.key !== 'Enter' && ev.key !== ' ') ) { return; }
            ev.preventDefault();
            loadOnClick(ev);
        });
    }

    dom.on('#removeURL', 'click', ( ) => {
        if ( urlToDocMap.has(inputURL.value) ) {
            removeURL(inputURL.value);
        } else {
            selectURL('');
        }
    });

    dom.on('#pastURLs', 'mousedown', 'span', ev => {
        selectURL(ev.target.textContent);
    });

    dom.on('#content', 'click', '.cm-href', ev => {
        const target = ev.target;
        const urlParts = [ target.textContent ];
        let previous = target;
        for (;;) {
            previous = previous.previousSibling;
            if ( previous === null ) { break; }
            if ( previous.nodeType !== 1 ) { break; }
            if ( previous.classList.contains('cm-href') === false ) { break; }
            urlParts.unshift(previous.textContent);
        }
        let next = target;
        for (;;) {
            next = next.nextSibling;
            if ( next === null ) { break; }
            if ( next.nodeType !== 1 ) { break; }
            if ( next.classList.contains('cm-href') === false ) { break; }
            urlParts.push(next.textContent);
        }
        const url = parseURL(urlParts.join(''), currentURL || undefined);
        if ( url ) { selectURL(url.href); }
    });
}

start();

/******************************************************************************/

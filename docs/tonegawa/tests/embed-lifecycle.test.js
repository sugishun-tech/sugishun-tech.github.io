import test from 'node:test';
import assert from 'node:assert/strict';
import { getEventListeners } from 'node:events';
import { mountEmbeds, disposeEmbeds } from '../js/ui/embeds.js';

/** Small DOM/event fixture: no layout, remote provider content or network is simulated. */
function setup(t, {onSource, timeout = 1000} = {}) {
  const document = new EventTarget(), window = new EventTarget();
  const sources = [], intersections = [], mutations = [], removedNodes = [];
  const all = (node, predicate) => [...(predicate(node) ? [node] : []), ...node.children.flatMap(child => all(child,predicate))];
  class Element extends EventTarget {
    constructor(tag) {
      super(); this.tagName = tag.toUpperCase(); this.ownerDocument = document;
      this.children = []; this.parentNode = null; this.dataset = {}; this.attributes = new Map();
      this.className = ''; this._text = '';
      if (this.tagName === 'IFRAME') this.contentWindow = null;
      if (this.tagName === 'IMG') { this.complete = false; this.naturalWidth = 0; }
    }
    get isConnected() { return this === document.body || !!this.parentNode?.isConnected; }
    get textContent() { return this._text + this.children.map(node => node.textContent).join(''); }
    set textContent(value) { this.replaceChildren(); this._text = String(value); }
    append(...nodes) {
      for (const node of nodes) {
        node.remove(); node.parentNode = this; this.children.push(node);
        if (node.tagName === 'IFRAME') node.contentWindow ||= {postMessage(){}};
      }
    }
    replaceChildren(...nodes) { for (const node of [...this.children]) node.remove(); this._text = ''; this.append(...nodes); }
    remove() {
      if (this.parentNode) {
        if (this.parentNode.isConnected) removedNodes.push(this);
        this.parentNode.children = this.parentNode.children.filter(child => child !== this);
      }
      this.parentNode = null;
    }
    matches(selector) {
      if (selector === '[data-embed]') return !!this.dataset.embed;
      if (selector.startsWith('.')) return this.className.split(/\s+/).includes(selector.slice(1));
      return this.tagName === selector.toUpperCase();
    }
    querySelectorAll(selector) { return this.children.flatMap(child => all(child,node => node.matches(selector))); }
    querySelector(selector) { return this.querySelectorAll(selector)[0] ?? null; }
    contains(node) { return all(this,entry => entry === node).length > 0; }
    setAttribute(name,value) { this.attributes.set(name,String(value)); }
    getAttribute(name) { return this.attributes.get(name) ?? null; }
    removeAttribute(name) { this.attributes.delete(name); }
    get src() { return this.attributes.get('src') ?? ''; }
    set src(value) { this.attributes.set('src',String(value)); sources.push({element:this,url:String(value)}); onSource?.(this,String(value)); }
    click() { this.dispatchEvent(new Event('click')); }
  }
  class IntersectionObserver {
    constructor(callback) { this.callback = callback; this.targets = new Set(); intersections.push(this); }
    observe(node) { this.targets.add(node); }
    unobserve(node) { this.targets.delete(node); }
    disconnect() { this.targets.clear(); }
  }
  class MutationObserver {
    constructor(callback) { this.callback = callback; mutations.push(this); }
    observe() {} disconnect() {}
  }
  document.body = new Element('body'); document.defaultView = window;
  document.location = {href:'https://reader.example/tonegawa/'};
  document.createElement = tag => new Element(tag);
  document.querySelectorAll = selector => document.body.querySelectorAll(selector);
  window.IntersectionObserver = IntersectionObserver; window.MutationObserver = MutationObserver;
  t.after(() => disposeEmbeds(document));
  const createHost = (type, id = '', href = type === 'image' ? 'https://images.example/a.png' : type === 'x' ? `https://x.com/test/status/${id}` : `https://www.youtube.com/watch?v=${id}`) => {
    const host = new Element('div'); Object.assign(host.dataset,{embed:type,mediaId:id,mediaUrl:href,state:'pending'});
    host.className = `content-embed embed-${type}`;
    const content = new Element('div'); content.className = 'embed-content';
    if (type === 'image') { const image = new Element('img'); image.src = href; content.append(image); }
    const footer = new Element('div'); footer.className = 'embed-footer';
    const status = new Element('span'); status.className = 'embed-status';
    const link = new Element('a'); link.className = 'embed-source'; link.href = href;
    footer.append(status,link); host.append(content,footer); document.body.append(host);
    return host;
  };
  return {
    document,window,sources,createHost,
    mount:root => mountEmbeds(root ?? document.body,{timeout}),
    visible:() => { for (const observer of intersections) observer.callback([...observer.targets].map(target => ({target,isIntersecting:true}))); },
    removed:() => {
      const records = [{removedNodes: removedNodes.splice(0)}];
      for (const observer of mutations) observer.callback(records);
    },
    mutated:records => { for (const observer of mutations) observer.callback(records); },
    flush:() => new Promise(resolve => setImmediate(resolve)),
    message:(source,origin,data) => { const event = new Event('message'); Object.assign(event,{source,origin,data}); window.dispatchEvent(event); },
  };
}

test('media loading is lazy and repeated mounting does not duplicate players', async t => {
  const dom = setup(t);
  const host = dom.createHost('youtube','M7lc1UVf-VE');
  dom.mount(); dom.mount();
  assert.equal(dom.sources.length,0);
  dom.visible(); dom.mount(); dom.visible();
  assert.equal(dom.sources.length,1);
  const frame = host.querySelector('iframe');
  assert.equal(host.querySelectorAll('iframe').length,1);
  const url = new URL(frame.src);
  assert.equal(url.origin,'https://www.youtube-nocookie.com');
  assert.equal(url.searchParams.get('origin'),'https://reader.example');
  assert.equal(frame.getAttribute('sandbox'),'allow-scripts allow-same-origin allow-presentation');
  assert.equal(frame.referrerPolicy,'strict-origin-when-cross-origin');
});

test('provider messages require both expected origin and exact iframe window', async t => {
  const dom = setup(t), host = dom.createHost('youtube','M7lc1UVf-VE');
  dom.mount(); dom.visible();
  const frame = host.querySelector('iframe');
  dom.message(frame.contentWindow,'https://evil.example',{event:'onReady'});
  dom.message({},'https://www.youtube-nocookie.com',{event:'onReady'});
  assert.equal(host.dataset.state,'pending');
  dom.message(frame.contentWindow,'https://www.youtube-nocookie.com',{event:'onReady'});
  assert.equal(host.dataset.state,'ready');
  dom.message(frame.contentWindow,'https://www.youtube-nocookie.com',{event:'onError'});
  assert.equal(host.dataset.state,'failed');
  assert.equal(host.querySelector('iframe'),null);
  assert.ok(host.querySelector('.embed-source'));
});

test('X requires rendered plus a finite positive height and caps resize', t => {
  const dom = setup(t), host = dom.createHost('x','1234567890123456789');
  dom.mount(); dom.visible();
  const frame = host.querySelector('iframe'), origin = 'https://platform.twitter.com';
  const rpc = (method,params=[]) => dom.message(frame.contentWindow,origin,{'twttr.embed':{jsonrpc:'2.0',method,params}});
  rpc('twttr.private.rendered');
  for (const height of [0,-10,Infinity,NaN,'500']) rpc('twttr.private.resize',[{height}]);
  assert.equal(host.dataset.state,'pending');
  rpc('twttr.private.resize',[{height:999999}]);
  assert.equal(host.dataset.state,'ready');
  assert.equal(frame.height,'4096');
  assert.equal(new URL(frame.src).searchParams.get('id'),'1234567890123456789');
  assert.equal(new URL(frame.src).searchParams.get('dnt'),'true');
  rpc('twttr.private.no_results');
  assert.equal(host.dataset.state,'failed');
  assert.equal(host.querySelector('iframe'),null);
});

test('same media URL remains independently mounted in every post', t => {
  const dom = setup(t);
  const first = dom.createHost('youtube','M7lc1UVf-VE'), second = dom.createHost('youtube','M7lc1UVf-VE');
  dom.mount(); dom.visible();
  const firstFrame = first.querySelector('iframe'), secondFrame = second.querySelector('iframe');
  assert.notEqual(firstFrame,secondFrame);
  for (const frame of [firstFrame,secondFrame]) dom.message(frame.contentWindow,'https://www.youtube-nocookie.com',{event:'onReady'});
  first.querySelector('button').click();
  assert.equal(first.dataset.state,'failed');
  assert.equal(second.dataset.state,'ready');
  assert.equal(second.querySelector('iframe'),secondFrame);
  dom.mount(); dom.visible();
  assert.equal(dom.sources.length,2,'a closed first slot never cascades or remounts');
});

test('SSR image is reused and already loaded images settle without another request', t => {
  const dom = setup(t), host = dom.createHost('image');
  const image = host.querySelector('img'); image.complete = true; image.naturalWidth = 640;
  dom.mount(); dom.visible(); dom.mount();
  assert.equal(host.dataset.state,'ready');
  assert.equal(host.querySelector('img'),image);
  assert.equal(dom.sources.length,1);
});

test('a broken image leaves its source link and does not retry', t => {
  const dom = setup(t), host = dom.createHost('image');
  const image = host.querySelector('img');
  dom.mount(); dom.visible(); image.dispatchEvent(new Event('error'));
  assert.equal(host.dataset.state,'failed');
  assert.equal(host.querySelector('img'),null);
  assert.ok(host.querySelector('.embed-source'));
  dom.mount(); dom.visible();
  assert.equal(dom.sources.length,1);
});

test('detaching a card cancels and removes its player', t => {
  const dom = setup(t), host = dom.createHost('x','123');
  dom.mount(); dom.visible();
  const frame = host.querySelector('iframe');
  host.remove(); dom.removed();
  assert.equal(frame.getAttribute('src'),null);
  assert.equal(host.querySelector('iframe'),null);
  dom.message(frame.contentWindow,'https://platform.twitter.com',{'twttr.embed':{jsonrpc:'2.0',method:'twttr.private.resize',params:[{height:777}]}});
  assert.equal(frame.height,'300','detached frame message handler was removed');
});

test('timeouts become fallback links and cancel provider listeners', async t => {
  const dom = setup(t,{timeout:10}), host = dom.createHost('youtube','M7lc1UVf-VE');
  dom.mount(); dom.visible();
  const frame = host.querySelector('iframe');
  await new Promise(resolve => setTimeout(resolve,25));
  assert.equal(host.dataset.state,'failed');
  assert.equal(host.querySelector('iframe'),null);
  assert.ok(host.querySelector('.embed-source'));
  dom.message(frame.contentWindow,'https://www.youtube-nocookie.com',{event:'onReady'});
  assert.equal(host.dataset.state,'failed');
});

test('corrupted media IDs cannot create arbitrary frames', t => {
  const dom = setup(t);
  const host = dom.createHost('youtube','../../evil');
  const other = dom.createHost('x','0');
  dom.mount(); dom.visible();
  assert.equal(host.querySelector('iframe'),null);
  assert.equal(other.querySelector('iframe'),null);
  assert.equal(dom.sources.length,0);
});

test('many active players share one message listener with exact-window routing', t => {
  const dom = setup(t);
  const hosts = Array.from({length: 32}, (_, index) => dom.createHost('x', String(index + 1)));
  dom.mount(); dom.visible();
  assert.equal(getEventListeners(dom.window, 'message').length, 1);
  assert.equal(getEventListeners(dom.document, 'securitypolicyviolation').length, 1);
  const frame = hosts[7].querySelector('iframe');
  for (const [method, params] of [['twttr.private.resize', [{height: 700}]], ['twttr.private.rendered', []]]) {
    dom.message(frame.contentWindow, 'https://platform.twitter.com', {'twttr.embed': {jsonrpc: '2.0', method, params}});
  }
  assert.equal(hosts[7].dataset.state, 'ready');
  assert.equal(hosts.filter(host => host.dataset.state === 'ready').length, 1);
  disposeEmbeds(dom.document.body);
  assert.equal(getEventListeners(dom.window, 'message').length, 0);
  assert.equal(getEventListeners(dom.document, 'securitypolicyviolation').length, 0);
  assert.ok(hosts.every(host => host.querySelector('iframe') === null));
});

test('unrelated DOM changes do not walk all mounted jobs', t => {
  const dom = setup(t);
  let checks = 0;
  for (let index = 0; index < 100; index++) {
    const host = dom.createHost('x', String(index + 1));
    Object.defineProperty(host, 'isConnected', {get() { checks++; return true; }});
  }
  dom.mount();
  checks = 0;
  dom.mutated([{removedNodes: []}, {removedNodes: [{isConnected: false}]}]);
  assert.equal(checks, 0);
});

test('moving connected cards keeps their players, removing an ancestor cancels them', t => {
  const dom = setup(t), host = dom.createHost('x', '123');
  const wrapper = dom.document.createElement('section');
  dom.document.body.append(wrapper);
  dom.mount(); dom.visible();
  const frame = host.querySelector('iframe');
  wrapper.append(host); dom.removed();
  assert.equal(host.querySelector('iframe'), frame);
  wrapper.remove(); dom.removed();
  assert.equal(host.querySelector('iframe'), null);
  assert.equal(getEventListeners(dom.window, 'message').length, 0);
});

test('blocked provider frames fall back immediately without matching lookalike origins', t => {
  const dom = setup(t), host = dom.createHost('x', '123');
  dom.mount(); dom.visible();
  const policy = blockedURI => {
    const event = new Event('securitypolicyviolation');
    Object.assign(event, {effectiveDirective: 'frame-src', blockedURI});
    dom.document.dispatchEvent(event);
  };
  policy('https://platform.twitter.com.evil.example/embed/Tweet.html');
  assert.equal(host.dataset.state, 'pending');
  policy('https://platform.twitter.com/embed/Tweet.html');
  assert.equal(host.dataset.state, 'failed');
  assert.equal(host.querySelector('iframe'), null);
  assert.ok(host.querySelector('.embed-source'));
  assert.equal(getEventListeners(dom.document, 'securitypolicyviolation').length, 0);
});

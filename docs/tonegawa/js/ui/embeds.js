import { CONTENT_LIMITS } from '../content/references.js';
import { safeURL } from '../core/utils.js';

const managers = new WeakMap();
let serial = 0;
const readMessage = data => {
  if (typeof data === 'string') {
    if (data.length > 8192) return null;
    try { return JSON.parse(data); } catch { return null; }
  }
  return data && typeof data === 'object' ? data : null;
};

/** One observer per document, not per post. No relay or profile reads occur here. */
class EmbedManager {
  constructor(document, {timeout = CONTENT_LIMITS.timeout} = {}) {
    this.document = document;
    this.window = document.defaultView ?? globalThis.window;
    this.timeout = timeout;
    this.jobs = new Map();
    this.mounted = new WeakSet();
    this.messages = new Map();
    this.onMessage = event => {
      const route = this.messages.get(event.source);
      if (route && event.origin === route.origin) route.receive(event.data);
    };
    this.policies = new Set();
    this.onPolicyViolation = event => {
      if (!(event.effectiveDirective || event.violatedDirective)?.startsWith('frame-src')) return;
      for (const route of this.policies) {
        if (event.blockedURI === route.origin || event.blockedURI?.startsWith(route.origin + '/')) route.fail();
      }
    };
    const Observer = this.window?.IntersectionObserver ?? globalThis.IntersectionObserver;
    this.observer = Observer ? new Observer(entries => {
      for (const entry of entries) if (entry.isIntersecting) {
        this.observer.unobserve(entry.target);
        this.jobs.get(entry.target)?.start();
      }
    }, {rootMargin:'200px'}) : null;
    const Mutation = this.window?.MutationObserver ?? globalThis.MutationObserver;
    this.removals = Mutation ? new Mutation(records => {
      if (!this.jobs.size) return;
      // Additions and player/status updates do not require a full feed scan.
      // A row moved within the document is still connected when delivered.
      for (const record of records) for (const node of record.removedNodes) {
        if (!node.isConnected) this.dispose(node);
      }
    }) : null;
    this.removals?.observe(document.body, {childList:true, subtree:true});
  }

  routeFrame(frame, origin, receive) {
    // contentWindow exists only after insertion into the live document.
    const source = frame.contentWindow;
    if (!source) return () => {};
    if (!this.messages.size) this.window.addEventListener('message', this.onMessage);
    this.messages.set(source, {origin, receive});
    return () => {
      this.messages.delete(source);
      if (!this.messages.size) this.window.removeEventListener('message', this.onMessage);
    };
  }

  watchPolicy(origin, fail) {
    if (!this.policies.size) this.document.addEventListener('securitypolicyviolation', this.onPolicyViolation);
    const route = {origin, fail};
    this.policies.add(route);
    return () => {
      this.policies.delete(route);
      if (!this.policies.size) this.document.removeEventListener('securitypolicyviolation', this.onPolicyViolation);
    };
  }

  mount(root) {
    const hosts = [...(root.matches?.('[data-embed]') ? [root] : []), ...root.querySelectorAll('[data-embed]')];
    for (const host of hosts) {
      if (this.mounted.has(host)) continue;
      this.mounted.add(host);
      const job = this.createJob(host);
      if (!job) continue;
      this.jobs.set(host, job);
      if (this.observer) this.observer.observe(host);
      else queueMicrotask(() => job.start());
    }
  }

  createJob(host) {
    const type = host.dataset.embed, id = host.dataset.mediaId;
    const href = safeURL(host.dataset.mediaUrl, {image:type === 'image'});
    const visual = host.querySelector('.embed-content');
    const footer = host.querySelector('.embed-footer');
    const status = host.querySelector('.embed-status');
    if (!visual || !footer || !status || !href || !['image','youtube','x'].includes(type)) return null;
    if ((type === 'youtube' && !/^[a-zA-Z0-9_-]{11}$/.test(id ?? '')) ||
        (type === 'x' && !/^[1-9]\d{0,19}$/.test(id ?? ''))) return null;
    const document = this.document;
    let stopped = false, started = false, timer = null;
    const cleanups = [];
    const listen = (target, name, handler) => {
      target.addEventListener(name, handler);
      cleanups.push(() => target.removeEventListener(name, handler));
    };
    const alive = () => !stopped && host.isConnected;
    const job = {host, start:() => start(), cancel:() => {
      if (stopped) return;
      stopped = true;
      clearTimeout(timer);
      this.observer?.unobserve(host);
      this.jobs.delete(host);
      for (const clean of cleanups.splice(0)) {
        try { clean(); } catch { /* Detached cross-origin frames may already be gone. */ }
      }
    }};
    const fail = (message = '埋め込みを表示できませんでした。リンクから開いてください') => {
      if (!alive()) { job.cancel(); return; }
      host.dataset.state = 'failed';
      visual.replaceChildren();
      status.textContent = message;
      job.cancel();
    };
    const ready = () => {
      if (!alive()) return;
      clearTimeout(timer);
      host.dataset.state = 'ready';
      status.textContent = '';
    };
    const deadline = () => { timer = setTimeout(() => fail(), this.timeout); };
    const frameElement = (className, title, referrerPolicy, sandbox) => {
      const frame = document.createElement('iframe');
      frame.className = `external-player ${className}`;
      frame.title = title;
      frame.referrerPolicy = referrerPolicy;
      frame.allow = 'fullscreen; encrypted-media; picture-in-picture';
      frame.allowFullscreen = true;
      frame.setAttribute('sandbox', sandbox);
      cleanups.push(() => { frame.removeAttribute('src'); frame.remove(); });
      return frame;
    };
    const start = () => {
      if (started || !alive()) return;
      started = true;
      status.textContent = '読み込み中…';
      try {
        if (type === 'image') {
          const image = visual.querySelector('img');
          if (!image) { fail(); return; }
          listen(image, 'error', () => fail('画像を読み込めませんでした。リンクから開いてください'));
          listen(image, 'load', () => { ready(); job.cancel(); });
          deadline();
          if (image.complete) {
            if (image.naturalWidth) { ready(); job.cancel(); }
            else fail('画像を読み込めませんでした。リンクから開いてください');
          }
          return;
        }
        if (type === 'youtube') {
          const origin = 'https://www.youtube-nocookie.com';
          const url = new URL(`/embed/${id}`, origin);
          url.searchParams.set('enablejsapi','1');
          url.searchParams.set('playsinline','1');
          const pageOrigin = new URL(document.location?.href ?? globalThis.location.href).origin;
          if (/^https?:\/\//.test(pageOrigin)) url.searchParams.set('origin',pageOrigin);
          const frame = frameElement('youtube-player', 'YouTube 動画プレイヤー', 'strict-origin-when-cross-origin', 'allow-scripts allow-same-origin allow-presentation');
          const token = `tonegawa-yt-${++serial}`;
          let attempts = 0, interval;
          const send = (event, func, args) => frame.contentWindow?.postMessage(JSON.stringify({event,id:token,channel:'widget',...(func ? {func,args} : {})}),origin);
          const handshake = () => {
            if (!alive() || ++attempts > 20) { clearInterval(interval); return; }
            send('listening');
            send('command','addEventListener',['onReady']);
            send('command','addEventListener',['onError']);
          };
          const receive = message => {
            if (!alive()) return;
            const data = readMessage(message);
            if (data?.event === 'onReady') { clearInterval(interval); ready(); }
            else if (data?.event === 'onError') fail('動画を埋め込めませんでした。YouTubeで開いてください');
          };
          listen(frame,'load',handshake);
          listen(frame,'error',() => fail());
          cleanups.push(this.watchPolicy(origin, fail));
          // A finite postMessage handshake, not network polling.
          interval = setInterval(handshake,500);
          cleanups.push(() => clearInterval(interval));
          visual.append(frame);
          cleanups.push(this.routeFrame(frame, origin, receive));
          deadline();
          frame.src = url.href;
        } else if (type === 'x') {
          const origin = 'https://platform.twitter.com';
          const url = new URL('/embed/Tweet.html', origin);
          url.search = new URLSearchParams({id,embedId:`tonegawa-x-${++serial}`,dnt:'true',lang:'ja',hideThread:'true'}).toString();
          const frame = frameElement('x-player', 'Xの投稿', 'no-referrer', 'allow-scripts allow-same-origin allow-popups allow-popups-to-escape-sandbox');
          frame.height = '300';
          let rendered = false, height = 0;
          const receive = message => {
            if (!alive()) return;
            const data = readMessage(message)?.['twttr.embed'];
            if (data?.jsonrpc !== '2.0') return;
            if (data.method === 'twttr.private.no_results') { fail(); return; }
            if (data.method === 'twttr.private.rendered') rendered = true;
            if (data.method === 'twttr.private.resize') {
              const value = data.params?.[0]?.height;
              if (!Number.isFinite(value) || value <= 0) return;
              height = Math.min(4096,Math.max(100,Math.ceil(value)));
              frame.height = String(height);
            }
            if (rendered && height) ready();
          };
          listen(frame,'error',() => fail());
          visual.append(frame);
          cleanups.push(this.routeFrame(frame, origin, receive));
          cleanups.push(this.watchPolicy(origin, fail));
          deadline();
          frame.src = url.href;
        }
        const close = document.createElement('button');
        close.type = 'button';
        close.className = 'text-button embed-close';
        close.textContent = '埋め込みを閉じる';
        listen(close,'click',() => fail('リンクから開いてください'));
        footer.append(close);
        cleanups.push(() => close.remove());
      } catch { fail(); }
    };
    return job;
  }

  dispose(root) {
    if (root === this.document) {
      for (const job of this.jobs.values()) job.cancel();
      this.observer?.disconnect();
      this.removals?.disconnect();
      managers.delete(this.document);
    } else {
      this.jobs.get(root)?.cancel();
      for (const host of root.querySelectorAll?.('[data-embed]') ?? []) this.jobs.get(host)?.cancel();
    }
  }
}

/** Repeated calls are idempotent, including an already failed or closed embed. */
export function mountEmbeds(root, options) {
  const document = root.ownerDocument ?? root;
  let manager = managers.get(document);
  if (!manager) {
    manager = new EmbedManager(document, options);
    managers.set(document, manager);
  }
  manager.mount(root);
  return () => manager.dispose(root);
}

export function disposeEmbeds(root) {
  const document = root.ownerDocument ?? root;
  managers.get(document)?.dispose(root);
}

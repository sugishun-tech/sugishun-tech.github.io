import { AUTHOR, PAGE_SIZE, POST_KINDS } from '../core/config.js';
import { sortEvents } from '../core/utils.js';
import { EventPager } from './pagination.js';
import { renderPostHTML } from '../ui/render.js';
import { mountEmbeds, disposeEmbeds } from '../ui/embeds.js';

// Posts stay in vertical document order. Find a viewport edge without measuring
// every loaded post; always read live geometry so late media resizes are safe.
function lowerBound(length, before) {
  let low = 0, high = length;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    if (before(middle)) low = middle + 1;
    else high = middle;
  }
  return low;
}

/** Only explicit button clicks read the relay. Scroll selects an anchor. */
export class FeedView {
  constructor({list, toolbar, status, start, reader, events = [], basePath = './', day = null}) {
    Object.assign(this, {list, toolbar, status, start, reader, basePath, day});
    this.dead = false;
    this.operation = null;
    this.readCursors = {};
    this.nodes = new Map();
    this.rows = [];
    this.buttons = Object.fromEntries([...toolbar.querySelectorAll('[data-direction]')].map(node => [node.dataset.direction, node]));
    this.pager = new EventPager(filters => reader.query(filters), [{authors: [AUTHOR], kinds: [...POST_KINDS],
      ...(day ? {since: day.since, until: day.until} : {})}], PAGE_SIZE);
    this.pager.events = new Map(events.filter(event => !day || (event.created_at >= day.since && event.created_at <= day.until))
      .map(event => [event.id, event]));
    for (const node of list.querySelectorAll(':scope > .post')) this.nodes.set(node.dataset.eventId, node);
    this.listeners = [];
    for (const [direction, node] of Object.entries(this.buttons)) {
      node.hidden = !!day && direction !== 'older';
      const callback = () => void this.read(direction);
      node.addEventListener('click', callback);
      this.listeners.push(() => node.removeEventListener('click', callback));
    }
    // Native anchoring handles late image/frame sizing; explicit read commits
    // restore the current reader position synchronously before painting.
    this.render();
  }

  viewport() {
    const top = Math.max(0, this.toolbar.getBoundingClientRect().bottom);
    return {top, bottom: window.innerHeight};
  }

  current(direction) {
    const {top, bottom} = this.viewport();
    const rows = this.rows;
    const measured = new Map();
    const rect = index => {
      if (!measured.has(index)) measured.set(index, rows[index].getBoundingClientRect());
      return measured.get(index);
    };
    if (rows.length) {
      const first = lowerBound(rows.length, index => rect(index).bottom <= top + 1);
      if (first < rows.length && rect(first).top < bottom - 1) {
        const selected = direction === 'older'
          ? lowerBound(rows.length, index => rect(index).top < bottom - 1) - 1 : first;
        return this.pager.events.get(rows[selected].dataset.eventId);
      }
      // In a gap or outside the timeline, preserve the nearest-row behavior.
      const next = lowerBound(rows.length, index => rect(index).top < top);
      const nearest = next === rows.length || (next > 0 &&
        Math.abs(rect(next - 1).top - top) <= Math.abs(rect(next).top - top)) ? next - 1 : next;
      return this.pager.events.get(rows[nearest].dataset.eventId);
    }
    const events = sortEvents([...this.pager.events.values()]);
    return direction === 'older' ? events.at(-1) : events[0];
  }

  scrollAnchor() {
    const {top} = this.viewport();
    const index = lowerBound(this.rows.length, index => this.rows[index].getBoundingClientRect().bottom <= top + 1);
    const node = this.rows[index];
    return node ? {id: node.dataset.eventId, top: node.getBoundingClientRect().top} : null;
  }

  restorePosition(position) {
    if (!position) return;
    const node = this.nodes.get(position.id);
    if (node) window.scrollBy({top: node.getBoundingClientRect().top - position.top, behavior: 'instant'});
  }

  read(direction) {
    if (this.dead) return Promise.resolve();
    if (this.operation) return this.operation;
    if (this.day && (direction !== 'older' || this.pager.exhausted)) return Promise.resolve();
    // A date archive is traversed once from newest to oldest, irrespective of
    // the viewport. The unfiltered feed keeps its existing viewport controls.
    const screen = this.day ? sortEvents([...this.pager.events.values()]).at(-1)
      : direction === 'latest' ? null : this.current(direction);
    let continuation = this.readCursors[direction];
    if (continuation && continuation.screen !== screen?.id) {
      delete this.readCursors[direction];
      continuation = null;
    }
    const anchor = this.day ? screen : continuation ? continuation.cursor : screen;
    this.operation = (async () => {
      const loadingPosition = this.scrollAnchor();
      Object.values(this.buttons).forEach(node => { node.disabled = true; });
      this.toolbar.setAttribute('aria-busy', 'true');
      this.status.textContent = '読み込み中…';
      this.restorePosition(loadingPosition);
      const checkpoint = this.pager.snapshot();
      try {
        const page = await this.pager.load(direction, anchor);
        if (this.dead) return;
        // A request may outlive a user scroll. Capture at commit, not at click.
        const position = this.scrollAnchor();
        const screenAtCommit = this.day ? screen : direction === 'latest' ? null : this.current(direction);
        const reset = (direction === 'latest' || !anchor) && this.pager.complete;
        this.render({reset});
        const finished = this.day && this.pager.exhausted;
        this.status.textContent = this.pager.warning || (finished
          ? (this.pager.events.size ? `${this.day.label}の投稿はここまで（${this.pager.events.size}件）` : `${this.day.label}の投稿はない`)
          : page.length ? `${page.length}件を読み込んだ` : 'この範囲に新しく読み込める投稿はない');
        if (direction === 'latest' && this.pager.complete) {
          window.scrollTo({top: Math.max(0, window.scrollY + this.start.getBoundingClientRect().top), behavior: 'instant'});
        } else this.restorePosition(position);
        if (reset) this.readCursors = {};
        else if (!this.day && page.length && screenAtCommit?.id === screen?.id) {
          const boundary = direction === 'older' ? page.at(-1) : page[0];
          this.readCursors[direction] = {screen: this.current(direction)?.id, cursor: {id: boundary.id, created_at: boundary.created_at}};
        } else if (screenAtCommit?.id !== screen?.id) delete this.readCursors[direction];
      } catch (error) {
        this.pager.restore(checkpoint);
        if (!this.dead) {
          const position = this.scrollAnchor();
          this.render();
          this.status.textContent = `${error?.message || '投稿を取得できなかった'}。表示中の投稿と読み込み位置は保持した。`;
          this.restorePosition(position);
        }
      } finally {
        Object.entries(this.buttons).forEach(([direction, node]) => {
          node.disabled = !!this.day && (direction !== 'older' || this.pager.exhausted);
        });
        this.toolbar.removeAttribute('aria-busy');
      }
    })().finally(() => { this.operation = null; });
    return this.operation;
  }

  render() {
    const events = sortEvents([...this.pager.events.values()]);
    const ids = new Set(events.map(event => event.id));
    this.list.querySelector('.empty-state')?.remove();
    for (const [id, node] of this.nodes) {
      if (!ids.has(id)) {
        disposeEmbeds(node);
        node.remove();
        this.nodes.delete(id);
      }
    }
    const additions = [];
    const rows = [];
    let cursor = this.list.firstElementChild;
    for (const event of events) {
      let node = this.nodes.get(event.id);
      if (!node) {
        const template = document.createElement('template');
        template.innerHTML = renderPostHTML(event, {basePath: this.basePath});
        node = template.content.firstElementChild;
        this.nodes.set(event.id, node);
        additions.push(node);
      }
      if (node !== cursor) this.list.insertBefore(node, cursor);
      else cursor = cursor.nextElementSibling;
      rows.push(node);
    }
    this.rows = rows;
    if (!events.length) {
      const message = document.createElement('p');
      message.className = 'empty-state';
      message.textContent = this.day
        ? (this.pager.exhausted ? '指定日の投稿はない。' : '指定日の投稿を「下」で読み込む。')
        : '「最新」で投稿を読み込む。';
      this.list.append(message);
    }
    // Only new rows need media discovery after an append. On the initial
    // render, mount existing server-rendered rows once as well.
    if (!this.mounted) { mountEmbeds(this.list); this.mounted = true; }
    else for (const node of additions) mountEmbeds(node);
  }

  dispose() {
    this.dead = true;
    this.listeners.splice(0).forEach(remove => remove());
    disposeEmbeds(this.list);
    this.reader.close();
  }
}

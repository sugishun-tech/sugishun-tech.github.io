'use strict';
const paths = {
  search: '<circle cx="10.5" cy="10.5" r="7.5"/><path d="m16 16 5 5"/>',
  history: '<path d="M3 4v5h5M3.5 9a9 9 0 1 1 .3 7M12 7v5l3 2"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  order: '<path d="M12 4v16m-6-6 6 6 6-6"/>',
  right: '<path d="m9 5 7 7-7 7"/>',
  sliders:
    '<path d="M3 7h3m5 0h10M3 17h10m5 0h3"/><circle cx="8.5" cy="7" r="2.5"/><circle cx="15.5" cy="17" r="2.5"/>',
  keyboard:
    '<rect x="1.5" y="5" width="21" height="14" rx="2"/><path d="M5 9h.2m3.3 0h.2m3.3 0h.2m3.3 0h.2M19 9h.2M5 12h.2m3.3 0h.2m3.3 0h.2m3.3 0h.2M19 12h.2M8 15.5h8"/>',
  link: '<path d="m10 13.9a5 5 0 0 0 7-.3l3-3a5 5 0 0 0-7-7L11 5M14 10.1a5 5 0 0 0-7 .3l-3 3a5 5 0 0 0 7 7l2-1.5"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  menu: '<path d="M3 6h18M3 12h18M3 18h18"/>',
};
function icon(name) {
  return (
    '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
    paths[name] +
    '</svg>'
  );
}
document.querySelectorAll('[data-icon]').forEach((el) => (el.outerHTML = icon(el.dataset.icon)));
const menu = document.getElementById('menu');
menu.onclick = () =>
  menu.setAttribute('aria-expanded', String(document.querySelector('nav').classList.toggle('open')));
document.addEventListener('click', (e) => {
  if (!menu.contains(e.target)) {
    document.querySelector('nav').classList.remove('open');
    menu.setAttribute('aria-expanded', 'false');
  }
});

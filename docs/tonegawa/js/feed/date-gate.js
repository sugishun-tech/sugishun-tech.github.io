// Runs before the first paint: an archive query must not flash unrelated SSR
// posts while the application module and its dependencies are still loading.
(() => {
  const values = new URLSearchParams(location.search).getAll('date');
  if (values.length > 1 || values.some(value => value.trim())) {
    document.documentElement.setAttribute('data-date-pending', '');
  }
})();

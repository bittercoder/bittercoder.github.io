// Light / dark toggle. Loaded in <head> so the saved choice applies before first paint.
(() => {
  const root = document.documentElement;
  const media = matchMedia('(prefers-color-scheme: dark)');
  // A cookie on the parent domain lets bittercoder.net and the blog share the choice.
  const shared = /(^|\.)bittercoder\.net$/.test(location.hostname);
  let saved;
  try { saved = (document.cookie.match(/(?:^|; )theme=(light|dark)/) || [])[1] || localStorage.getItem('theme'); } catch {}
  if (saved === 'light' || saved === 'dark') root.dataset.theme = saved;
  const isDark = () => root.dataset.theme ? root.dataset.theme === 'dark' : media.matches;
  const svg = body => `<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">${body}</svg>`;
  const sun = svg('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M19 5l-1.5 1.5M6.5 17.5L5 19"/>');
  const moon = svg('<path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/>');
  addEventListener('DOMContentLoaded', () => {
    const button = document.getElementById('theme');
    if (!button) return;
    const paint = () => {
      const label = `Switch to ${isDark() ? 'light' : 'dark'} mode`;
      button.innerHTML = isDark() ? sun : moon;
      button.setAttribute('aria-label', label);
      button.title = label;
    };
    button.hidden = false;
    button.addEventListener('click', () => {
      const next = isDark() ? 'light' : 'dark';
      root.dataset.theme = next;
      try { localStorage.setItem('theme', next); } catch {}
      try { if (shared) document.cookie = `theme=${next}; domain=.bittercoder.net; path=/; max-age=31536000; SameSite=Lax`; } catch {}
      paint();
    });
    media.addEventListener('change', paint);
    new MutationObserver(paint).observe(root, { attributeFilter: ['data-theme'] });
    paint();
  });
})();

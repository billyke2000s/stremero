'use strict';
// On phones the top menu scrolls sideways: bring the open tab into view, and fade the
// right edge (see shell.css) while there are more tabs to scroll to.
(() => {
  const FADE = 56;
  const bar = document.querySelector('.topbar');
  const tab = bar.querySelector('[aria-current="page"]');
  const update = () => bar.classList.toggle('can-scroll', bar.scrollLeft + bar.clientWidth < bar.scrollWidth - 4);
  if (tab) bar.scrollLeft = tab.offsetLeft + tab.offsetWidth + FADE - bar.clientWidth;
  bar.addEventListener('scroll', update, { passive: true });
  new ResizeObserver(update).observe(bar);
  update();
})();

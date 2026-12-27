'use strict';
// Sizes the scrolling style pickers (Transitions, Intros) so a row is always cut off part-way.
// A box that ends exactly on a row looks complete, and people miss the styles below it.
(() => {
  const FULL_VIEW = 2.2;     // rows shown when they fit in half the screen
  const SHORT_VIEW = 1.4;    // rows shown on short screens, so the preview stays close

  for (const grid of document.querySelectorAll('.scrollable-styles')) {
    const fit = () => {
      const card = [...grid.children].find(item => !item.hidden);
      const height = card ? card.getBoundingClientRect().height : 0;
      if (!height) return;
      const style = getComputedStyle(grid);
      const gap = parseFloat(style.rowGap) || 0;
      const boxHeight = rows => (parseFloat(style.paddingTop) || 0) + rows * height + Math.floor(rows) * gap;
      // clientHeight, not innerHeight: it stays put when a phone's address bar slides away.
      const fits = boxHeight(FULL_VIEW) <= document.documentElement.clientHeight / 2;
      grid.style.maxHeight = Math.round(boxHeight(fits ? FULL_VIEW : SHORT_VIEW)) + 'px';
    };
    const sizes = new ResizeObserver(fit);
    const watchCards = () => {
      sizes.disconnect();
      for (const card of grid.children) sizes.observe(card);
      fit();
    };
    new MutationObserver(watchCards).observe(grid, { childList: true });
    addEventListener('resize', fit);
    watchCards();
  }
})();

// Staggered list rows, on every page: rows fade and rise into place one after another when they come into view, when a tab
// opens, and when a table or list is drawn again (a new choice, a re-sort, a filter). Rows further down do the same as you
// scroll to them. Nothing happens for readers who ask for reduced motion. To undo: remove this file's injection
// (11_build_site.py, 30_families.py).
(() => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) return;
  const ROWS = 'tbody > tr, ul > li, ol > li, .ei-erow, .ei-lrow, .ei-dsecbar';
  const SKIP = 'header, nav, [role="tablist"], [data-nostagger], .ei-carstage, svg, select';
  const STEP = 28, MAX = 18;
  const css = document.createElement('style');
  css.textContent = '@keyframes ei-stg-in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}'
    + '.ei-stgw{opacity:0}.ei-stg{animation:ei-stg-in .42s cubic-bezier(.2,.8,.2,1) both;animation-delay:calc(var(--stg,0) * ' + STEP + 'ms)}'
    + '@media print{.ei-stgw{opacity:1}}';
  document.head.append(css);
  const io = new IntersectionObserver((es) => {
    const n = new Map();   // count per list, so each list staggers from its own first row
    es.forEach((e) => {
      if (!e.isIntersecting) return;
      const el = e.target, k = el.parentElement, i = n.get(k) || 0; n.set(k, i + 1);
      io.unobserve(el); el.classList.remove('ei-stgw', 'ei-stg'); void el.offsetWidth;
      el.style.setProperty('--stg', Math.min(i, MAX)); el.classList.add('ei-stg');
    });
  }, {rootMargin: '0px 0px -4% 0px'});
  const watch = (el) => { if (el.closest(SKIP)) return; el.classList.remove('ei-stg'); el.classList.add('ei-stgw'); io.unobserve(el); io.observe(el); };
  const add = (root) => {
    if (root.nodeType !== 1 || root.closest(SKIP)) return;
    if (root.matches(ROWS)) watch(root);
    root.querySelectorAll(ROWS).forEach(watch);
  };
  document.addEventListener('animationend', (e) => { if (e.animationName === 'ei-stg-in') e.target.classList.remove('ei-stg'); });
  new MutationObserver((ms) => ms.forEach((m) => {
    if (m.type === 'childList') m.addedNodes.forEach(add);
    else if (!m.target.hidden) add(m.target);   // a page or panel just opened: play its rows again
  })).observe(document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['hidden']});
  add(document.body);
})();

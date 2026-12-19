// TEST (design): three effects on the Development tab only. Remove this file's injection in 11_build_site.py, and the
// devfx.css block, to undo. Everything here is skipped or made instant when the reader asks for reduced motion.
const FX_STILL = matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---- 1. dark-mode wipe: a moon/sun button on the Development page; the dark look spreads from the button as a circle ----
{ const page = document.getElementById('dev');
  if (page) {
    const btn = document.createElement('button'); btn.type = 'button'; btn.className = 'ei-darkbtn';
    const set = (on) => { document.documentElement.classList.toggle('ei-devdark', on); btn.setAttribute('aria-pressed', String(on));
      btn.setAttribute('aria-label', on ? 'Light mode' : 'Dark mode'); btn.title = on ? 'Light mode' : 'Dark mode'; btn.textContent = on ? '☀' : '☾'; };
    let dark = false; set(false);
    btn.addEventListener('click', () => {
      const r = btn.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
      const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
      dark = !dark;
      if (FX_STILL || !document.startViewTransition) { set(dark); return; }
      document.startViewTransition(() => set(dark)).ready.then(() => {
        document.documentElement.animate({clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${far}px at ${x}px ${y}px)`]},
          {duration: 650, easing: 'cubic-bezier(.6,0,.3,1)', pseudoElement: '::view-transition-new(root)'});
      });
    });
    page.prepend(btn);
    // dark is for the Development tab only: off on any other tab, back on when the reader returns
    const sync = () => document.documentElement.classList.toggle('ei-devdark', dark && !page.hidden);
    new MutationObserver(sync).observe(page, {attributes: true, attributeFilter: ['hidden']});
  }
}

// ---- 2. number odometer: the report card's big numbers roll, digit by digit, from the last state's figures ----
{ const host = document.querySelector('[data-draw="dcard"]'), last = new Map();
  if (host) {
    let busy = false;
    const roll = () => {
      if (busy) return; busy = true;
      host.querySelectorAll('.ei-dtile').forEach((t) => {
        const lab = t.querySelector('.ei-dtl')?.textContent, b = t.querySelector('b'); if (!lab || !b) return;
        const txt = b.textContent, prev = last.get(lab); last.set(lab, txt);
        if (FX_STILL || !/\d/.test(txt)) return;
        b.setAttribute('aria-label', txt); b.textContent = '';
        const cols = [];
        [...txt].forEach((ch, i) => {
          if (!/\d/.test(ch)) { const s = document.createElement('span'); s.textContent = ch; s.setAttribute('aria-hidden', 'true'); b.append(s); return; }
          const w = document.createElement('span'); w.className = 'ei-odo'; w.setAttribute('aria-hidden', 'true');
          const strip = document.createElement('span'); strip.className = 'ei-odos'; strip.textContent = '0123456789';
          const from = prev && prev.length === txt.length && /\d/.test(prev[i]) ? +prev[i] : 0;
          strip.style.transform = `translateY(${-from}em)`; w.append(strip); b.append(w); cols.push([strip, +ch, i]);
        });
        requestAnimationFrame(() => requestAnimationFrame(() => cols.forEach(([s, d, i]) => {
          s.style.transitionDelay = (i * 40) + 'ms'; s.style.transform = `translateY(${-d}em)`; })));
      });
      busy = false;
    };
    new MutationObserver((m) => { if (m.some((x) => x.target === host)) roll(); }).observe(host, {childList: true});
    roll();
  }
}

// ---- 3. depth carousel: the "The figures" topic cards turn on a 3D ring; the centre card opens its topic ----
{ const grids = [...document.querySelectorAll('#dev-home .ei-devgrid')], grid = grids[1];
  if (grid) {
    const tiles = [...grid.children], n = tiles.length; let at = 0;
    const wrap = document.createElement('div'); wrap.className = 'ei-car'; wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-roledescription', 'carousel'); wrap.setAttribute('aria-label', 'The figures: topics');
    grid.before(wrap); wrap.append(grid); grid.classList.add('ei-carstage');
    const nav = document.createElement('div'); nav.className = 'ei-carnav';
    const prev = document.createElement('button'), next = document.createElement('button'), dots = document.createElement('div');
    prev.type = next.type = 'button'; prev.className = next.className = 'ei-carbtn'; prev.textContent = '‹'; next.textContent = '›';
    prev.setAttribute('aria-label', 'Previous topic'); next.setAttribute('aria-label', 'Next topic'); dots.className = 'ei-cardots';
    tiles.forEach((t, i) => { const d = document.createElement('button'); d.type = 'button'; d.setAttribute('aria-label', 'Show ' + t.querySelector('b').textContent); d.onclick = () => go(i); dots.append(d); });
    nav.append(prev, dots, next); wrap.append(nav);
    const go = (i) => { at = (i + n) % n; place(); };
    function place() {
      if (!grid.clientWidth) return;   // hidden while a topic is open: lay out again when it shows
      const step = Math.min(200, grid.clientWidth / 4.2);
      tiles.forEach((t, i) => {
        let o = i - at; if (o > n / 2) o -= n; if (o < -n / 2) o += n;
        const a = Math.abs(o);
        t.style.transform = `translateX(calc(-50% + ${o * step}px)) translateZ(${-a * 150}px) rotateY(${-o * 32}deg)`;
        t.style.opacity = a > 2 ? 0 : 1 - a * 0.18; t.style.zIndex = 100 - a; t.style.filter = a ? `brightness(${1 - a * 0.08})` : '';
        t.style.pointerEvents = a > 2 ? 'none' : ''; t.tabIndex = a > 2 ? -1 : 0;
        t.classList.toggle('is-front', !o); t.setAttribute('aria-current', String(!o));
      });
      [...dots.children].forEach((d, i) => d.setAttribute('aria-pressed', String(i === at)));
    }
    // a side card comes to the front first; only the front card opens its topic
    tiles.forEach((t, i) => t.addEventListener('click', (e) => { if (i !== at) { e.stopImmediatePropagation(); e.preventDefault(); go(i); } }, true));
    tiles.forEach((t, i) => t.addEventListener('focus', () => { if (i !== at) go(i); }));
    prev.onclick = () => go(at - 1); next.onclick = () => go(at + 1);
    wrap.addEventListener('keydown', (e) => { if (e.key === 'ArrowLeft') { go(at - 1); tiles[at].focus({preventScroll: true}); } if (e.key === 'ArrowRight') { go(at + 1); tiles[at].focus({preventScroll: true}); } });
    let x0 = null; grid.addEventListener('pointerdown', (e) => { x0 = e.clientX; });
    grid.addEventListener('pointerup', (e) => { if (x0 !== null && Math.abs(e.clientX - x0) > 40) { go(at + (e.clientX < x0 ? 1 : -1)); } x0 = null; });
    new ResizeObserver(place).observe(grid); place();
  }
}

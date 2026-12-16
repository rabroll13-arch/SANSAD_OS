// ---- Governments: who won the most seats at each latest assembly election, who formed the government, and who governs now ----
// GOV is put in by the build: seats from this site's ECI results, governments from dashboard/state_government.csv (Anantam IAS).
const GOV = [];
const GPC = {BJP: '#e8590c', INC: '#1c6dd0'}, GOTH = '#7a7266', GDIM = '#ddd2c0';
const GALC = {NDA: '#e8590c', 'Congress-led bloc': '#1c6dd0', Neither: '#7a7266'};
const gcol = (p) => GPC[p] || GOTH;
const gdate = (d) => { const [y, m, dd] = d.split('-').map(Number); return new Date(Date.UTC(y, m - 1, dd)).toLocaleDateString('en-GB', {day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'}); };
let gSort = 'state', gAl = '';
const gel = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s !== undefined) e.textContent = s; return e; };
const gchip = (c, label) => { const s = gel('span', 'ei-gchip'); const i = gel('i'); i.style.background = c; s.append(i, label); return s; };

dash.draw('govhead', (el) => {
  const n = GOV.length, top = GOV.filter((r) => r.top === r.formed_party).length, own = GOV.filter((r) => r.formed_seats >= r.majority).length, chg = GOV.filter((r) => r.change_note).length;
  const odd = GOV.filter((r) => r.top !== r.formed_party).map((r) => `${r.state} ${r.year}: the ${r.top} won most seats (${r.top_seats}), but the ${r.formed_party} (${r.formed_seats}) formed the government`);
  el.replaceChildren(gel('p', 'ei-etake', `In ${top} of the ${n} states and union territories with an elected assembly, the party that won the most seats at the last election formed the government. ${odd.join('; ')}.`),
    gel('p', 'ei-note', `In ${own}, the governing party won a majority of the seats on its own; in the other ${n - own}, it needed partners or outside support. Since those elections, the Chief Minister has changed in ${chg}: ${GOV.filter((r) => r.change_note).map((r) => r.state).join(', ')}.`));
});
dash.draw('govally', (el) => {
  const k = gel('div', 'ei-seg'); k.setAttribute('role', 'group'); k.setAttribute('aria-label', 'Show governments by alliance');
  [['', `All ${GOV.length}`], ...Object.keys(GALC).map((a) => [a, `${a === 'Neither' ? 'Neither alliance' : a} (${GOV.filter((r) => r.alliance === a).length})`])].forEach(([a, l]) => {
    const b = gel('button', '', l); b.type = 'button'; b.setAttribute('aria-pressed', String(gAl === a));
    if (a) { const i = gel('i', 'ei-gdot'); i.style.background = GALC[a]; b.prepend(i); }
    b.addEventListener('click', () => { gAl = a; dash.draw('govally'); dash.draw('govlist'); }); k.append(b);
  });
  el.replaceChildren(k);
});
dash.draw('govsort', (sel) => {
  if (!sel.options.length) {
    [['state', 'State, A to Z'], ['year', 'Latest election first'], ['seats', 'Most seats first'], ['share', 'Biggest win first']].forEach(([v, l]) => sel.append(new Option(l, v)));
    sel.addEventListener('change', () => { gSort = sel.value; dash.draw('govlist'); });
  }
  sel.value = gSort;
});
// one bar per state: every seat in the assembly, the largest party first, then the governing party if different; the line is the majority mark
const gbar = (r) => {
  const W = 100, svg = d3.create('svg').attr('viewBox', `0 0 ${W} 14`).attr('preserveAspectRatio', 'none').attr('class', 'ei-gbar').attr('role', 'img')
    .attr('aria-label', `${r.top} ${r.top_seats} of ${r.seats} seats${r.formed_party !== r.top ? `, ${r.formed_party} ${r.formed_seats}` : ''}; ${r.majority} needed for a majority`);
  const parts = [[r.top, r.top_seats]]; if (r.formed_party !== r.top) parts.push([r.formed_party, r.formed_seats]);
  let x = 0;
  parts.forEach(([p, s]) => { const w = W * s / r.seats; svg.append('rect').attr('x', x).attr('y', 1).attr('width', Math.max(0, w - 0.4)).attr('height', 12).attr('rx', 1).style('fill', gcol(p)); x += w; });
  svg.append('rect').attr('x', x).attr('y', 1).attr('width', W - x).attr('height', 12).attr('rx', 1).style('fill', GDIM);
  svg.append('line').attr('x1', W * (r.majority - 0.5) / r.seats).attr('x2', W * (r.majority - 0.5) / r.seats).attr('y1', 0).attr('y2', 14).attr('vector-effect', 'non-scaling-stroke').style('stroke', '#8f3b26').style('stroke-width', 2);
  return svg.node();
};
dash.draw('govlist', (el) => {
  const S = {state: (a, b) => a.state.localeCompare(b.state), year: (a, b) => b.year - a.year || a.state.localeCompare(b.state),
    seats: (a, b) => b.seats - a.seats, share: (a, b) => b.top_seats / b.seats - a.top_seats / a.seats}[gSort];
  const R = GOV.filter((r) => !gAl || r.alliance === gAl).sort(S);
  el.replaceChildren(...R.map((r) => {
    const li = gel('li', 'ei-grow');
    const a = gel('div', 'ei-gst'); a.append(gel('b', '', r.state), gel('span', 'ei-gsub', `Assembly election ${r.year} · ${r.seats} seats`));
    const b = gel('div', 'ei-gseat'); const t = gel('p', 'ei-gline');
    t.append(gchip(gcol(r.top), `${r.top} ${r.top_seats}`), gel('span', 'ei-gsub', ` most seats · ${r.majority} for a majority${r.second ? ` · next: ${r.second} ${r.second_seats}` : ''}`));
    b.append(t, gbar(r));
    const c = gel('div', 'ei-ggov');
    const same = r.formed_party === r.top, own = r.formed_seats >= r.majority;
    c.append(gel('p', 'ei-gk', 'Formed the government'));
    const f = gel('p', 'ei-gline'); f.append(gchip(gcol(r.formed_party), r.formed_party), ` ${r.formed_cm}`); c.append(f);
    c.append(gel('p', 'ei-gsub', `${same ? 'The largest party' : `Not the largest party: ${r.formed_seats} seats`} · ${own ? 'majority on its own' : 'needed partners or support'}`));
    const d = gel('div', 'ei-gnow'); d.append(gel('p', 'ei-gk', 'Chief Minister now'));
    const n = gel('p', 'ei-gline'); n.append(gchip(gcol(r.cm_party), r.cm_label), ` ${r.cm}`); d.append(n);
    const al = gel('p', 'ei-gsub'); al.append(`Since ${gdate(r.cm_since)} · `, gchip(GALC[r.alliance], r.alliance === 'Neither' ? 'Neither alliance' : r.alliance)); d.append(al);
    if (r.change_note) d.append(gel('p', 'ei-gnote', r.change_note + '.'));
    if (r.note) d.append(gel('p', 'ei-gnote', r.note + '.'));
    li.append(a, b, c, d); return li;
  }));
});
// ---- states ranked by the size of their economy and how fast it grew, with their latest elections ----
// Net State Domestic Product at constant 2011-12 prices (RBI Table 6), so growth is real growth. Only election years are known, not poll dates.
// Kept simple on purpose: growth is put in three labelled, colour-coded groups; the exact figure is beside the label.
let eGrowBy = 'size', eGrowDir = -1;
function egrowRows() {
  const R = erows().filter((r) => r.measure === 'nsdp' && r.base_year === '2011-12' && r.prices === 'constant' && num(r.value) !== null && r.state !== 'India');
  const by = d3.group(R, (r) => r.state), cnt = d3.rollup(R, (v) => v.length, (r) => r.year);
  const most = d3.max(cnt.values()), want = [...cnt.entries()].filter(([, n]) => n >= most * 0.8).map(([y]) => y).sort().pop();
  const G = new Map(GOV.map((g) => [ename(g.state), g]));
  const D = [...by.entries()].map(([st, v]) => {
    const pts = v.map((r) => ({y: r.year, v: num(r.value)})).sort((a, b) => a.y.localeCompare(b.y));
    const upto = pts.filter((p) => p.y <= want), last = upto[upto.length - 1]; if (!last) return null;
    const i = pts.indexOf(last), ten = i >= 10 ? pts[i - 10] : null, prev = i >= 1 ? pts[i - 1] : null;
    const yoy = pts.slice(1, i + 1).map((p, k) => ({y: p.y, g: 100 * (p.v / pts[k].v - 1)}));
    return {state: st, y: last.y, size: last.v, g10: ten ? 100 * (Math.pow(last.v / ten.v, 1 / 10) - 1) : null, g1: prev ? 100 * (last.v / prev.v - 1) : null, from: ten ? ten.y : '', yoy, gov: G.get(st) || null};
  }).filter(Boolean);
  const rank = {}; ['size', 'g10', 'g1'].forEach((k) => { rank[k] = new Map(D.filter((d) => d[k] !== null).sort((a, b) => b[k] - a[k]).map((d, i) => [d.state, i + 1])); });
  return {want, D, rank};
}
const elakhcr = (v) => '₹' + (v / 1e5).toFixed(v >= 1e6 ? 1 : 2) + ' lakh crore';
// three growth groups, a word and a colour each: the colour never stands alone
const EGB = [[7, 'Fast', '#2f9e8f', '#1f1a14'], [5, 'Steady', '#b07f00', '#1f1a14'], [-1e9, 'Slow', '#c8452f', '#1f1a14']];
const egband = (g) => EGB.find(([t]) => g >= t);
const egchip = (g) => {
  const s = document.createElement('span'); if (g === null) { s.textContent = '—'; return s; }
  const [, w, c, t] = egband(g); s.className = 'ei-gchip'; s.style.background = c; s.style.color = t; s.textContent = `${w} · ${g.toFixed(1)}%`; return s;
};
const GCOLS = [['state', 'State'], ['size', 'How big its economy is'], ['g10', 'Growth each year, last 10 years'], ['g1', 'Growth in the latest year'], ['fell', 'Years the economy shrank'], ['ae', 'Last state election']];
dash.draw('egrowhead', (tr) => {
  tr.replaceChildren(...GCOLS.map(([k, t]) => {
    const c = document.createElement('th');
    if (k === 'fell') { c.textContent = t; return c; }
    c.setAttribute('aria-sort', eGrowBy === k ? (eGrowDir < 0 ? 'descending' : 'ascending') : 'none');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-sortbtn'; b.textContent = t + (eGrowBy === k ? (eGrowDir < 0 ? ' ↓' : ' ↑') : '');
    b.title = 'Sort by this column';
    b.onclick = () => { if (eGrowBy === k) eGrowDir = -eGrowDir; else { eGrowBy = k; eGrowDir = k === 'state' ? 1 : -1; } dash.draw('egrowhead'); dash.draw('egrow'); };
    c.append(b); return c;
  }));
});
dash.draw('egrow', (tb) => {
  const {want, D, rank} = egrowRows(), n = D.length, smax = d3.max(D, (d) => d.size) || 1;
  const key = (d) => eGrowBy === 'state' ? d.state : eGrowBy === 'ae' ? (d.gov ? d.gov.year : -1) : d[eGrowBy];
  const S = [...D].sort((a, b) => { const x = key(a), y = key(b); if (x === null) return 1; if (y === null) return -1; return eGrowBy === 'state' ? eGrowDir * x.localeCompare(y) : eGrowDir * (x - y) || a.state.localeCompare(b.state); });
  tb.replaceChildren(...S.map((d) => {
    const tr = document.createElement('tr'); if (d.state === eState) tr.className = 'on';
    const c1 = tr.insertCell(), b = document.createElement('button'); b.type = 'button'; b.className = 'ei-erow'; b.textContent = d.state + (d.y !== want ? ` (${d.y} figures)` : '');
    b.setAttribute('aria-pressed', String(d.state === eState)); b.onclick = () => epick(d.state); c1.append(b);
    // size: a bar against the biggest state, the amount, and its place
    const c2 = tr.insertCell(); c2.className = 'ei-gsize';
    const bar = document.createElement('i'); bar.style.width = (100 * d.size / smax).toFixed(1) + '%';
    const amt = document.createElement('span'); amt.textContent = elakhcr(d.size);
    const rk = document.createElement('small'); rk.textContent = `${ord(rank.size.get(d.state))} biggest of ${n}`;
    c2.append(amt, rk, bar);
    const c3 = tr.insertCell(); c3.append(egchip(d.g10)); if (d.g10 !== null) { const r = document.createElement('small'); r.className = 'ei-grk'; r.textContent = `${ord(rank.g10.get(d.state))} fastest`; c3.append(r); }
    const c4 = tr.insertCell(); c4.append(egchip(d.g1)); if (d.g1 !== null) { const r = document.createElement('small'); r.className = 'ei-grk'; r.textContent = d.y; c4.append(r); }
    // the years it shrank, in words
    const c5 = tr.insertCell(), fell = d.yoy.filter((p) => p.g < 0);
    if (!fell.length) { const s = document.createElement('span'); s.className = 'ei-gok'; s.textContent = '✓ Grew every year'; c5.append(s); }
    else fell.forEach((p) => { const s = document.createElement('span'); s.className = 'ei-gfell'; s.textContent = `▼ ${p.y} (${p.g.toFixed(1)}%)`; c5.append(s); });
    const c6 = tr.insertCell(); c6.className = 'ei-gel';
    if (d.gov) {
      const s = document.createElement('span'); s.textContent = d.gov.year;
      const t = document.createElement('small'), dot = document.createElement('i'); dot.className = 'ei-gdot'; dot.style.background = GPC[d.gov.formed_party] || GOTH;
      t.append(dot, `${epname(d.gov.formed_party)} formed the government`); c6.append(s, t);
    } else c6.textContent = 'No state assembly';
    return tr;
  }));
});
// the headline: three plain sentences before the table
dash.draw('egrownote', (el) => {
  const {want, D, rank} = egrowRows(); el.replaceChildren(); if (!D.length) { el.textContent = 'No figures loaded.'; return; }
  const first = (k) => D.find((d) => rank[k].get(d.state) === 1), last = (k) => D.find((d) => rank[k].get(d.state) === rank[k].size);
  const big = first('size'), fast = first('g10'), slow = last('g10'), cnt = (w) => D.filter((d) => d.g10 !== null && egband(d.g10)[1] === w).length;
  const fell = D.filter((d) => d.yoy.some((p) => p.g < 0)).length;
  const ul = document.createElement('ul'); ul.className = 'ei-gsum';
  [`Biggest economy: ${big.state}, ${elakhcr(big.size)} in ${want}.`,
   `Fastest growing over the last 10 years: ${fast.state}, ${fast.g10.toFixed(1)}% a year. Slowest: ${slow.state}, ${slow.g10.toFixed(1)}% a year.`,
   `${cnt('Fast')} states grew fast, ${cnt('Steady')} steadily and ${cnt('Slow')} slowly. ${fell} of ${D.length} shrank in at least one year, mostly in 2020-21, the Covid year.`]
    .forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); });
  el.append(ul);
});

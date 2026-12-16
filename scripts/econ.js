// ---- Economy: a map of states coloured like the Map tab (party, income or turnout), and the 2024 Lok Sabha vote beside it ----
// Reads state_economy (RBI Handbook), seats (Lok Sabha 2024 results) and shapes (the Map tab's seat outlines).
// Income figures stay on the 2011-12 base year: older base years are not comparable and are not drawn.
// Colours are the Map tab's: BJP, INC and SP have their own colour, every other party is grey and named on the map.
const EPC = {BJP: '#e8590c', INC: '#1c6dd0', SP: '#0f8a5f'}, EGREY = '#a39d93', ENODATA = 'url(#enodata)';
// no figure: a grey hatch, so a missing state never looks like empty background. One pattern for every map on the page; legends use the same stripes in CSS
const ENOBG = 'repeating-linear-gradient(45deg, #b9ad99 0 3px, #e7ddcb 3px 6px)', ebg = (c) => c === ENODATA ? ENOBG : c;
(() => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.setAttribute('width', '0'); s.setAttribute('height', '0'); s.setAttribute('aria-hidden', 'true'); s.style.position = 'absolute';
  s.innerHTML = '<defs><pattern id="enodata" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><rect width="6" height="6" fill="#e7ddcb"/><rect width="3" height="6" fill="#b9ad99"/></pattern></defs>'; document.body.append(s); })();
// turnout: slate to white, so it never reads as a party colour (INC is blue)
const ERAMP = ['#efe6d4', '#d8c6a3', '#b89a6c', '#8f6b3c', '#5e4120'];
// income heat: blue (poorest) through teal and green to yellow (richest), checked for colour-blind separation and contrast on the dark card
const EHEAT = ['#eef3c2', '#a8d58f', '#3fae8e', '#2a7fb0', '#3d4a9e'];
const eramp = () => eColor === 'income' ? EHEAT : ERAMP;
// income bins are multiples of India's own figure, so they hold for any year and either price basis
const EBINS = {income: [0.75, 1, 1.25, 1.75], turnout: [55, 62, 70, 78]};
const ELAB = {income: ['Under 0.75× India', '0.75–1× India', '1–1.25× India', '1.25–1.75× India', '1.75× India and over'], turnout: ['Under 55%', '55–62%', '62–70%', '70–78%', '78% and over']};
// four sector groups, fixed order. Soft, light tones kept clear of the party hues (BJP orange, INC blue, SP green), with dark labels on them
const EGROUPS = [['Farming', '#e8d9b0', '#1f1a14'], ['Industry', '#a7bfe0', '#1f1a14'], ['Construction', '#e0b0a0', '#1f1a14'], ['Services', '#5e5a54', '#fbf6ec']];   // name, fill, text on it
const etxt = (k) => (EGROUPS.find(([g]) => g === k) || [])[2] || '#1f1a14';
// Services is dark, so its map gets its own warm-grey scale; the others build theirs from their fill
const ESRAMP = {Services: ['#efe9df', '#d2c9bb', '#a89e8f', '#7d7366', '#544c42']};
// party codes readers may not know, in the short form newspapers use; the full name comes from parties.csv
const ESHORT = {SHSUBT: 'Shiv Sena (UBT)', NCPSP: 'NCP (SP)', SHS: 'Shiv Sena', LJPRV: 'LJP (RV)', AAAP: 'AAP', JKN: 'JKNC', IND: 'Independent', JnP: 'Janasena', 'CPI(ML)(L)': 'CPI(ML)L', BHRTADVSIP: 'BAP', ASPKR: 'ASP (KR)', AJSUP: 'AJSU', HAMS: 'HAM (S)', ADAL: 'Apna Dal (S)', VOTPP: 'VPP'};
const epname = (p) => ESHORT[p] || p;
const egroup = (s) => /^Agriculture/i.test(s) ? 'Farming' : /^(Mining|Manufacturing|Electricity)/i.test(s) ? 'Industry' : s === 'Construction' ? 'Construction' : s === 'Total' ? null : 'Services';
let eYear = '', ePrice = 'current', eState = '', eColor = 'party';
const erows = () => rowsOf('state_economy');
const rupee = (v) => '₹' + Math.round(v).toLocaleString('en-IN');
const lakh = (v) => !v ? '0' : v >= 1e5 ? `₹${+(v / 1e5).toFixed(1)}L` : `₹${Math.round(v / 1e3)}k`;
const PRICE = {current: 'current prices', constant: 'constant 2011-12 prices'};
// the election files and the RBI spell two names differently
const ENAME = {'NCT OF Delhi': 'NCT of Delhi', 'Jammu and Kashmir': 'Jammu & Kashmir'};
const ename = (s) => ENAME[s] || s;
const eshort = (s) => ({'Andaman & Nicobar Islands': 'A&N Islands', 'Dadra & Nagar Haveli and Daman & Diu': 'DNH & DD'})[s] || s;
// per person, 2011-12 base, one price basis
const epc = () => erows().filter((r) => r.measure === 'per_capita_nsdp' && r.base_year === '2011-12' && r.prices === ePrice && num(r.value) !== null);
function eyears() {
  const n = d3.rollup(epc().filter((r) => r.state !== 'India'), (v) => v.length, (r) => r.year);
  return [...n.entries()].sort((a, b) => b[0].localeCompare(a[0]));
}
// the default year is the latest one most states have reported
function eyearNow() {
  const ys = eyears(); if (!ys.length) return '';
  if (ys.some(([y]) => y === eYear)) return eYear;
  const most = d3.max(ys, (d) => d[1]);
  return (ys.find(([, n]) => n >= most * 0.8) || ys[0])[0];
}
function eranked() {
  const y = eyearNow(), rows = epc().filter((r) => r.year === y);
  const india = rows.find((r) => r.state === 'India');
  const S = rows.filter((r) => r.state !== 'India').map((r) => ({state: r.state, v: num(r.value)})).sort((a, b) => b.v - a.v);
  S.forEach((s, i) => { s.rank = i + 1; });
  return {y, S, india: india ? num(india.value) : null};
}
// Lok Sabha 2024, per state: seats won by each party, the party with the most seats (or a tie), and turnout
let ESUM = null;
function esum() {
  const seats = rowsOf('seats').filter((s) => s.election === 'LS2024');
  if (ESUM && ESUM.n === seats.length) return ESUM.m;
  const m = new Map();
  d3.groups(seats, (s) => ename(s.state)).forEach(([st, v]) => {
    const parties = d3.rollups(v, (x) => x.length, (x) => x.party).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
    const top = parties.filter((p) => p[1] === parties[0][1]).map((p) => p[0]);
    const c = v.filter((x) => num(x.voters) > 0), el = d3.sum(c, (x) => num(x.electors)), vo = d3.sum(c, (x) => num(x.voters));   // an unopposed seat has no poll
    m.set(st, {state: st, seats: v.length, parties, lead: top.length === 1 ? top[0] : null, tie: top.length > 1 ? top : null, turnout: el ? 100 * vo / el : null});
  });
  ESUM = {n: seats.length, m}; return m;
}
const epcol = (p) => EPC[p] || EGREY;
const eleadText = (s) => !s ? '—' : s.tie ? s.tie.join(' and ') + ' tied' : s.lead;
// the parties with most seats, then "+n more" for the rest
const eseatText = (s, n = 4) => s.parties.slice(0, n).map(([p, k]) => `${epname(p)} ${k}`).join(', ') + (s.parties.length > n ? `, +${s.parties.length - n} more` : '');
// India's own turnout, every contested seat together
let ETURN = null;
function eindiaTurnout() {
  const seats = rowsOf('seats').filter((s) => s.election === 'LS2024' && num(s.voters) > 0);
  if (ETURN && ETURN.n === seats.length) return ETURN.v;
  const el = d3.sum(seats, (x) => num(x.electors)), vo = d3.sum(seats, (x) => num(x.voters));
  ETURN = {n: seats.length, v: el ? 100 * vo / el : null}; return ETURN.v;
}
// a state's income by sector group in one year: {y, g: {Farming: …}, t}; the chosen year if the state has it, else its latest
function emix(st, want) {
  const R = erows().filter((r) => r.measure === 'nsva' && r.state === st && r.prices === ePrice && num(r.value) !== null);
  const ys = [...new Set(R.map((r) => r.year))].sort(); if (!ys.length) return null;
  const at = (y) => { const g = Object.fromEntries(EGROUPS.map(([k]) => [k, 0])); R.filter((r) => r.year === y).forEach((r) => { const k = egroup(r.sector); if (k) g[k] += num(r.value); }); return {y, g, t: d3.sum(EGROUPS, ([k]) => g[k])}; };
  const y = ys.includes(want) ? want : ys.filter((x) => x <= want).pop() || ys[ys.length - 1];
  return {now: at(y), first: at(ys[0]), ys};
}
// the same, added up over every state that reported that year
function emixAll(y) {
  const R = erows().filter((r) => r.measure === 'nsva' && r.year === y && r.prices === ePrice && num(r.value) !== null);
  const g = Object.fromEntries(EGROUPS.map(([k]) => [k, 0])); R.forEach((r) => { const k = egroup(r.sector); if (k) g[k] += num(r.value); });
  return {y, g, t: d3.sum(EGROUPS, ([k]) => g[k]), n: new Set(R.map((r) => r.state)).size};
}
const ord = (n) => n + (n % 100 >= 11 && n % 100 <= 13 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] || 'th');
// ---- state outlines: the Map tab's seat shapes, merged. An edge two seats of one state share is inside the state; the rest is its border ----
let EGEO = null;
function edp(pts, eps) {   // Douglas–Peucker on an open line
  if (pts.length < 3) return pts;
  const keep = new Uint8Array(pts.length); keep[0] = keep[pts.length - 1] = 1;
  const st = [[0, pts.length - 1]];
  while (st.length) {
    const [a, b] = st.pop(), [ax, ay] = pts[a], [bx, by] = pts[b], dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy);
    let md = 0, mi = -1;
    for (let i = a + 1; i < b; i++) { const d = L ? Math.abs(dy * (pts[i][0] - ax) - dx * (pts[i][1] - ay)) / L : Math.hypot(pts[i][0] - ax, pts[i][1] - ay); if (d > md) { md = d; mi = i; } }
    if (md > eps) { keep[mi] = 1; st.push([a, mi], [mi, b]); }
  }
  return pts.filter((p, i) => keep[i]);
}
function ering(r, eps) {   // a closed ring: split at the point farthest from the start, simplify both halves
  if (r.length < 8) return r;
  let mi = 0, md = -1; r.forEach((p, i) => { const d = Math.hypot(p[0] - r[0][0], p[1] - r[0][1]); if (d > md) { md = d; mi = i; } });
  return [...edp(r.slice(0, mi + 1), eps).slice(0, -1), ...edp([...r.slice(mi), r[0]], eps).slice(0, -1)];
}
// area and centre of a ring, written here because the dashboard's own d3 leaves out d3-polygon
const parea = (r) => { let a = 0; for (let i = 0, n = r.length; i < n; i++) { const p = r[i], q = r[(i + 1) % n]; a += p[0] * q[1] - q[0] * p[1]; } return Math.abs(a / 2); };
const pcent = (r) => { let a = 0, x = 0, y = 0; for (let i = 0, n = r.length; i < n; i++) { const p = r[i], q = r[(i + 1) % n], c = p[0] * q[1] - q[0] * p[1]; a += c; x += (p[0] + q[0]) * c; y += (p[1] + q[1]) * c; } return a ? [x / (3 * a), y / (3 * a)] : r[0]; };
function egeo() {
  const sh = rowsOf('shapes'), seats = rowsOf('seats').filter((s) => s.election === 'LS2024');
  if (!sh.length || !seats.length) return null;
  if (EGEO && EGEO.n === sh.length) return EGEO;
  const stOf = new Map(seats.map((s) => [s.id, ename(s.state)])), E = new Map();
  sh.forEach((r) => {
    const st = stOf.get(r.id); if (!st) return;
    const R = typeof r.rings === 'string' ? JSON.parse(r.rings) : r.rings;
    R.forEach((ring) => ring.forEach((a, i) => {
      const b = ring[(i + 1) % ring.length], ka = a.join(','), kb = b.join(','); if (ka === kb) return;
      const k = st + '|' + (ka < kb ? ka + ';' + kb : kb + ';' + ka), e = E.get(k);
      if (e) e.n++; else E.set(k, {st, a: ka, b: kb, n: 1});
    }));
  });
  const by = new Map();
  E.forEach((e) => { if (e.n % 2 === 1) { if (!by.has(e.st)) by.set(e.st, []); by.get(e.st).push([e.a, e.b]); } });
  const S = [];
  by.forEach((edges, st) => {
    const adj = new Map(); edges.forEach((e, i) => e.forEach((p) => { if (!adj.has(p)) adj.set(p, []); adj.get(p).push(i); }));
    const used = new Uint8Array(edges.length), rings = [];
    for (let i = 0; i < edges.length; i++) {
      if (used[i]) continue; used[i] = 1;
      const start = edges[i][0]; let cur = edges[i][1]; const ring = [start, cur];
      while (cur !== start) { const nx = (adj.get(cur) || []).find((j) => !used[j]); if (nx === undefined) break; used[nx] = 1; const e = edges[nx]; cur = e[0] === cur ? e[1] : e[0]; ring.push(cur); }
      if (ring[ring.length - 1] === start) ring.pop();
      const pts = ering(ring.map((s) => s.split(',').map(Number)), 0.012);
      if (pts.length >= 3) rings.push(pts);
    }
    if (!rings.length) return;
    // where the label goes: the middle of the biggest ring
    const big = rings.reduce((a, r) => parea(r) > parea(a) ? r : a, rings[0]), bigA = parea(big);
    // neighbouring seat outlines do not meet exactly, which leaves hundreds of slivers inside a state: drop them, keep islands of any real size
    for (let i = rings.length - 1; i >= 0; i--) { const a = parea(rings[i]); if (a < 0.05 && a < bigA * 0.2) rings.splice(i, 1); }
    S.push({state: st, rings, c: pcent(big), area: d3.sum(rings, parea)});
  });
  EGEO = {n: sh.length, S}; return EGEO;
}
// keep a label only where it does not touch one already placed (boxes: x0, y0, x1, y1); the first in the list wins
const efit = (items) => { const put = []; return items.filter((b) => { if (put.some((q) => b[0] < q[2] + 2 && b[2] + 2 > q[0] && b[1] < q[3] + 1 && b[3] + 1 > q[1])) return false; put.push(b); return true; }); };
const etw = (t, px) => t.length * px * 0.6 + 4;
// ---- colour of a state, by the chosen measure ----
function efill(st, V, india, SUM) {
  const s = SUM.get(st);
  if (eColor === 'party') { if (!s) return ENODATA; if (s.tie) return null; return epcol(s.lead); }   // null: striped
  const v = eColor === 'income' ? (V.has(st) && india ? V.get(st) / india : null) : (s ? s.turnout : null);
  return v === null || v === undefined ? ENODATA : eramp()[EBINS[eColor].filter((b) => v >= b).length];
}
const estateNow = () => eState || (eState = 'Uttar Pradesh');
const eRedraw = () => ['eyear', 'eyear2', 'econnote', 'econfoot', 'emap', 'emapkey', 'eside', 'escatnote', 'escatter', 'evote', 'evmore', 'etrendpick', 'etrendall', 'etrendnote', 'etrend', 'erankhead', 'erank', 'eranknote', 'egrowhead', 'egrow', 'egrownote', 'eindpick', 'eindmap', 'infra', 'ind', 'health', 'jobs', 'budget', 'crime', 'dscorehead', 'dscore', 'dscoremore', 'dscorenote', 'dparty', 'dcardpick', 'dcard', 'dscatx', 'dscaty', 'dscatnote', 'dscat', 'dscatkey', 'dscoresort', 'dstory'].forEach((k) => dash.draw(k));
// picking a state redraws the page; a keyboard user who picked it from the table keeps their place there
const epick = (st) => {
  const fromRow = document.activeElement && document.activeElement.classList.contains('ei-erow');
  eState = st; eRefocus = fromRow ? st : ''; eRedraw();
};
let eRefocus = '';
// the year picker, on the Economy and States tabs; both follow one choice
const eyearPick = (sel) => {
  const ys = eyears(), y = eyearNow();
  sel.replaceChildren(...ys.map(([yy, n]) => new Option(`${yy} (${n} states and UTs)`, yy)));
  sel.value = y; sel.disabled = !ys.length;
  sel.onchange = () => { eYear = sel.value; eRedraw(); };
};
dash.draw('eyear', eyearPick);
dash.draw('eyear2', eyearPick);
$$('[data-eprice]').forEach((b) => b.addEventListener('click', () => {
  ePrice = b.dataset.eprice; $$('[data-eprice]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.eprice === ePrice))); eRedraw();
}));
$$('[data-ecolor]').forEach((b) => b.addEventListener('click', () => {
  eColor = b.dataset.ecolor; $$('[data-ecolor]').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); ['econnote', 'emap', 'emapkey'].forEach((k) => dash.draw(k));
}));
// one plain line on what the colour means; the method and the gaps go in the footnote under the map
dash.draw('econnote', (el) => {
  const {y, india} = eranked();
  el.textContent = eColor === 'party' ? 'Colour shows the party that won most of the state’s Lok Sabha seats in 2024 (not the party running the state). Pick a state to see its numbers.'
    : eColor === 'income' ? `Colour shows income per person in ${y || '—'}, against India’s ${india ? rupee(india) : '—'}. Pick a state to see its numbers.`
    : 'Colour shows the share of registered voters who voted in the 2024 Lok Sabha election. Pick a state to see its numbers.';
});
dash.draw('econfoot', (el) => {
  const {y, S} = eranked(); if (!S.length) { el.textContent = ''; return; }
  const have = new Set(S.map((s) => s.state)), all = [...new Set(epc().filter((r) => r.state !== 'India').map((r) => r.state))].sort();
  const gone = all.filter((s) => !have.has(s));
  el.textContent = `Income per person is net state domestic product per head, ${y}, ${PRICE[ePrice]}. ${S.length} states and union territories have a figure${gone.length ? '; not yet reported for this year: ' + gone.join(', ') : ''}. Ladakh, Lakshadweep, and Dadra & Nagar Haveli and Daman & Diu have none. State borders are drawn from the Map tab’s seat outlines, so they are approximate and not a legal depiction of borders.`;
});
// the chosen state's numbers, beside the map, so nobody has to hover to read them
dash.draw('eside', (el) => {
  estateNow(); el.replaceChildren();
  const {y, S, india} = eranked(), SUM = esum(), st = eState, s = S.find((d) => d.state === st), m = SUM.get(st), it = eindiaTurnout();
  const h = document.createElement('h4'); h.textContent = st; el.append(h);
  const dl = document.createElement('dl'); dl.className = 'ei-dl';
  const row = (k, v, sub) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = k; dd.textContent = v; if (sub) { const b = document.createElement('span'); b.className = 'ei-esub'; b.textContent = sub; dd.append(b); } dl.append(dt, dd); };
  row(`Income per person, ${y}`, s ? rupee(s.v) : 'No figure', s ? `${india ? (s.v / india).toFixed(2) + '× India · ' : ''}${ord(s.rank)} of ${S.length}` : '');
  if (m) {
    row('Most seats, 2024', m.lead ? epname(m.lead) : m.tie.map(epname).join(' and ') + ' tied');
    const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = 'Lok Sabha seats';
    const box = document.createElement('div'); box.className = 'ei-esq';
    m.parties.forEach(([p, n]) => { for (let i = 0; i < n; i++) { const q = document.createElement('i'); q.style.background = epcol(p); box.append(q); } });
    const t = document.createElement('span'); t.className = 'ei-esub'; t.textContent = `${eseatText(m)} (of ${m.seats})`;
    dd.append(box, t); dl.append(dt, dd);
    row('Turnout, 2024', m.turnout ? m.turnout.toFixed(1) + '%' : '—', it ? `India ${it.toFixed(1)}%` : '');
  } else row('Lok Sabha 2024', 'No result');
  const mx = emix(st, y);
  if (mx && mx.now.t) { const [k, v] = EGROUPS.map(([k]) => [k, mx.now.g[k] / mx.now.t]).sort((a, b) => b[1] - a[1])[0]; row('Biggest source of income', `${k}, ${Math.round(100 * v)}%`, mx.now.y !== y ? `${mx.now.y}, the latest year reported` : ''); }
  el.append(dl);
  const p = document.createElement('p'); p.className = 'ei-note'; p.textContent = 'Pick another state on the map, the chart or the table.'; el.append(p);
});
// ---- the map: states coloured by party, income or turnout, flat (the 3D version is kept in archive/econ-3d-map) ----
dash.draw('emap', (el) => {
  el.replaceChildren(); estateNow();
  const G = egeo(); if (!G) { el.textContent = 'Loading the map…'; return; }
  const {y, S, india} = eranked(), V = new Map(S.map((s) => [s.state, s.v])), SUM = esum(), tip = tipFor(el);
  const W = el.clientWidth || 640, kx = Math.cos(23 * Math.PI / 180);
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  G.S.forEach((s) => s.rings.forEach((r) => r.forEach(([x, yy]) => { if (x < x0) x0 = x; if (x > x1) x1 = x; if (yy < y0) y0 = yy; if (yy > y1) y1 = yy; })));
  const kW = (W - 16) / ((x1 - x0) * kx), H = Math.round(Math.min(760, (y1 - y0) * kW + 16)), k = Math.min(kW, (H - 16) / (y1 - y0));
  const ox = (W - (x1 - x0) * kx * k) / 2, oy = (H - (y1 - y0) * k) / 2;
  const px = (x) => (x - x0) * kx * k + ox, py = (yy) => (y1 - yy) * k + oy;
  const svg = d3.select(el).insert('svg', '.ei-tip').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'group')
    .attr('aria-label', `Map of states and union territories, ${eColor === 'party' ? 'coloured by the party that won most Lok Sabha seats in 2024' : eColor === 'income' ? `coloured by income per person in ${y}` : 'coloured by 2024 Lok Sabha turnout'}. To pick a state with the keyboard, use the State by state table.`);
  // stripes for a tie: the two parties side by side
  const defs = svg.append('defs'), ties = new Map();
  const tieFill = (sm) => {
    const key = sm.tie.slice(0, 2).join('|'); if (ties.has(key)) return ties.get(key);
    const id = 'etie' + ties.size, [a, b] = sm.tie.slice(0, 2).map(epcol);
    const p = defs.append('pattern').attr('id', id).attr('patternUnits', 'userSpaceOnUse').attr('width', 8).attr('height', 8).attr('patternTransform', 'rotate(45)');
    p.append('rect').attr('width', 4).attr('height', 8).style('fill', a); p.append('rect').attr('x', 4).attr('width', 4).attr('height', 8).style('fill', b);
    ties.set(key, `url(#${id})`); return ties.get(key);
  };
  const g = svg.append('g');
  [...G.S].sort((a, b) => (a.state === eState) - (b.state === eState)).forEach((s) => {   // the chosen state last, so its outline is on top
    const base = efill(s.state, V, india, SUM), sm = SUM.get(s.state);
    const v = V.get(s.state);
    const say = `${s.state}\nIncome per person, ${y}: ${v ? rupee(v) : 'no figure'}${v && india ? ` (${(v / india).toFixed(2)}× India)` : ''}\nLok Sabha 2024: ${sm ? sm.seats + ' seat' + (sm.seats > 1 ? 's' : '') + '\n' + eseatText(sm) : '—'}\nTurnout ${sm && sm.turnout ? sm.turnout.toFixed(1) + '%' : '—'}`;
    g.append('path').attr('class', 'ei-etop' + (s.state === eState ? ' on' : '')).attr('fill-rule', 'evenodd').style('fill', base === null ? tieFill(sm) : base).style('cursor', 'pointer')
      .attr('d', s.rings.map((r) => 'M' + r.map(([x, yy]) => px(x).toFixed(1) + ',' + py(yy).toFixed(1)).join('L') + 'Z').join(''))
      .attr('role', 'img').attr('aria-label', say.replace(/\n/g, '. '))
      .on('pointermove', (ev) => tip.show(ev, say)).on('pointerleave', () => tip.hide()).on('click', () => epick(s.state));
  });
  // names on the states big enough to hold one (grey covers every party but BJP, INC and SP, so the map names it)
  const lab = svg.append('g').attr('class', 'ei-emaplab');
  const cand = G.S.filter((s) => (s.area > (W < 520 ? 6.5 : 1.2) || s.state === eState) && SUM.get(s.state)).map((s) => {
    const sm = SUM.get(s.state), on = s.state === eState;
    const t = eColor === 'party' ? (sm.tie ? sm.tie.join('=') : sm.lead) : eColor === 'turnout' ? (sm.turnout ? Math.round(sm.turnout) + '%' : '') : (V.has(s.state) ? lakh(V.get(s.state)) : '');
    const x = px(s.c[0]), yy = py(s.c[1]) + 4, w = etw(t, on ? 12 : 10.5);
    return {t, on, area: s.area, x, y: yy, box: [x - w / 2, yy - 10, x + w / 2, yy + 3]};
  }).filter((c) => c.t).sort((a, b) => b.on - a.on || b.area - a.area);
  const keep = new Set(efit(cand.map((c) => c.box)));
  cand.filter((c) => keep.has(c.box)).forEach((c) => lab.append('text').attr('x', c.x).attr('y', c.y).attr('text-anchor', 'middle').attr('class', c.on ? 'on' : null).text(c.t));
});
dash.draw('emapkey', (el) => {
  const items = eColor === 'party' ? [...Object.entries(EPC).map(([k, v]) => [v, k]), [EGREY, 'Other parties (named on the map)'], ['stripe', 'Tied for most seats']]
    : [...ELAB[eColor].map((l, i) => [eramp()[i], l]), [ENODATA, 'No figure']];
  el.replaceChildren(...items.map(([c, l]) => { const s = document.createElement('span'), i = document.createElement('i'); if (c === 'stripe') i.style.background = `repeating-linear-gradient(45deg, ${EPC.BJP} 0 4px, ${EGREY} 4px 8px)`; else i.style.background = ebg(c); s.append(i, l); return s; }));
});
// ---- income and turnout: one dot per state, coloured by the party that won most seats, sized by seats ----
const escatData = () => { const {y, S, india} = eranked(), SUM = esum(); return {y, india, D: S.map((s) => ({...s, m: SUM.get(s.state)})).filter((d) => d.m && d.m.turnout)}; };
// the sentence that says what the chart shows, worked out from the figures so it holds for any year
dash.draw('escatnote', (el) => {
  const {D, india} = escatData(); if (D.length < 5 || !india) { el.textContent = ''; return; }
  const xs = D.map((d) => d.v), ys = D.map((d) => d.m.turnout), mx = d3.mean(xs), my = d3.mean(ys);
  const r = d3.sum(D, (d) => (d.v - mx) * (d.m.turnout - my)) / Math.sqrt(d3.sum(xs, (v) => (v - mx) ** 2) * d3.sum(ys, (v) => (v - my) ** 2));
  const rich = D.filter((d) => d.v >= india), poor = D.filter((d) => d.v < india), bjp = (a) => a.filter((d) => d.m.lead === 'BJP').length;
  const link = Math.abs(r) < 0.3 ? 'Richer states did not vote in larger or smaller numbers: there is no clear link between income and turnout.' : r > 0 ? 'Richer states tended to turn out in larger numbers.' : 'Richer states tended to turn out in smaller numbers.';
  el.textContent = `${link} The BJP won most Lok Sabha seats in ${bjp(rich)} of the ${rich.length} states richer than India, and ${bjp(poor)} of the ${poor.length} poorer ones.`;
});
dash.draw('escatter', (el) => {
  el.replaceChildren(); estateNow();
  const {y, india, D} = escatData(), tip = tipFor(el);
  if (!D.length) { el.textContent = 'No figures loaded.'; return; }
  const W = el.clientWidth || 640, H = Math.round(Math.min(440, Math.max(300, W * 0.62))), L = 44, R = 14, T = 22, B = 38;
  const svg = d3.select(el).insert('svg', '.ei-tip').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'group')
    .attr('aria-label', `Income per person in ${y} against turnout in the 2024 Lok Sabha election, one dot per state. The same figures are in the State by state table.`);
  const x = d3.scaleLinear([0, d3.max(D, (d) => d.v)], [L, W - R]).nice(), yv = d3.extent(D, (d) => d.m.turnout);
  const yy = d3.scaleLinear([Math.floor(yv[0] / 5) * 5, Math.ceil(yv[1] / 5) * 5], [H - B, T]);
  const r = d3.scaleSqrt([0, 80], [0, W < 520 ? 13 : 19]);
  const nx = W < 520 ? 3 : 6;
  svg.append('g').selectAll('line').data(yy.ticks(5)).join('line').attr('class', 'ei-egrid').attr('x1', L).attr('x2', W - R).attr('y1', (d) => yy(d)).attr('y2', (d) => yy(d));
  const ax = svg.append('g').attr('class', 'ei-eaxis').attr('transform', `translate(0,${H - B})`).call(d3.axisBottom(x).ticks(nx).tickFormat(lakh).tickSizeOuter(0)); ax.select('.domain').remove();
  const ay = svg.append('g').attr('class', 'ei-eaxis').attr('transform', `translate(${L},0)`).call(d3.axisLeft(yy).ticks(5).tickFormat((d) => d + '%').tickSize(0)); ay.select('.domain').remove();
  svg.append('text').attr('class', 'ei-eaxlab').attr('x', W - R).attr('y', H - 4).attr('text-anchor', 'end').text(`Income per person, ${y} →`);
  svg.append('text').attr('class', 'ei-eaxlab').attr('x', 4).attr('y', 12).text('Turnout, 2024 ↑');
  if (india) {
    svg.append('line').attr('class', 'ei-eindia').attr('x1', x(india)).attr('x2', x(india)).attr('y1', T).attr('y2', H - B);
    svg.append('text').attr('class', 'ei-eindialab').attr('x', x(india) + 4).attr('y', T + 10).text(`India ${lakh(india)}`);
  }
  const dot = svg.append('g').selectAll('g').data([...D].sort((a, b) => b.m.seats - a.m.seats)).join('g').style('cursor', 'pointer')
    .attr('transform', (d) => `translate(${x(d.v)},${yy(d.m.turnout)})`);
  dot.append('circle').attr('r', (d) => Math.max(4, r(d.m.seats))).attr('class', (d) => 'ei-edot' + (d.state === eState ? ' on' : ''))
    .style('fill', (d) => d.m.tie ? EGREY : epcol(d.m.lead));
  const say = (d) => `${d.state}\n${rupee(d.v)} per person, ${y}\nTurnout ${d.m.turnout.toFixed(1)}%\nMost Lok Sabha seats: ${d.m.lead ? epname(d.m.lead) : eleadText(d.m)}\n${eseatText(d.m)}`;
  dot.attr('role', 'img').attr('aria-label', (d) => say(d).replace(/\n/g, '. '));
  dot.on('pointermove', (ev, d) => tip.show(ev, say(d)))
    .on('pointerleave', () => tip.hide()).on('click', (ev, d) => epick(d.state));
  // names: the one chosen, then the outliers (richest, poorest, highest and lowest turnout), then the big states
  const byV = [...D].sort((a, b) => b.v - a.v), byT = [...D].sort((a, b) => b.m.turnout - a.m.turnout);
  const pri = new Map(), add = (d, p) => { if (d && !(pri.get(d.state) <= p)) pri.set(d.state, p); };
  D.forEach((d) => { if (d.state === eState) add(d, 0); if (d.m.seats >= (W < 520 ? 40 : 25)) add(d, 3); });
  [...byV.slice(0, W < 520 ? 2 : 3), ...byV.slice(-2), byT[0], byT[byT.length - 1]].forEach((d) => add(d, 1));
  const lc = D.filter((d) => pri.has(d.state)).sort((a, b) => pri.get(a.state) - pri.get(b.state) || b.m.seats - a.m.seats)
    .map((d) => {
      const rr = Math.max(4, r(d.m.seats)), lx = x(d.v) + rr + 3, ly = yy(d.m.turnout) + 4, w = etw(eshort(d.state), 12);
      const right = [lx, ly - 11, lx + w, ly + 3], left = [lx - w - 2 * rr - 6, ly - 11, lx - 2 * rr - 6, ly + 3];
      const cross = (b) => india && b[0] < x(india) && b[2] > x(india);   // a name drawn across the India line is hard to read
      return {d, lx, ly, box: right[2] > W - R || (cross(right) && !cross(left) && left[0] > L) ? left : right};
    });
  // the India line's own label is placed first, so no state name runs into it
  const ib = india ? [x(india) + 2, T, x(india) + 4 + etw(`India ${lakh(india)}`, 11), T + 13] : null;
  const lk = new Set(efit(ib ? [ib, ...lc.map((c) => c.box)] : lc.map((c) => c.box)));
  svg.append('g').selectAll('text').data(lc.filter((c) => lk.has(c.box))).join('text')
    .attr('class', (c) => 'ei-elab' + (c.d.state === eState ? ' on' : '')).attr('x', (c) => c.box[0]).attr('y', (c) => c.ly).text((c) => eshort(c.d.state)).style('pointer-events', 'none');
});
// ---- the table that ties it together: income, the seats each party won, turnout ----
// the first rows are shown, plus the chosen state, until "Show all" is pressed; no scroll box inside the page
const ETOP = 12; let eAll = false;
dash.draw('evote', (tb) => {
  const {S, india} = eranked(), SUM = esum(), vmax = d3.max(S, (s) => s.v) || 1;
  const all = [...new Set([...S.map((s) => s.state), ...SUM.keys()])];
  const R = all.map((st) => ({state: st, v: S.find((s) => s.state === st)?.v ?? null, m: SUM.get(st)})).sort((a, b) => (b.v ?? -1) - (a.v ?? -1) || a.state.localeCompare(b.state));
  const show = eAll ? R : R.filter((d, i) => i < ETOP || d.state === eState);
  const had = document.activeElement && tb.contains(document.activeElement) ? document.activeElement.dataset.st : '';   // the page redraws more than once; keep keyboard focus through each
  tb.replaceChildren(...show.map((d) => {
    const tr = document.createElement('tr'); tr.dataset.key = d.state; if (d.state === eState) tr.className = 'on';
    tr.addEventListener('click', (ev) => { if (!ev.target.closest('.ei-erow')) epick(d.state); });
    const c1 = tr.insertCell(), b = document.createElement('button');
    b.type = 'button'; b.className = 'ei-erow'; b.dataset.st = d.state; b.textContent = d.state; b.setAttribute('aria-pressed', String(d.state === eState));
    b.addEventListener('click', () => epick(d.state)); c1.append(b);
    const c2 = tr.insertCell(); c2.className = 'ei-evbar';
    if (d.v !== null) { const w = document.createElement('div'), bar = document.createElement('i'), t = document.createElement('span'); w.className = 'ei-evb'; bar.style.width = `calc((100% - 128px) * ${(d.v / vmax).toFixed(3)})`; t.textContent = rupee(d.v) + (india ? ` · ${(d.v / india).toFixed(2)}×` : ''); w.append(t, bar); c2.append(w); } else c2.textContent = 'No income figure';
    const c3 = tr.insertCell(); c3.className = 'ei-eseats';
    if (d.m) {
      const box = document.createElement('div'); box.className = 'ei-esq'; box.setAttribute('aria-hidden', 'true');
      d.m.parties.forEach(([p, n]) => { for (let i = 0; i < n; i++) { const q = document.createElement('i'); q.style.background = epcol(p); box.append(q); } });
      const t = document.createElement('span'); t.textContent = `${eseatText(d.m, 3)} (of ${d.m.seats})`;
      c3.append(box, t);
    } else c3.textContent = '—';
    const c4 = tr.insertCell(); c4.className = 'ei-n ei-eturn'; c4.textContent = d.m && d.m.turnout ? d.m.turnout.toFixed(1) + '%' : '—';
    return tr;
  }));
  const want = eRefocus || had; eRefocus = '';
  if (want) { const f = [...tb.querySelectorAll('.ei-erow')].find((x) => x.dataset.st === want); if (f) f.focus({preventScroll: true}); }
  // the chosen state shown out of order: mark the rows skipped before it
  if (!eAll && show.length > ETOP) { const gap = document.createElement('tr'), td = gap.insertCell(); gap.className = 'ei-egap'; td.colSpan = 4; td.textContent = `… ${R.findIndex((d) => d.state === eState) - ETOP} states not shown …`; tb.insertBefore(gap, tb.lastChild); }
});
dash.draw('evmore', (more) => {
  const {S} = eranked(), n = new Set([...S.map((x) => x.state), ...esum().keys()]).size;
  more.hidden = n <= ETOP; more.textContent = eAll ? `Show the top ${ETOP} only` : `Show all ${n} states and union territories`; more.setAttribute('aria-expanded', String(eAll));
  more.onclick = () => { eAll = !eAll; dash.draw('evote'); dash.draw('evmore'); };
});
// ---- the state explorer: any measure as a heat map. Choose a state to zoom in and see every measure for it, colour-coded ----
// To add a measure, add one entry to the list in eindicators(): a group, a label, how to format it, and get(state) returning a number.
// Colours, the five groups, the key, ranks, the hover text and the zoomed-in state card all follow from that entry.
let eInd = 'sh_Farming', eZoom = '', eZT = {k: 1, x: 0, y: 0};
const ept = (v) => v.toFixed(1) + '%';
// five steps of one hue, dark to bright, for measures that bring a colour rather than a full ramp
const eramp5 = (c) => { const deep = d3.lab(c).darker(1.8).formatHex(); return [0.12, 0.32, 0.54, 0.76, 1].map((t) => d3.interpolateLab('#f3ead9', deep)(t)); };
function eindicators() {
  const {y, S, india} = eranked(), V = new Map(S.map((s) => [s.state, s.v])), SUM = esum(), want = eyearNow();
  const MC = new Map(), mix = (st) => { if (!MC.has(st)) { const m = emix(st, want); MC.set(st, m && m.now.t ? m.now : null); } return MC.get(st); }, all = emixAll(want);
  return [
    {id: 'income', group: 'Economy', label: `Income per person, ${y}`, short: 'Income per person', ramp: EHEAT, fmt: rupee, get: (st) => V.get(st) ?? null, ref: india, refLabel: 'India'},
    ...EGROUPS.map(([k, c]) => ({id: 'sh_' + k, group: 'Where the income comes from', label: `${k}: share of income, ${want}`, short: `${k} share of income`, color: c, ramp: ESRAMP[k], fmt: ept,
      get: (st) => { const m = mix(st); return m ? 100 * m.g[k] / m.t : null; }, ref: all.t ? 100 * all.g[k] / all.t : null, refLabel: 'All states together',
      note: (st) => { const m = mix(st); return m && m.y !== want ? `${m.y} figure` : ''; }})),
    {id: 'turnout', group: 'Lok Sabha 2024', label: 'Turnout, Lok Sabha 2024', short: 'Turnout', ramp: ERAMP, fmt: ept, get: (st) => SUM.get(st)?.turnout ?? null, ref: eindiaTurnout(), refLabel: 'India'},
    {id: 'party', group: 'Lok Sabha 2024', label: 'Party with most seats, Lok Sabha 2024', short: 'Most seats', type: 'cat', get: (st) => SUM.get(st) || null},
    ...(window.EI_DEV ? window.EI_DEV() : []),   // the Development page's scores and measures (infra.js)
  ];
}
// colour, five equal-sized groups, ranks and key for one measure
function escale(d, states) {
  if (d.type === 'cat') {
    const color = (st) => { const s = d.get(st); return !s ? ENODATA : s.tie ? EGREY : epcol(s.lead); };
    return {color, text: (st) => eleadText(d.get(st)), legend: [...Object.entries(EPC).map(([k, v]) => [v, k]), [EGREY, 'Other party or a tie']], rank: new Map(), n: 0};
  }
  const vals = states.map((st) => [st, d.get(st)]).filter(([, v]) => v !== null && v !== undefined && Number.isFinite(v));
  const sorted = vals.map(([, v]) => v).sort(d3.ascending), ramp = d.ramp || eramp5(d.color);
  if (!sorted.length) return {color: () => ENODATA, text: () => 'No figure', legend: [], rank: new Map(), n: 0};
  const th = [0.2, 0.4, 0.6, 0.8].map((q) => d3.quantile(sorted, q)), edges = [sorted[0], ...th, sorted[sorted.length - 1]];
  const bin = (v) => { const b = th.filter((t) => v >= t).length; return d.lower ? 4 - b : b; };
  const color = (st) => { const v = d.get(st); return v === null || v === undefined ? ENODATA : ramp[bin(v)]; };
  const text = (st) => { const v = d.get(st); return v === null || v === undefined ? 'No figure' : d.fmt(v); };
  const rank = new Map([...vals].sort((x, y) => d.lower ? x[1] - y[1] : y[1] - x[1]).map(([st], i) => [st, i + 1]));
  return {color, text, rank, n: vals.length, vals, legend: ramp.map((c, i) => [d.lower ? ramp[4 - i] : c, `${d.fmt(edges[i])} to ${d.fmt(edges[i + 1])}`])};
}
const ezoomTo = (st) => { eZoom = st; dash.draw('eindmap'); };
dash.draw('eindpick', (sel) => {
  const L = eindicators();
  sel.replaceChildren(...d3.groups(L, (d) => d.group).map(([g, v]) => { const o = document.createElement('optgroup'); o.label = g; o.append(...v.map((d) => new Option(d.label, d.id))); return o; }));
  sel.value = eInd; sel.onchange = () => { eInd = sel.value; dash.draw('eindpick'); dash.draw('eindmap'); };   // both pages' pickers follow one choice
});
dash.draw('eindmap', (el) => {
  const G = egeo(); if (!G) { el.replaceChildren(); el.textContent = 'Loading the map…'; return; }
  const L = eindicators(), d = L.find((x) => x.id === eInd) || L[0], states = G.S.map((s) => s.state), sc = escale(d, states);
  if (eZoom && !states.includes(eZoom)) eZoom = '';
  el.replaceChildren();
  const key = document.createElement('div'); key.className = 'ei-key';
  [...sc.legend, [ENODATA, d.none || 'No figure']].forEach(([c, l]) => { const s = document.createElement('span'), i = document.createElement('i'); i.style.background = ebg(c); s.append(i, l); key.append(s); });
  const grid = document.createElement('div'); grid.className = 'ei-mapgrid ei-emapgrid';
  const box = document.createElement('div'); box.className = 'ei-econ ei-emap';
  const side = document.createElement('aside'); side.className = 'ei-eside'; side.setAttribute('aria-live', 'polite');
  grid.append(box, side); el.append(key, grid);
  // the map, drawn once at full size; zooming moves and scales the whole layer
  const W = box.clientWidth || 600, kx = Math.cos(23 * Math.PI / 180);
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  G.S.forEach((s) => s.rings.forEach((r) => r.forEach(([x, yy]) => { if (x < x0) x0 = x; if (x > x1) x1 = x; if (yy < y0) y0 = yy; if (yy > y1) y1 = yy; })));
  const kW = (W - 16) / ((x1 - x0) * kx), H = Math.round(Math.min(720, (y1 - y0) * kW + 16)), k = Math.min(kW, (H - 16) / (y1 - y0));
  const ox = (W - (x1 - x0) * kx * k) / 2, oy = (H - (y1 - y0) * k) / 2, px = (x) => (x - x0) * kx * k + ox, py = (yy) => (y1 - yy) * k + oy;
  const svg = d3.select(box).append('svg').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'img')
    .attr('aria-label', `Map of states coloured by ${d.short.toLowerCase()}${eZoom ? `, zoomed in on ${eZoom}` : ''}. The figures are also listed beside the map.`), tip = tipFor(box);
  const cid = el.dataset.clip || (el.dataset.clip = 'ei-iclip' + document.querySelectorAll('[data-clip]').length);
  const clip = svg.append('defs').append('clipPath').attr('id', cid); clip.append('rect').attr('width', W).attr('height', H);
  const layer = svg.append('g').attr('clip-path', `url(#${cid})`).append('g');
  const say = (st) => `${st}\n${d.short}: ${sc.text(st)}${sc.rank.has(st) ? ` (${ord(sc.rank.get(st))} of ${sc.n})` : ''}${d.note && d.note(st) ? `\n${d.note(st)}` : ''}\n${st === eZoom ? 'Click to zoom out' : 'Click to zoom in'}`;
  layer.selectAll('path').data([...G.S].sort((a, b) => (a.state === eZoom) - (b.state === eZoom))).join('path')
    .attr('class', (s) => 'ei-itop' + (s.state === eZoom ? ' on' : '')).attr('fill-rule', 'evenodd').style('fill', (s) => sc.color(s.state)).style('opacity', (s) => !eZoom || s.state === eZoom ? 1 : 0.3)
    .attr('d', (s) => s.rings.map((r) => 'M' + r.map(([x, yy]) => px(x).toFixed(1) + ',' + py(yy).toFixed(1)).join('L') + 'Z').join(''))
    .on('pointermove', (ev, s) => tip.show(ev, say(s.state))).on('pointerleave', () => tip.hide())
    .on('click', (ev, s) => { tip.hide(); ezoomTo(eZoom === s.state ? '' : s.state); });
  // where to look: the chosen state filling most of the box, or all of India
  let T = {k: 1, x: 0, y: 0};
  if (eZoom) {
    const z = G.S.find((s) => s.state === eZoom); let a = 1e9, b = -1e9, c = 1e9, e = -1e9;
    z.rings.forEach((r) => r.forEach(([x, yy]) => { const u = px(x), v = py(yy); if (u < a) a = u; if (u > b) b = u; if (v < c) c = v; if (v > e) e = v; }));
    const s = Math.min(14, 0.78 * Math.min(W / Math.max(1, b - a), H / Math.max(1, e - c)));
    T = {k: s, x: W / 2 - s * (a + b) / 2, y: H / 2 - s * (c + e) / 2};
  }
  const tf = (t) => `translate(${t.x.toFixed(1)},${t.y.toFixed(1)}) scale(${t.k.toFixed(4)})`;
  layer.attr('transform', tf(eZT)).transition().duration(matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 650).attr('transform', tf(T));
  eZT = T;
  if (eZoom) {   // the state's name and figure, placed where the zoom ends
    const z = G.S.find((s) => s.state === eZoom), cx = T.x + T.k * px(z.c[0]), cy = T.y + T.k * py(z.c[1]);
    const g = svg.append('g').style('opacity', 0).style('pointer-events', 'none');
    g.append('text').attr('class', 'ei-ilab').attr('x', cx).attr('y', cy - 4).attr('text-anchor', 'middle').text(eZoom);
    g.append('text').attr('class', 'ei-ilab ei-ilab2').attr('x', cx).attr('y', cy + 14).attr('text-anchor', 'middle').text(sc.text(eZoom));
    g.transition().delay(500).duration(250).style('opacity', 1);
    const back = document.createElement('button'); back.type = 'button'; back.className = 'ei-btn ei-iback'; back.textContent = '← All of India'; back.onclick = () => ezoomTo('');
    box.append(back);
  }
  // beside the map: how to read it, or everything about the chosen state
  const h = (tag, cls, txt) => { const x = document.createElement(tag); if (cls) x.className = cls; x.textContent = txt; side.append(x); return x; };
  const row = (dd, scl, st) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-irow'; b.setAttribute('aria-pressed', String(dd.id === d.id));
    const i = document.createElement('i'); i.style.background = ebg(scl.color(st));
    const t = document.createElement('span'); t.textContent = dd.short;
    const v = document.createElement('b'); v.textContent = scl.text(st);
    const sub = document.createElement('small'); const r = scl.rank.get(st);
    sub.textContent = [r ? `${ord(r)} of ${scl.n}` : '', dd.ref ? `${dd.refLabel} ${dd.fmt(dd.ref)}` : '', dd.note ? dd.note(st) : ''].filter(Boolean).join(' · ');
    b.append(i, t, v); if (sub.textContent) b.append(sub);
    b.onclick = () => { eInd = dd.id; dash.draw('eindpick'); dash.draw('eindmap'); };
    return b;
  };
  if (eZoom) {
    h('h4', 'ei-ihead', eZoom);
    h('p', 'ei-note', 'Each colour is this state’s group for that measure, as on the map: light is among the lowest fifth of states, dark among the highest. Choose a measure to colour the map by it.');
    d3.groups(L, (x) => x.group).forEach(([g, v]) => { h('div', 'ei-igrp', g); v.forEach((dd) => side.append(row(dd, dd.id === d.id ? sc : escale(dd, states), eZoom))); });
    const b2 = document.createElement('button'); b2.type = 'button'; b2.className = 'ei-btn ei-iback'; b2.textContent = '← All of India'; b2.onclick = () => ezoomTo(''); side.append(b2);
  } else {
    h('h4', 'ei-ihead', d.short);
    if (d.ref) h('p', 'ei-etake', `${d.refLabel}: ${d.fmt(d.ref)}`);
    if (d.about) h('p', 'ei-note', d.about);
    h('p', 'ei-note', d.type === 'cat' ? 'Choose a state to zoom in and see all its figures.' : d.lower ? 'The states are split into five equal-sized groups. Lower is better here, so the darkest are the lowest. Choose a state to zoom in and see all its figures.' : `The states are split into five equal-sized groups, lightest lowest and darkest highest. Choose a state to zoom in and see all its figures.`);
    if (sc.vals) {
      const top = [...sc.vals].sort((x, y) => y[1] - x[1]);
      (d.lower ? [['Lowest (best)', top.slice(-3).reverse()], ['Highest (worst)', top.slice(0, 3)]] : [['Highest', top.slice(0, 3)], ['Lowest', top.slice(-3).reverse()]]).forEach(([lab, list]) => {
        h('div', 'ei-igrp', lab);
        list.forEach(([st]) => { const r = row(d, sc, st); r.querySelector('span').textContent = st; r.onclick = () => ezoomTo(st); side.append(r); });
      });
    }
  }
});
// ---- income per person over time: the chosen state against India, every other state faint behind. 2011-12 base only ----
function etrendData() {
  const R = epc(), ys = [...new Set(R.map((r) => r.year))].sort();
  const by = d3.group(R, (r) => r.state);
  const S = [...by.entries()].map(([st, v]) => ({state: st, pts: v.map((r) => ({y: r.year, v: num(r.value)})).sort((a, b) => a.y.localeCompare(b.y))}));
  return {ys, S};
}
// yearly average growth between the first and last figure of a series
const ecagr = (pts) => { if (pts.length < 2) return null; const a = pts[0], b = pts[pts.length - 1], n = (+b.y.slice(0, 4)) - (+a.y.slice(0, 4)); return n > 0 && a.v > 0 ? 100 * (Math.pow(b.v / a.v, 1 / n) - 1) : null; };
dash.draw('etrendpick', (sel) => {
  estateNow(); const {S} = etrendData(), st = S.map((d) => d.state).filter((x) => x !== 'India').sort();
  sel.replaceChildren(...st.map((x) => new Option(x))); sel.value = eState; sel.onchange = () => epick(sel.value);
});
let eTrendAll = false;
dash.draw('etrendall', (btn) => {
  btn.textContent = eTrendAll ? 'Hide the other states' : 'Show the other states too'; btn.setAttribute('aria-pressed', String(eTrendAll));
  btn.onclick = () => { eTrendAll = !eTrendAll; dash.draw('etrendall'); dash.draw('etrend'); };
});
dash.draw('etrendnote', (el) => {
  estateNow(); el.replaceChildren(); const {S} = etrendData(), one = (st) => S.find((d) => d.state === st), s = one(eState), i = one('India');
  if (!s || s.pts.length < 2) { el.textContent = `${eState}: no yearly figures at ${PRICE[ePrice]}.`; return; }
  const a = s.pts[0], b = s.pts[s.pts.length - 1], g = ecagr(s.pts), ib = i && i.pts.find((p) => p.y === b.y), gi = i ? ecagr(i.pts.filter((p) => p.y >= a.y && p.y <= b.y)) : null;
  const L = [`In ${a.y} the average person in ${eState} earned ${rupee(a.v)} a year. By ${b.y} it was ${rupee(b.v)}, ${(b.v / a.v).toFixed(1)} times as much (${PRICE[ePrice]}).`];
  if (g !== null) L.push(`That is growth of about ${g.toFixed(1)}% a year` + (gi !== null ? `, ${g > gi + 0.3 ? 'faster than' : g < gi - 0.3 ? 'slower than' : 'about the same as'} India’s ${gi.toFixed(1)}%.` : '.'));
  if (ib) L.push(`${eState} is ${b.v >= ib.v ? 'above' : 'below'} the India average: ${(b.v / ib.v).toFixed(2)} times India’s ${rupee(ib.v)} in ${b.y}.`);
  const ul = document.createElement('ul'); ul.className = 'ei-gsum'; L.forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); }); el.append(ul);
});
dash.draw('etrend', (el) => {
  el.replaceChildren(); estateNow();
  const {ys, S} = etrendData(), tip = tipFor(el), yNow = eyearNow();
  if (ys.length < 2) { el.textContent = 'No yearly figures loaded.'; return; }
  const W = el.clientWidth || 640, H = Math.round(Math.min(380, Math.max(260, W * 0.5))), L = 52, R = W < 520 ? 64 : 150, T = 16, B = 30;
  const x = d3.scalePoint(ys, [L, W - R]), y = d3.scaleLinear([0, d3.max(S.filter((d) => eTrendAll || d.state === eState || d.state === 'India'), (d) => d3.max(d.pts, (p) => p.v))], [H - B, T]).nice();
  const svg = d3.select(el).insert('svg', '.ei-tip').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'img')
    .attr('aria-label', `Income per person each year from ${ys[0]} to ${ys[ys.length - 1]}, ${eState} against India, at ${PRICE[ePrice]}. Other states are drawn faintly behind.`);
  svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('class', 'ei-egrid').attr('x1', L).attr('x2', W - R).attr('y1', (d) => y(d)).attr('y2', (d) => y(d));
  const step = Math.ceil(ys.length / (W < 520 ? 4 : 8)), ax = svg.append('g').attr('class', 'ei-eaxis').attr('transform', `translate(0,${H - B})`)
    .call(d3.axisBottom(x).tickValues(ys.filter((d, i) => (ys.length - 1 - i) % step === 0)).tickSizeOuter(0)); ax.select('.domain').remove();
  const ay = svg.append('g').attr('class', 'ei-eaxis').attr('transform', `translate(${L},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(lakh).tickSize(0)); ay.select('.domain').remove();
  if (ys.includes(yNow)) svg.append('line').attr('class', 'ei-etyear').attr('x1', x(yNow)).attr('x2', x(yNow)).attr('y1', T).attr('y2', H - B);
  const line = d3.line().x((p) => x(p.y)).y((p) => y(p.v));
  const others = eTrendAll ? S.filter((d) => d.state !== 'India' && d.state !== eState) : [];
  svg.append('g').selectAll('path').data(others).join('path').attr('class', 'ei-etother').attr('d', (d) => line(d.pts))
    .on('click', (ev, d) => epick(d.state)).append('title').text((d) => d.state);
  const india = S.find((d) => d.state === 'India'), me = S.find((d) => d.state === eState);
  if (india) svg.append('path').attr('class', 'ei-etindia').attr('d', line(india.pts));
  if (me) svg.append('path').attr('class', 'ei-etme').attr('d', line(me.pts));
  // names at the line ends, pushed apart if they would touch
  const ends = [me && [me, 'ei-etmelab', eshort(me.state)], india && [india, 'ei-eindialab', 'India']].filter(Boolean).map(([d, c, t]) => ({c, t: (W < 520 ? '' : t + ' ') + lakh(d.pts[d.pts.length - 1].v), p: d.pts[d.pts.length - 1]}));
  ends.forEach((e) => { e.ly = y(e.p.v) + 4; });
  if (ends.length === 2 && Math.abs(ends[0].ly - ends[1].ly) < 13) { const up = ends[0].ly < ends[1].ly ? 0 : 1; ends[up].ly = ends[1 - up].ly - 13; }
  if (me) svg.append('text').attr('class', 'ei-etmelab').attr('x', x(me.pts[0].y)).attr('y', y(me.pts[0].v) - 8).text(lakh(me.pts[0].v));
  svg.selectAll('circle.ei-etend').data(ends).join('circle').attr('class', (e) => 'ei-etend ' + (e.c === 'ei-etmelab' ? 'ei-etmedot' : 'ei-etindiadot')).attr('r', 4).attr('cx', (e) => x(e.p.y)).attr('cy', (e) => y(e.p.v));
  svg.append('g').selectAll('text').data(ends).join('text').attr('class', (e) => e.c).attr('x', (e) => x(e.p.y) + 6).attr('y', (e) => e.ly).text((e) => e.t);
  // hover: the nearest year and the nearest line; the tip names that state and gives its figures. Clicking a state's line chooses it
  const guide = svg.append('line').attr('class', 'ei-etguide').attr('y1', T).attr('y2', H - B).style('display', 'none');
  const hot = svg.append('path').attr('class', 'ei-ethover').style('display', 'none').style('pointer-events', 'none');
  const dots = svg.append('g').style('pointer-events', 'none');
  const shown = [me, india, ...others].filter(Boolean);
  let near = null;
  const hit = svg.append('rect').attr('x', L).attr('y', T).attr('width', W - R - L).attr('height', H - B - T).attr('fill', 'transparent');
  hit.on('pointermove', (ev) => {
      const [mx, my] = d3.pointer(ev), yr = ys[Math.max(0, Math.min(ys.length - 1, Math.round((mx - L) / ((W - R - L) / Math.max(1, ys.length - 1)))))];
      guide.style('display', null).attr('x1', x(yr)).attr('x2', x(yr));
      const at = (d) => d && d.pts.find((p) => p.y === yr);
      near = shown.map((d) => [d, at(d)]).filter(([, p]) => p).sort((p, q) => Math.abs(y(p[1].v) - my) - Math.abs(y(q[1].v) - my))[0] || null;
      if (!near) { tip.hide(); return; }
      const [d, p] = near, isIn = d.state === 'India', iv = at(india), prevY = ys[ys.indexOf(yr) - 1], pv = prevY && d.pts.find((q) => q.y === prevY);
      const rk = S.filter((z) => z.state !== 'India').map((z) => [z.state, at(z)?.v]).filter((z) => z[1] != null).sort((m, n) => n[1] - m[1]), r = rk.findIndex((z) => z[0] === d.state);
      hot.style('display', d === me || isIn ? 'none' : null).attr('d', line(d.pts));
      hit.style('cursor', isIn || d === me ? 'default' : 'pointer');
      dots.selectAll('circle').data([[p, isIn ? 'ei-etindiadot' : 'ei-etmedot']]).join('circle').attr('r', 5).attr('class', (z) => z[1]).attr('cx', x(yr)).attr('cy', y(p.v));
      const L2 = [`${isIn ? 'India average' : d.state} · ${yr}`, `${rupee(p.v)} per person a year`];
      if (!isIn && iv) L2.push(`${(p.v / iv.v).toFixed(2)} times India (${rupee(iv.v)})`);
      if (!isIn && r >= 0) L2.push(`${ord(r + 1)} richest of ${rk.length} that year`);
      if (pv) { const g = 100 * (p.v / pv.v - 1); L2.push(`${g >= 0 ? 'Up' : 'Down'} ${Math.abs(g).toFixed(1)}% on ${prevY}`); }
      if (!isIn && d !== me) L2.push('Click to choose this state');
      tip.show(ev, L2.join('\n'));
    })
    .on('pointerleave', () => { guide.style('display', 'none'); hot.style('display', 'none'); dots.selectAll('circle').remove(); tip.hide(); near = null; })
    .on('click', () => { if (near && near[0].state !== 'India' && near[0] !== me) epick(near[0].state); });
});
// ---- where each state's income comes from: one bar per state split into the four sector groups, labelled; sort by any group ----
let eRankBy = 'Farming', eRankDir = -1;
function erankRows() {
  const want = eyearNow(), st = [...new Set(erows().filter((r) => r.measure === 'nsva' && r.state !== 'India').map((r) => r.state))];
  const R = st.map((s) => { const m = emix(s, want); return m && m.now.t ? {state: s, y: m.now.y, sh: Object.fromEntries(EGROUPS.map(([k]) => [k, 100 * m.now.g[k] / m.now.t]))} : null; }).filter(Boolean);
  const rank = {}; EGROUPS.forEach(([k]) => { rank[k] = new Map([...R].sort((a, b) => b.sh[k] - a.sh[k]).map((d, i) => [d.state, i + 1])); });
  return {want, R, rank};
}
// the sort buttons, one per sector in its own colour, plus A to Z
dash.draw('erankhead', (el) => {
  const mk = (key, label, col) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-ssort'; b.setAttribute('aria-pressed', String(eRankBy === key));
    if (col) { b.style.setProperty('--c', col); b.style.setProperty('--t', etxt(key)); const i = document.createElement('i'); b.append(i); }
    b.append(label + (eRankBy === key && key !== 'state' ? (eRankDir < 0 ? ' — highest first' : ' — lowest first') : ''));
    b.onclick = () => { if (eRankBy === key) eRankDir = -eRankDir; else { eRankBy = key; eRankDir = key === 'state' ? 1 : -1; } dash.draw('erankhead'); dash.draw('erank'); };
    return b;
  };
  const lab = document.createElement('span'); lab.className = 'ei-k'; lab.textContent = 'Sort states by:';
  el.replaceChildren(lab, ...EGROUPS.map(([k, c]) => mk(k, k, c)), mk('state', 'Name, A to Z'));
});
dash.draw('erank', (tb) => {
  const {want, R, rank} = erankRows(), n = R.length;
  const S = [...R].sort((a, b) => eRankBy === 'state' ? eRankDir * a.state.localeCompare(b.state) : eRankDir * (a.sh[eRankBy] - b.sh[eRankBy]));
  tb.replaceChildren(...S.map((d) => {
    const tr = document.createElement('tr'); if (d.state === eState) tr.className = 'on';
    const c1 = tr.insertCell(), b = document.createElement('button'); b.type = 'button'; b.className = 'ei-erow'; b.textContent = d.state + (d.y !== want ? ` (${d.y} figures)` : '');
    b.setAttribute('aria-pressed', String(d.state === eState)); b.onclick = () => epick(d.state); c1.append(b);
    // one bar, four coloured parts, each labelled with its share when there is room
    const c2 = tr.insertCell(), bar = document.createElement('div'); bar.className = 'ei-sbar';
    bar.setAttribute('role', 'img'); bar.setAttribute('aria-label', `${d.state}: ` + EGROUPS.map(([k]) => `${k} ${Math.round(d.sh[k])}%`).join(', '));
    EGROUPS.forEach(([k, col]) => { const seg = document.createElement('span'); seg.style.width = d.sh[k].toFixed(2) + '%'; seg.style.background = col; seg.style.color = etxt(k); seg.title = `${k}: ${d.sh[k].toFixed(1)}%`;
      if (d.sh[k] >= 9) seg.textContent = Math.round(d.sh[k]) + '%'; if (k === eRankBy) seg.className = 'on'; bar.append(seg); });
    c2.append(bar);
    // the biggest source, in words and its colour
    const [bk, bv] = EGROUPS.map(([k]) => [k, d.sh[k]]).sort((x, y) => y[1] - x[1])[0], bc = EGROUPS.find(([k]) => k === bk)[1];
    const c3 = tr.insertCell(), chip = document.createElement('span'); chip.className = 'ei-gchip'; chip.style.background = bc; chip.style.color = etxt(bk); chip.textContent = `${bk} ${Math.round(bv)}%`; c3.append(chip);
    const c4 = tr.insertCell(); c4.className = 'ei-srank';
    if (eRankBy !== 'state') { c4.textContent = `${ord(rank[eRankBy].get(d.state))} of ${n}`; }
    return tr;
  }));
  const th = document.querySelector('#econ-rank th.ei-srank'); if (th) th.textContent = eRankBy === 'state' ? 'Rank' : `Rank for ${eRankBy.toLowerCase()}`;
});
// the headline: plain sentences before the table
dash.draw('eranknote', (el) => {
  const {want, R} = erankRows(); el.replaceChildren(); if (!R.length) { el.textContent = 'No figures loaded.'; return; }
  const big = (d) => EGROUPS.map(([k]) => [k, d.sh[k]]).sort((x, y) => y[1] - x[1])[0][0];
  const cnt = d3.rollup(R, (v) => v.length, big), top = (k) => [...R].sort((a, b) => b.sh[k] - a.sh[k])[0];
  const who = (k) => R.filter((d) => big(d) === k).map((d) => d.state), others = ['Farming', 'Industry', 'Construction'].map((k) => [k, who(k)]).filter(([, v]) => v.length);
  const L = [`In ${cnt.get('Services') || 0} of ${R.length} states and UTs, services (trade, transport, banking, government and so on) bring in the most income.` + (others.length ? ' The exceptions: ' + others.map(([k, v]) => `${k.toLowerCase()} brings in the most in ${v.join(', ')}`).join('; ') + '.' : ''),
    `Most dependent on farming: ${top('Farming').state} (${Math.round(top('Farming').sh.Farming)}% of income). Most industrial: ${top('Industry').state} (${Math.round(top('Industry').sh.Industry)}%). Most service-based: ${top('Services').state} (${Math.round(top('Services').sh.Services)}%).`,
    `Figures are for ${want}, at ${PRICE[ePrice]}.` + (R.some((d) => d.y !== want) ? ' Where a state has not reported that year, its latest year is used and named beside it.' : '')];
  const ul = document.createElement('ul'); ul.className = 'ei-gsum'; L.forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); }); el.append(ul);
});
let eT = 0;
window.addEventListener('resize', () => { clearTimeout(eT); eT = setTimeout(() => { if (!document.getElementById('economy')?.hidden) { dash.draw('emap'); dash.draw('escatter'); dash.draw('etrend'); } if (!document.getElementById('states')?.hidden) dash.draw('eindmap'); if (!document.getElementById('dev')?.hidden) { dash.draw('eindmap'); dash.draw('dscat'); } }, 150); });

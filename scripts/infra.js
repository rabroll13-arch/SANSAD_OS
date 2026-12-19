// ---- Development page: power and roads by state (dashboard/state_infra.csv, made by 27_state_infra.py from RBI's state handbook) ----
// INFRA is filled in by 11_build_site.py: {measure: {state: [[year, value], ...]}}.
const INFRA = {};
const iSeries = (m, st) => ((INFRA[m] || {})[st] || []);
const iLast = (m, st) => { const s = iSeries(m, st); return s.length ? s[s.length - 1] : null; };
const iAt = (m, st, y) => { const p = iSeries(m, st).find((d) => d[0] === y); return p ? p[1] : null; };
const ix = (r) => (r < 0.1 ? '<0.1' : r.toFixed(1)) + '×';
const ifmt = (v, d = 0) => v === null ? '—' : v.toLocaleString('en-IN', {maximumFractionDigits: d, minimumFractionDigits: d});
// ---- filters on the Development page: search, region, states or union territories, and who governs ----
// Regions are the Ministry of Home Affairs' six zonal councils (Sikkim joined the North Eastern Council in 2018);
// the island UTs belong to none and are grouped as Islands.
const DZONE = {
  North: ['Haryana', 'Himachal Pradesh', 'Punjab', 'Rajasthan', 'Jammu & Kashmir', 'Ladakh', 'NCT of Delhi', 'Chandigarh'],
  Central: ['Chhattisgarh', 'Uttarakhand', 'Uttar Pradesh', 'Madhya Pradesh'],
  East: ['Bihar', 'Jharkhand', 'Odisha', 'West Bengal'],
  West: ['Goa', 'Gujarat', 'Maharashtra', 'Dadra & Nagar Haveli and Daman & Diu'],
  South: ['Andhra Pradesh', 'Karnataka', 'Kerala', 'Tamil Nadu', 'Telangana', 'Puducherry'],
  'North East': ['Assam', 'Arunachal Pradesh', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Tripura', 'Sikkim'],
  Islands: ['Andaman & Nicobar Islands', 'Lakshadweep'],
};
const DUT = new Set(['Andaman & Nicobar Islands', 'Chandigarh', 'Dadra & Nagar Haveli and Daman & Diu', 'NCT of Delhi', 'Jammu & Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry']);
var DF = {q: '', zone: '', type: '', ally: ''};
function dfOK(st) {
  if (!DF) return true;
  if (DF.q && !st.toLowerCase().includes(DF.q.toLowerCase())) return false;
  if (DF.zone && !(DZONE[DF.zone] || []).includes(st)) return false;
  if (DF.type === 'state' && DUT.has(st)) return false;
  if (DF.type === 'ut' && !DUT.has(st)) return false;
  if (DF.ally) { const g = (typeof GOV !== 'undefined' ? GOV : []).find((x) => ename(x.state) === st); const a = g ? g.alliance || 'Neither' : 'No state assembly'; if (a !== DF.ally) return false; }
  return true;
}
const dfOn = () => !!(DF.q || DF.zone || DF.type || DF.ally);
const DFTOPICS = new Set(['dev-score', 'dev-scat', 'dev-infra', 'dev-industry', 'dev-health', 'dev-jobs', 'dev-budget', 'dev-crime', 'dev-local']);
const DFDRAW = ['dstory', 'dscore', 'dscoremore', 'dscat', 'dscatnote', 'infra', 'ind', 'health', 'jobs', 'budget', 'crime', 'gpan', 'muni', 'lsay', 'lchart'];
// three groups, a word and a colour each: the colour never stands alone
const IVS = [[1.25, 'Above India', '#2f9e8f'], [0.75, 'Near India', '#b07f00'], [-1, 'Below India', '#c8452f']];
const IGR = [[6, 'Fast', '#2f9e8f'], [3, 'Steady', '#b07f00'], [-1e9, 'Slow', '#c8452f']];
const ichip = (bands, x, text) => {
  const s = document.createElement('span'); if (x === null) { s.textContent = '—'; return s; }
  const [, w, c] = bands.find(([t]) => x >= t); s.className = 'ei-gchip'; s.style.background = c; s.style.color = '#1f1a14'; s.textContent = text ? `${w} · ${text}` : w; return s;
};
let iSortBy = 'pc', iSortDir = -1;
function infraRows() {
  const states = Object.keys(INFRA.power_pc || {}).filter((s) => s !== 'India');
  const pcY = (iLast('power_pc', 'India') || [''])[0], rdY = (iLast('road_area', 'India') || [''])[0];
  const indPc = iAt('power_pc', 'India', pcY), indRd = iAt('road_area', 'India', rdY), indRl = iAt('road_lakh', 'India', rdY);
  const G = new Map(GOV.map((g) => [ename(g.state), g]));
  const D = states.map((st) => {
    const s = iSeries('power_pc', st), i = s.findIndex((p) => p[0] === pcY), last = i >= 0 ? s[i] : null;
    const ten = i >= 10 ? s[i - 10] : null;
    const short = (y) => { const rq = iAt('power_req', st, y), av = iAt('power_avail', st, y); return rq && av !== null ? Math.max(0, 100 * (rq - av) / rq) : null; };
    const worst = s.slice(Math.max(0, i - 9), i + 1).map((p) => ({y: p[0], v: short(p[0])})).filter((p) => p.v !== null).sort((a, b) => b.v - a.v)[0] || null;
    return {state: st, pc: last ? last[1] : null, g10: last && ten && ten[1] > 0 ? 100 * (Math.pow(last[1] / ten[1], 1 / 10) - 1) : null, from: ten ? ten[0] : '',
      short: short(pcY), worst, cap: iAt('capacity', st, pcY), rd: iAt('road_area', st, rdY), rl: iAt('road_lakh', st, rdY), km: iAt('road_km', st, rdY), gov: G.get(st) || null};
  }).filter((d) => d.pc !== null);
  const rank = {}; ['pc', 'g10', 'rd'].forEach((k) => { rank[k] = new Map(D.filter((d) => d[k] !== null).sort((a, b) => b[k] - a[k]).map((d, j) => [d.state, j + 1])); });
  return {pcY, rdY, indPc, indRd, indRl, D, rank};
}
const ICOLS = [['state', 'State'], ['pc', 'Electricity per person a year'], ['g10', 'Its growth each year, last 10 years'], ['short', 'Did supply meet demand?'], ['rd', 'Km of road per 100 sq km'], ['ae', 'Last state election']];
dash.draw('infrahead', (tr) => {
  tr.replaceChildren(...ICOLS.map(([k, t]) => {
    const c = document.createElement('th');
    c.setAttribute('aria-sort', iSortBy === k ? (iSortDir < 0 ? 'descending' : 'ascending') : 'none');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-sortbtn'; b.textContent = t + (iSortBy === k ? (iSortDir < 0 ? ' ↓' : ' ↑') : '');
    b.title = 'Sort by this column';
    b.onclick = () => { if (iSortBy === k) iSortDir = -iSortDir; else { iSortBy = k; iSortDir = k === 'state' || k === 'short' ? 1 : -1; } dash.draw('infrahead'); dash.draw('infra'); };
    c.append(b); return c;
  }));
});
dash.draw('infra', (tb) => {
  const {pcY, rdY, indPc, indRd, D, rank} = infraRows(), n = D.length, pmax = d3.max(D, (d) => d.pc) || 1, rmax = d3.max(D, (d) => d.rd) || 1;
  const key = (d) => iSortBy === 'state' ? d.state : iSortBy === 'ae' ? (d.gov ? d.gov.year : -1) : d[iSortBy];
  const S = [...D].sort((a, b) => { const x = key(a), y = key(b); if (x === null) return 1; if (y === null) return -1; return iSortBy === 'state' ? iSortDir * x.localeCompare(y) : iSortDir * (x - y) || a.state.localeCompare(b.state); });
  const small = (t, cls) => { const s = document.createElement('small'); if (cls) s.className = cls; s.textContent = t; return s; };
  const bar = (w) => { const i = document.createElement('i'); i.style.width = (100 * w).toFixed(1) + '%'; return i; };
  tb.replaceChildren(...S.filter((d) => dfOK(d.state)).map((d) => {
    const tr = document.createElement('tr'); if (d.state === eState) tr.className = 'on';
    const c1 = tr.insertCell(), b = document.createElement('button'); b.type = 'button'; b.className = 'ei-erow'; b.textContent = d.state;
    b.setAttribute('aria-pressed', String(d.state === eState)); b.onclick = () => { epick(d.state); dash.draw('infra'); }; c1.append(b);
    // electricity per person: amount, group against India, place, bar
    const c2 = tr.insertCell(); c2.className = 'ei-gsize';
    const amt = document.createElement('span'); amt.textContent = `${ifmt(d.pc)} kWh`;
    c2.append(amt, ' ', ichip(IVS, indPc ? d.pc / indPc : null, indPc ? ix(d.pc / indPc) : ''), small(`${ord(rank.pc.get(d.state))} of ${n}`), bar(d.pc / pmax));
    const c3 = tr.insertCell(); c3.append(ichip(IGR, d.g10, d.g10 === null ? '' : `${d.g10.toFixed(1)}%`));
    if (d.g10 !== null) c3.append(small(`${ord(rank.g10.get(d.state))} fastest`, 'ei-grk'));
    // supply against demand: this year, and the worst year of the last ten
    const c4 = tr.insertCell();
    if (d.short === null) c4.textContent = '—';
    else {
      const s = document.createElement('span');
      if (d.short < 0.5) { s.className = 'ei-gok'; s.textContent = '✓ Demand met'; } else { s.className = 'ei-gfell'; s.textContent = `▼ ${d.short.toFixed(1)}% short`; }
      c4.append(s);
      if (d.worst && d.worst.v >= 0.5 && d.worst.y !== pcY) c4.append(small(`Worst: ${d.worst.v.toFixed(1)}% short, ${d.worst.y}`, 'ei-grk'));
    }
    const c5 = tr.insertCell(); c5.className = 'ei-gsize';
    if (d.rd === null) c5.textContent = '—';
    else {
      const a = document.createElement('span'); a.textContent = `${ifmt(d.rd)} km`;
      c5.append(a, ' ', ichip(IVS, indRd ? d.rd / indRd : null, indRd ? ix(d.rd / indRd) : ''), small(`${ord(rank.rd.get(d.state))} of ${rank.rd.size}` + (d.rl !== null ? ` · ${ifmt(d.rl)} km per lakh people` : '')), bar(d.rd / rmax));
    }
    const c6 = tr.insertCell(); c6.className = 'ei-gel';
    if (d.gov) {
      const s = document.createElement('span'); s.textContent = d.gov.year;
      const t = document.createElement('small'), dot = document.createElement('i'); dot.className = 'ei-gdot'; dot.style.background = GPC[d.gov.formed_party] || GOTH;
      t.append(dot, `${epname(d.gov.formed_party)} formed the government`); c6.append(s, t);
    } else c6.textContent = 'No state assembly';
    return tr;
  }));
});
// the headline: plain sentences before the table
dash.draw('infranote', (el) => {
  const {pcY, rdY, indPc, indRd, indRl, D, rank} = infraRows(); el.replaceChildren(); if (!D.length) { el.textContent = 'No figures loaded.'; return; }
  const first = (k) => D.find((d) => rank[k].get(d.state) === 1), last = (k) => D.find((d) => rank[k].get(d.state) === rank[k].size);
  const hi = first('pc'), lo = last('pc'), fast = first('g10'), rhi = first('rd'), rlo = last('rd');
  const below = D.filter((d) => d.pc / indPc < 0.75).length, shortN = D.filter((d) => d.short !== null && d.short >= 0.5).length;
  const ul = document.createElement('ul'); ul.className = 'ei-gsum';
  [`In ${pcY} India had ${ifmt(indPc)} kWh of electricity per person. ${hi.state} had the most (${ifmt(hi.pc)} kWh); ${lo.state} the least (${ifmt(lo.pc)} kWh), ${(hi.pc / lo.pc).toFixed(0)} times less.`,
   `${below} of ${D.length} states and UTs had less than three-quarters of India's figure. Fastest rise over 10 years: ${fast.state}, ${fast.g10.toFixed(1)}% a year.`,
   shortN ? `${shortN} fell short of demand by 0.5% or more in ${pcY}; everywhere else supply met demand.` : `Supply met demand almost everywhere in ${pcY}; ten years earlier shortages were common.`,
   `Roads in March ${rdY}: India had ${ifmt(indRd)} km of road for every 100 sq km (${ifmt(indRl)} km per lakh people). Densest: ${rhi.state} (${ifmt(rhi.rd)} km); sparsest: ${rlo.state} (${ifmt(rlo.rd)} km).`]
    .forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); });
  el.append(ul);
});
// ---- industry: factories, factory jobs, and manufacturing's share of the economy (same handbook; ASI and state accounts) ----
const IJG = [[5, 'Fast', '#2f9e8f'], [2, 'Steady', '#b07f00'], [-1e9, 'Slow', '#c8452f']];
let jSortBy = 'wl', jSortDir = -1;
function indRows() {
  const states = Object.keys(INFRA.factories || {}).filter((s) => s !== 'India' && s !== 'Lakshadweep');
  const fY = (iLast('factories', 'India') || [''])[0];
  // the latest year at least 80% of states report manufacturing figures for
  const cnt = {}; Object.values(INFRA.mfg_share || {}).forEach((s) => s.forEach((p) => { cnt[p[0]] = (cnt[p[0]] || 0) + 1; }));
  const most = Math.max(0, ...Object.values(cnt)), mY = Object.keys(cnt).filter((y) => cnt[y] >= most * 0.8).sort().pop() || '';
  const indW = iAt('workers_lakh', 'India', fY) ?? (iLast('workers_lakh', 'India') || [0, null])[1], indM = iAt('mfg_share', 'India', mY);
  const G = new Map(GOV.map((g) => [ename(g.state), g]));
  const D = states.map((st) => {
    const f = iAt('factories', st, fY), w = iSeries('workers', st), i = w.findIndex((p) => p[0] === fY), ten = i >= 10 ? w[i - 10] : null;
    const wl = iAt('workers_lakh', st, fY), wlY = wl !== null ? fY : ((iLast('workers_lakh', st) || [''])[0]);
    const ms = iAt('mfg_share', st, mY) ?? (iLast('mfg_share', st) || [0, null])[1], msY = iAt('mfg_share', st, mY) !== null ? mY : (iLast('mfg_share', st) || [''])[0];
    return {state: st, f, wk: i >= 0 ? w[i][1] : null, wl: wl ?? iAt('workers_lakh', st, wlY), wlY, ms, msY,
      g10: i >= 0 && ten && ten[1] > 0 ? 100 * (Math.pow(w[i][1] / ten[1], 1 / 10) - 1) : null, gov: G.get(st) || null};
  }).filter((d) => d.f !== null);
  const rank = {}; ['f', 'wl', 'g10', 'ms'].forEach((k) => { rank[k] = new Map(D.filter((d) => d[k] !== null).sort((a, b) => b[k] - a[k]).map((d, j) => [d.state, j + 1])); });
  return {fY, mY, indW, indM, D, rank};
}
const JCOLS = [['state', 'State'], ['f', 'Factories'], ['wl', 'Factory workers per lakh people'], ['g10', 'Growth in factory jobs each year, last 10 years'], ['ms', 'Manufacturing’s share of the economy'], ['ae', 'Last state election']];
dash.draw('indhead', (tr) => {
  tr.replaceChildren(...JCOLS.map(([k, t]) => {
    const c = document.createElement('th');
    c.setAttribute('aria-sort', jSortBy === k ? (jSortDir < 0 ? 'descending' : 'ascending') : 'none');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-sortbtn'; b.textContent = t + (jSortBy === k ? (jSortDir < 0 ? ' ↓' : ' ↑') : '');
    b.title = 'Sort by this column';
    b.onclick = () => { if (jSortBy === k) jSortDir = -jSortDir; else { jSortBy = k; jSortDir = k === 'state' ? 1 : -1; } dash.draw('indhead'); dash.draw('ind'); };
    c.append(b); return c;
  }));
});
dash.draw('ind', (tb) => {
  const {fY, mY, indW, indM, D, rank} = indRows(), fmax = d3.max(D, (d) => d.f) || 1, mmax = d3.max(D, (d) => d.ms) || 1;
  const key = (d) => jSortBy === 'state' ? d.state : jSortBy === 'ae' ? (d.gov ? d.gov.year : -1) : d[jSortBy];
  const S = [...D].sort((a, b) => { const x = key(a), y = key(b); if (x === null) return 1; if (y === null) return -1; return jSortBy === 'state' ? jSortDir * x.localeCompare(y) : jSortDir * (x - y) || a.state.localeCompare(b.state); });
  const small = (t, cls) => { const s = document.createElement('small'); if (cls) s.className = cls; s.textContent = t; return s; };
  const bar = (w) => { const i = document.createElement('i'); i.style.width = (100 * w).toFixed(1) + '%'; return i; };
  tb.replaceChildren(...S.filter((d) => dfOK(d.state)).map((d) => {
    const tr = document.createElement('tr'); if (d.state === eState) tr.className = 'on';
    const c1 = tr.insertCell(), b = document.createElement('button'); b.type = 'button'; b.className = 'ei-erow'; b.textContent = d.state;
    b.setAttribute('aria-pressed', String(d.state === eState)); b.onclick = () => { epick(d.state); dash.draw('ind'); dash.draw('infra'); }; c1.append(b);
    const c2 = tr.insertCell(); c2.className = 'ei-gsize';
    const a = document.createElement('span'); a.textContent = ifmt(d.f); c2.append(a, small(`${ord(rank.f.get(d.state))} of ${rank.f.size}`), bar(d.f / fmax));
    const c3 = tr.insertCell();
    if (d.wl === null) c3.textContent = '—';
    else { const s = document.createElement('span'); s.textContent = ifmt(d.wl) + ' '; c3.append(s, ichip(IVS, indW ? d.wl / indW : null, indW ? ix(d.wl / indW) : ''), small(`${ord(rank.wl.get(d.state))} of ${rank.wl.size}` + (d.wk !== null ? ` · ${ifmt(d.wk)} workers` : ''), 'ei-grk')); }
    const c4 = tr.insertCell(); c4.append(ichip(IJG, d.g10, d.g10 === null ? '' : `${d.g10.toFixed(1)}%`));
    if (d.g10 !== null) c4.append(small(d.g10 < 0 ? 'fewer jobs than 10 years ago' : `${ord(rank.g10.get(d.state))} fastest`, 'ei-grk'));
    const c5 = tr.insertCell(); c5.className = 'ei-gsize';
    if (d.ms === null) c5.textContent = '—';
    else { const s = document.createElement('span'); s.textContent = `${d.ms.toFixed(1)}%`; c5.append(s, ' ', ichip(IVS, indM ? d.ms / indM : null, indM ? ix(d.ms / indM) : ''), small(`${ord(rank.ms.get(d.state))} of ${rank.ms.size}` + (d.msY !== mY ? ` · ${d.msY} figure` : '')), bar(d.ms / mmax)); }
    const c6 = tr.insertCell(); c6.className = 'ei-gel';
    if (d.gov) {
      const s = document.createElement('span'); s.textContent = d.gov.year;
      const t = document.createElement('small'), dot = document.createElement('i'); dot.className = 'ei-gdot'; dot.style.background = GPC[d.gov.formed_party] || GOTH;
      t.append(dot, `${epname(d.gov.formed_party)} formed the government`); c6.append(s, t);
    } else c6.textContent = 'No state assembly';
    return tr;
  }));
});
dash.draw('indnote', (el) => {
  const {fY, mY, indW, indM, D, rank} = indRows(); el.replaceChildren(); if (!D.length) { el.textContent = 'No figures loaded.'; return; }
  const first = (k) => D.find((d) => rank[k].get(d.state) === 1), last = (k) => D.find((d) => rank[k].get(d.state) === rank[k].size);
  const top5 = [...D].sort((a, b) => b.f - a.f).slice(0, 5), indF = iAt('factories', 'India', fY), share5 = indF ? 100 * d3.sum(top5, (d) => d.f) / indF : null;
  const wh = first('wl'), wlo = last('wl'), fast = first('g10'), mh = first('ms'), fewer = D.filter((d) => d.g10 !== null && d.g10 < 0).length;
  const ul = document.createElement('ul'); ul.className = 'ei-gsum';
  [`India had ${ifmt(indF)} factories in ${fY}. Five states had ${share5 === null ? 'most' : Math.round(share5) + '%'} of them: ${top5.map((d) => d.state).join(', ')}.`,
   `Factory jobs per lakh people: ${ifmt(indW)} across India. Most: ${wh.state} (${ifmt(wh.wl)}); fewest: ${wlo.state} (${ifmt(wlo.wl)}).`,
   `Fastest growth in factory jobs over 10 years: ${fast.state}, ${fast.g10.toFixed(1)}% a year.` + (fewer ? ` ${fewer} had fewer factory jobs than ten years earlier.` : ''),
   `Manufacturing was ${indM === null ? '—' : indM.toFixed(1) + '%'} of the states’ combined economy in ${mY}; the biggest share was in ${mh.state} (${mh.ms.toFixed(1)}%).`]
    .forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); });
  el.append(ul);
});
// ---- reusable ranked table for the social measures: one column per measure, each compared with India ----
// col: {k, m (measure), t (heading), lower (true when a lower figure is better), fmt, band(v, india) -> 0 good / 1 near / 2 bad, chip(v, india) -> text, sub(d)}
const SBAND = [['#2f9e8f', 'Better'], ['#b07f00', 'Near'], ['#c8452f', 'Worse']];  // the key above each table says 'than India'
const ratioBand = (lower, lo = 0.8, hi = 1.2) => (v, ind) => { const r = v / ind; return lower ? (r <= lo ? 0 : r < hi ? 1 : 2) : (r >= hi ? 0 : r > lo ? 1 : 2); };
const latestYear = (m) => { const cnt = {}; Object.entries(INFRA[m] || {}).forEach(([st, s]) => { if (st !== 'India') s.forEach((p) => { cnt[p[0]] = (cnt[p[0]] || 0) + 1; }); });
  const most = Math.max(0, ...Object.values(cnt)); return Object.keys(cnt).filter((y) => cnt[y] >= most * 0.8).sort().pop() || ''; };
function devTable(id, cols) {
  const sort = {by: cols[0].k, dir: cols[0].lower ? 1 : -1};
  const rows = () => {
    const Y = {}, I = {}; cols.forEach((c) => { Y[c.k] = c.y || latestYear(c.m); I[c.k] = iAt(c.m, 'India', Y[c.k]); });
    const G = new Map(GOV.map((g) => [ename(g.state), g]));
    const states = [...new Set(cols.flatMap((c) => Object.keys(INFRA[c.m] || {})))].filter((s) => s !== 'India' && s !== 'Others');
    const D = states.map((st) => { const d = {state: st, gov: G.get(st) || null}; cols.forEach((c) => { d[c.k] = iAt(c.m, st, Y[c.k]); }); return d; })
      .filter((d) => cols.some((c) => d[c.k] !== null));
    const rank = {}; cols.forEach((c) => { rank[c.k] = new Map(D.filter((d) => d[c.k] !== null).sort((a, b) => c.lower ? a[c.k] - b[c.k] : b[c.k] - a[c.k]).map((d, j) => [d.state, j + 1])); });
    return {Y, I, D, rank};
  };
  dash.draw(id + 'head', (tr) => {
    const all = [{k: 'state', t: 'State'}, ...cols, {k: 'ae', t: 'Last state election'}];
    tr.replaceChildren(...all.map((c) => {
      const th = document.createElement('th'); th.setAttribute('aria-sort', sort.by === c.k ? (sort.dir < 0 ? 'descending' : 'ascending') : 'none');
      const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-sortbtn'; b.title = 'Sort by this column';
      b.textContent = c.t + (sort.by === c.k ? (sort.dir < 0 ? ' ↓' : ' ↑') : '');
      // first click puts the best first: lowest for 'lower is better' measures
      b.onclick = () => { if (sort.by === c.k) sort.dir = -sort.dir; else { sort.by = c.k; sort.dir = c.k === 'state' || c.lower ? 1 : -1; } dash.draw(id + 'head'); dash.draw(id); };
      th.append(b); return th;
    }));
  });
  dash.draw(id, (tb) => {
    const {Y, I, D, rank} = rows();
    const key = (d) => sort.by === 'state' ? d.state : sort.by === 'ae' ? (d.gov ? d.gov.year : -1) : d[sort.by];
    const S = [...D].sort((a, b) => { const x = key(a), y = key(b); if (x === null) return 1; if (y === null) return -1; return sort.by === 'state' ? sort.dir * x.localeCompare(y) : sort.dir * (x - y) || a.state.localeCompare(b.state); });
    tb.replaceChildren(...S.filter((d) => dfOK(d.state)).map((d) => {
      const tr = document.createElement('tr'); if (d.state === eState) tr.className = 'on';
      const c1 = tr.insertCell(), b = document.createElement('button'); b.type = 'button'; b.className = 'ei-erow'; b.textContent = d.state;
      b.setAttribute('aria-pressed', String(d.state === eState)); b.onclick = () => { epick(d.state); }; c1.append(b);
      cols.forEach((c) => {
        const td = tr.insertCell(), v = d[c.k];
        if (v === null) { td.textContent = '—'; td.className = 'ei-gna'; return; }
        const a = document.createElement('span'); a.textContent = c.fmt(v) + ' '; td.append(a);
        if (I[c.k] !== null && c.band) {
          const [col, word] = SBAND[c.band(v, I[c.k])], s = document.createElement('span');
          s.className = 'ei-gchip'; s.style.background = col; s.style.color = '#1f1a14'; s.textContent = c.chip ? `${word} · ${c.chip(v, I[c.k])}` : word; td.append(s);
        }
        const sm = document.createElement('small'); sm.className = 'ei-grk'; const rk = rank[c.k].get(d.state), n = rank[c.k].size; sm.textContent = (rk === 1 ? `${c.band ? 'Best' : 'Highest'} of ${n}` : rk === n ? `${c.band ? 'Worst' : 'Lowest'} of ${n}` : `${ord(rk)} of ${n}`) + (c.sub ? c.sub(d) : ''); td.append(sm);
      });
      const c6 = tr.insertCell(); c6.className = 'ei-gel';
      if (d.gov) {
        const s = document.createElement('span'); s.textContent = d.gov.year;
        const t = document.createElement('small'), dot = document.createElement('i'); dot.className = 'ei-gdot'; dot.style.background = GPC[d.gov.formed_party] || GOTH;
        t.append(dot, `${epname(d.gov.formed_party)} formed the government`); c6.append(s, t);
      } else c6.textContent = 'No state assembly';
      return tr;
    }));
  });
  return rows;
}
const sHealth = devTable('health', [
  {k: 'imr', m: 'imr', t: 'Babies who die before age 1, per 1,000 born', lower: true, fmt: (v) => ifmt(v), band: ratioBand(true), chip: (v, i) => ix(v / i)},
  {k: 'mmr', m: 'mmr', t: 'Mothers who die in childbirth, per 1 lakh births', lower: true, fmt: (v) => ifmt(v), band: ratioBand(true), chip: (v, i) => ix(v / i)},
  {k: 'le', m: 'life_exp', t: 'Life expectancy at birth', lower: false, fmt: (v) => `${v.toFixed(1)} years`,
    band: (v, i) => (v - i >= 2 ? 0 : v - i > -2 ? 1 : 2), chip: (v, i) => `${v >= i ? '+' : '−'}${Math.abs(v - i).toFixed(1)} yrs`},
]);
const sJobs = devTable('jobs', [
  {k: 'ur', m: 'unemp_rural', t: 'Unemployed, villages (per 1,000 seeking work)', lower: true, fmt: (v) => ifmt(v), band: ratioBand(true), chip: (v, i) => ix(v / i)},
  {k: 'uu', m: 'unemp_urban', t: 'Unemployed, towns and cities (per 1,000)', lower: true, fmt: (v) => ifmt(v), band: ratioBand(true), chip: (v, i) => ix(v / i)},
  {k: 'mp', m: 'mpi_poor', t: 'People who are poor (multidimensional), %', lower: true, fmt: (v) => `${v.toFixed(1)}%`, band: ratioBand(true, 0.75, 1.25), chip: (v, i) => ix(v / i),
    sub: (d) => { const o = iAt('mpi_poor', d.state, '2015-16'); return o !== null && d.mp !== null ? ` · ${o.toFixed(1)}% in 2015-16` : ''; }},
  {k: 'gs', m: 'ger_sec', t: 'Enrolled in classes 9–12, % of that age group', lower: false, fmt: (v) => `${v.toFixed(1)}%`, band: ratioBand(false, 0.9, 1.1), chip: (v, i) => ix(v / i)},
]);
const snote = (id, rows, lines) => dash.draw(id + 'note', (el) => {
  const R = rows(); el.replaceChildren(); if (!R.D.length) { el.textContent = 'No figures loaded.'; return; }
  const best = (k) => R.D.find((d) => R.rank[k].get(d.state) === 1), worst = (k) => R.D.find((d) => R.rank[k].get(d.state) === R.rank[k].size);
  const ul = document.createElement('ul'); ul.className = 'ei-gsum';
  lines(R, best, worst).forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); }); el.append(ul);
});
snote('health', sHealth, ({Y, I}, best, worst) => [
  `Of every 1,000 babies born in India in ${Y.imr}, ${ifmt(I.imr)} died before their first birthday. Fewest: ${best('imr').state} (${ifmt(best('imr').imr)}); most: ${worst('imr').state} (${ifmt(worst('imr').imr)}).`,
  `Mothers who died in childbirth, ${Y.mmr}: ${ifmt(I.mmr)} per lakh births across India, from ${ifmt(best('mmr').mmr)} in ${best('mmr').state} to ${ifmt(worst('mmr').mmr)} in ${worst('mmr').state}. Smaller states are grouped together in this survey, so they have no figure of their own.`,
  `A child born in India in ${Y.le} can expect to live ${I.le.toFixed(1)} years: ${best('le').le.toFixed(1)} in ${best('le').state}, ${worst('le').le.toFixed(1)} in ${worst('le').state}.`]);
snote('jobs', sJobs, ({Y, I, D}, best, worst) => [
  `Unemployment in ${Y.ur}: ${ifmt(I.ur)} of every 1,000 people looking for work in villages had none, and ${ifmt(I.uu)} in towns and cities. Highest in towns: ${worst('uu').state} (${ifmt(worst('uu').uu)}).`,
  `${I.mp.toFixed(1)}% of Indians were multidimensionally poor in ${Y.mp} (short of health, schooling and living standards together), down from ${iAt('mpi_poor', 'India', '2015-16').toFixed(1)}% in 2015-16. Highest: ${worst('mp').state} (${worst('mp').mp.toFixed(1)}%); lowest: ${best('mp').state} (${best('mp').mp.toFixed(1)}%).`,
  `In ${Y.gs}, ${I.gs.toFixed(1)}% of India’s 14–17 year olds were enrolled in classes 9–12: ${best('gs').state} ${best('gs').gs.toFixed(1)}%, ${worst('gs').state} ${worst('gs').gs.toFixed(1)}%.`]);

// ---- state budgets, 2023-24 accounts (the latest audited year), each set against the state's GSDP ----
const BY = '2023-24';
const sBudget = devTable('budget', [
  {k: 'gfd', m: 'gfd_gsdp', y: BY, t: 'Borrowing to cover the year’s spending (fiscal deficit), % of GSDP', lower: true, fmt: (v) => `${v.toFixed(1)}%`,
    band: (v) => (v <= 3 ? 0 : v <= 4 ? 1 : 2)},
  {k: 'debt', m: 'debt_gsdp', y: BY, t: 'Debt, % of GSDP', lower: true, fmt: (v) => `${v.toFixed(1)}%`, band: (v) => (v <= 25 ? 0 : v <= 35 ? 1 : 2)},
  {k: 'cap', m: 'capex_gsdp', y: BY, t: 'Spent on building assets, % of GSDP', lower: false, fmt: (v) => `${v.toFixed(1)}%`, band: ratioBand(false), chip: (v, i) => ix(v / i)},
  {k: 'soc', m: 'social_pc', y: BY, t: 'Spent on health, schools and welfare, per person', lower: false, fmt: (v) => '₹' + ifmt(v), band: ratioBand(false), chip: (v, i) => ix(v / i),
    sub: (d) => { const g = iAt('social_gsdp', d.state, BY); return g !== null ? ` · ${g.toFixed(1)}% of GSDP` : ''; }},
]);
snote('budget', sBudget, ({I, D}, best, worst) => {
  const over = D.filter((d) => d.gfd !== null && d.gfd > 3).length, n = D.filter((d) => d.gfd !== null).length, hiDebt = D.filter((d) => d.debt !== null && d.debt > 35);
  return [
    `In ${BY} the states together borrowed ${I.gfd.toFixed(1)}% of their combined GSDP to cover spending. ${over} of ${n} went over the usual 3% limit; the most was ${worst('gfd').state} (${worst('gfd').gfd.toFixed(1)}%).`,
    `Their debts came to ${I.debt.toFixed(1)}% of GSDP at the end of March 2024. Highest: ${worst('debt').state} (${worst('debt').debt.toFixed(1)}%); lowest: ${best('debt').state} (${best('debt').debt.toFixed(1)}%). ${hiDebt.length} states owed more than 35%.`,
    `Spending on building assets such as roads, buildings and irrigation was ${I.cap.toFixed(1)}% of GSDP; ${best('cap').state} spent the most (${best('cap').cap.toFixed(1)}%), ${worst('cap').state} the least (${worst('cap').cap.toFixed(1)}%).`,
    `Spending on health, schools, welfare and other social services per person ranged from ₹${ifmt(worst('soc').soc)} in ${worst('soc').state} to ₹${ifmt(best('soc').soc)} in ${best('soc').state}.`];
});

// ---- crime: NCRB Crime in India 2024, rates of registered cases ----
const sCrime = devTable('crime', [
  {k: 'all', m: 'crime_rate', t: 'All registered crimes, per lakh people', lower: true, fmt: (v) => ifmt(v), band: ratioBand(true, 0.75, 1.25), chip: (v, i) => ix(v / i)},
  {k: 'wom', m: 'crime_women', t: 'Crimes against women, per lakh women', lower: true, fmt: (v) => ifmt(v, 1), band: ratioBand(true, 0.75, 1.25), chip: (v, i) => ix(v / i)},
  {k: 'sc', m: 'crime_sc', t: 'Crimes against Scheduled Castes, per lakh SC people', lower: true, fmt: (v) => ifmt(v, 1), band: ratioBand(true, 0.75, 1.25), chip: (v, i) => ix(v / i)},
]);
snote('crime', sCrime, ({I}, best, worst) => [
  `In 2024 India registered ${ifmt(I.all)} crimes per lakh people (both the Indian Penal Code / Bharatiya Nyaya Sanhita and special and local laws). Highest: ${worst('all').state} (${ifmt(worst('all').all)}); lowest: ${best('all').state} (${ifmt(best('all').all)}).`,
  `Crimes against women: ${ifmt(I.wom, 1)} per lakh women across India; highest in ${worst('wom').state} (${ifmt(worst('wom').wom, 1)}), lowest in ${best('wom').state} (${ifmt(best('wom').wom, 1)}).`,
  `Crimes against Scheduled Castes: ${ifmt(I.sc, 1)} per lakh SC people; highest in ${worst('sc').state} (${ifmt(worst('sc').sc, 1)}).`,
  'These are cases the police registered. A higher figure can also mean people report more and police record more, not only that more crime happens.']);

// ---- local bodies: Gram Panchayats and Municipal Corporations, in RBI's own terms (its appendix and statement headings) ----
// Columns without a band are shown without a Better / Worse chip: larger receipts or a bigger budget are not by themselves better or worse.
const glakh = (v) => `₹${v.toFixed(1)} lakh`, pc1 = (v) => `${v.toFixed(1)}%`, pc2 = (v) => `${v.toFixed(2)}%`;
const GPCOLS = [
  {k: 'own', m: 'gp_own', y: '2024-25', t: 'Own Source Revenue, % of Total Receipts', lower: false, fmt: pc1, band: ratioBand(false), chip: (v, i) => ix(v / i)},
  {k: 'rec', m: 'gp_receipts', y: '2024-25', t: 'Total Receipts per Gram Panchayat', lower: false, fmt: glakh},
  {k: 'cen', m: 'gp_centre', y: '2024-25', t: 'Grants from Centre, % of Total Receipts', lower: false, fmt: pc1},
  {k: 'spd', m: 'gp_spend', y: '2024-25', t: 'Total Expenditure per Gram Panchayat', lower: false, fmt: glakh},
];
const MCCOLS = [
  {k: 'own', m: 'mc_own', y: '2021-22', t: 'Own Revenue / Revenue Receipts', lower: false, fmt: (v) => `${Math.round(v)}%`, band: ratioBand(false), chip: (v, i) => ix(v / i)},
  {k: 'rev', m: 'mc_rev_gsdp', y: '2021-22', t: 'Revenue Receipts, per cent of GSDP', lower: false, fmt: pc2},
  {k: 'cap', m: 'mc_cap_gsdp', y: '2021-22', t: 'Capital Outlay, per cent of GSDP', lower: false, fmt: pc2},
];
const sGP = devTable('gpan', GPCOLS), sMC = devTable('muni', MCCOLS);
snote('gpan', sGP, ({I, D}, best, worst) => [
  `In 2024-25 the average Gram Panchayat in the ${D.length} states with figures had Total Receipts of ${glakh(I.rec)} and Total Expenditure of ${glakh(I.spd)}. Highest receipts: ${best('rec').state} (${glakh(best('rec').rec)} per Gram Panchayat); lowest: ${worst('rec').state} (${glakh(worst('rec').rec)}).`,
  `Own Source Revenue (own tax and own non-tax revenue) was only ${pc1(I.own)} of Total Receipts; Grants from Centre were ${pc1(I.cen)}, and most of the rest came as Grants from State. Highest share of Own Source Revenue: ${best('own').state} (${pc1(best('own').own)}); lowest: ${worst('own').state} (${pc1(worst('own').own)}).`,
  'Gram Panchayats differ a lot in size from state to state, so receipts per Gram Panchayat are not receipts per villager.']);
snote('muni', sMC, ({I}, best, worst) => [
  `In 2021-22 (Accounts), the latest audited year, Own Revenue was ${Math.round(I.own)}% of the Revenue Receipts of India’s Municipal Corporations; the rest came as grants and assigned revenue. Highest: ${best('own').state} (${Math.round(best('own').own)}%); lowest: ${worst('own').state} (${Math.round(worst('own').own)}%).`,
  `Revenue Receipts came to ${pc2(I.rev)} of GSDP across the states with figures, from ${pc2(best('rev').rev)} in ${best('rev').state} to ${pc2(worst('rev').rev)} in ${worst('rev').state}.`,
  `Capital Outlay was ${pc2(I.cap)} of GSDP. ${best('cap').state} was highest (${pc2(best('cap').cap)}); its Municipal Corporations account for much of the all-India figure.`]);

// a heat map for each table: one measure at a time, five equal-sized groups of states, lightest lowest and darkest highest
const LRAMP = {gpan: ['#eef0d8', '#cbd59b', '#9fb05e', '#6f8a34', '#3f5a18'], muni: ['#e4ebf3', '#b5cadf', '#7fa3c6', '#4b79a8', '#244a76']};
const LNONE = '#e7ddcb', LPICK = {gpan: 'own', muni: 'own'};
function devHeat(id, rows, cols) {
  dash.draw(id + 'map', (el) => {
    const G = egeo(); el.replaceChildren(); if (!G) { el.textContent = 'Loading the map…'; return; }
    const {Y, I, D} = rows(), c = cols.find((x) => x.k === LPICK[id]) || cols[0], val = new Map(D.filter((d) => d[c.k] !== null).map((d) => [d.state, d[c.k]]));
    // which measure: one button per column
    const seg = document.createElement('div'); seg.className = 'ei-seg ei-lheatpick'; seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'Colour the map by');
    cols.forEach((x) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = x.t; b.setAttribute('aria-pressed', String(x === c));
      b.onclick = () => { LPICK[id] = x.k; dash.draw(id + 'map'); }; seg.append(b); });
    const vs = [...val.values()].sort((a, b) => a - b), q = [1, 2, 3, 4].map((i) => d3.quantileSorted(vs, i / 5)), ramp = LRAMP[id];
    const bin = (v) => q.filter((t) => v > t).length, col = (st) => val.has(st) ? ramp[bin(val.get(st))] : LNONE;
    const key = document.createElement('div'); key.className = 'ei-key';
    const edges = [vs[0], ...q, vs[vs.length - 1]];
    ramp.forEach((r, i) => { const s = document.createElement('span'), b = document.createElement('i'); b.style.background = r; s.append(b, `${c.fmt(edges[i])} to ${c.fmt(edges[i + 1])}`); key.append(s); });
    { const s = document.createElement('span'), b = document.createElement('i'); b.style.background = LNONE; s.append(b, 'No figure'); key.append(s); }
    const box = document.createElement('div'); box.className = 'ei-econ ei-lheat';
    el.append(seg, key, box);
    const W = Math.min(box.clientWidth || 600, 640), kx = Math.cos(23 * Math.PI / 180);
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    G.S.forEach((s) => s.rings.forEach((r) => r.forEach(([x, yy]) => { if (x < x0) x0 = x; if (x > x1) x1 = x; if (yy < y0) y0 = yy; if (yy > y1) y1 = yy; })));
    const k = (W - 16) / ((x1 - x0) * kx), H = Math.round((y1 - y0) * k + 16), px = (x) => (x - x0) * kx * k + 8, py = (yy) => (y1 - yy) * k + 8;
    const svg = d3.select(box).append('svg').attr('width', W).attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'img')
      .attr('aria-label', `Map of states shaded by ${c.t}, ${Y[c.k]}. The same figures are in the table below.`), tip = tipFor(box);
    const say = (st) => `${st}\n${c.t}, ${Y[c.k]}: ${val.has(st) ? c.fmt(val.get(st)) : 'no figure'}${I[c.k] !== null ? `\nIndia: ${c.fmt(I[c.k])}` : ''}`;
    svg.append('g').selectAll('path').data(G.S).join('path').attr('class', 'ei-itop').attr('fill-rule', 'evenodd')
      .style('fill', (s) => col(s.state)).style('stroke', '#fffcf6').style('stroke-width', 0.8)
      .attr('d', (s) => s.rings.map((r) => 'M' + r.map(([x, yy]) => px(x).toFixed(1) + ',' + py(yy).toFixed(1)).join('L') + 'Z').join(''))
      .on('pointermove', (ev, s) => tip.show(ev, say(s.state))).on('pointerleave', () => tip.hide())
      .on('click', (ev, s) => { tip.hide(); if (val.has(s.state)) epick(s.state); });
  });
}
devHeat('gpan', sGP, GPCOLS); devHeat('muni', sMC, MCCOLS);

// ---- local bodies, made simple: four numbers, then one chart at a time (pick the body and the question) ----
const LBY = '2024-25', LBY0 = '2023-24', LMY = '2021-22', LMY0 = '2019-20';
const lv = (m, st, y) => iAt(m, st, y);
const r100 = (v) => `₹${Math.round(v)}`;
const LGP = () => Object.keys(INFRA.gp_own || {}).filter((s) => s !== 'India' && lv('gp_own', s, LBY) !== null);
const LMC = () => Object.keys(INFRA.mc_own || {}).filter((s) => s !== 'India' && lv('mc_own', s, LMY) !== null);
const LREST = '#d3c7b3';
let lState = '', lView = 'gp', lQ = 'fund', lAll = false;
const LSET = {
  gp: {name: 'Gram Panchayats', y: LBY, list: LGP, q: {
    fund: {b: 'Who pays', segs: [['gp_own', 'Own Source Revenue', '#1f8a5c'], ['gp_statesh', 'Grants from State', '#4f6fc4'], ['gp_centre', 'Grants from Centre', '#e07b1f']], rest: 'Other, or not split', val: 'gp_own', lab: 'Own Source Revenue'},
    spend: {b: 'What it is spent on', segs: [['gp_sp_trans', 'Transportation', '#6f9a1f'], ['gp_sp_water', 'Water Supply and Sanitation', '#1f7fb8'], ['gp_sp_pr', 'Panchayati Raj Programmes', '#d0661f'], ['gp_sp_welfare', 'Social Security and Welfare', '#a35cc9']], rest: 'Everything else', val: 'gp_sp_water', lab: 'Water Supply and Sanitation'},
    trend: {b: 'Own money: up or down', m: 'gp_own', y0: LBY0, y1: LBY}}},
  mc: {name: 'Municipal Corporations', y: LMY, list: LMC, q: {
    fund: {b: 'Who pays', segs: [['mc_owntax', 'Own Tax Revenue', '#1f8a5c'], ['mc_ownnontax', 'Own Non-Tax Revenue', '#4f6fc4']], rest: 'Grants and other', val: 'mc_own', lab: 'Own Revenue (Own Tax plus Own Non-Tax)'},
    spend: {b: 'What it is spent on', segs: [['mc_estab', 'Establishment (salaries, pensions)', '#e07b1f'], ['mc_om', 'Operation and Maintenance', '#4f6fc4']], rest: 'Other spending', val: 'mc_estab', lab: 'Establishment'},
    trend: {b: 'Own money: up or down', m: 'mc_own', y0: LMY0, y1: LMY}}},
};
const LDRAW = ['lfind', 'lctl', 'lcard', 'lsay', 'lchart', 'gpanmap', 'munimap'];
const lRedraw = () => ['lctl', 'lcard', 'lsay', 'lchart'].forEach((k) => dash.draw(k));
const lPick = (st) => { lState = st; lRedraw(); };
const lrank = (m, y, list) => list().map((s) => [s, lv(m, s, y)]).filter((x) => x[1] !== null).sort((p, q) => q[1] - p[1]);
const lnames = (a) => a.length > 1 ? a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1] : a[0];
// the four numbers
dash.draw('lfind', (el) => {
  const T = [
    [r100(lv('gp_own', 'India', LBY)), 'of every ₹100 a Gram Panchayat gets is money it raised itself. The rest is grants.'],
    [r100(lv('gp_sp_water', 'India', LBY)), 'of every ₹100 a Gram Panchayat spends goes on water and sanitation.'],
    [r100(lv('mc_own', 'India', LMY)), 'of every ₹100 a Municipal Corporation gets is money it raised itself.'],
    [r100(lv('mc_estab', 'India', LMY)), 'of every ₹100 a Municipal Corporation spends goes on salaries and pensions.'],
  ];
  el.replaceChildren(...T.map(([n, t]) => { const d = document.createElement('div'); d.className = 'ei-lfact'; const b = document.createElement('b'); b.textContent = n; const p = document.createElement('span'); p.textContent = t; d.append(b, p); return d; }));
});
// the controls: which body, which question, your state
dash.draw('lctl', (el) => {
  el.replaceChildren();
  const seg = (opts, cur, set, label) => { const g = document.createElement('div'); g.className = 'ei-seg'; g.setAttribute('role', 'group'); g.setAttribute('aria-label', label);
    opts.forEach(([k, t]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = t; b.setAttribute('aria-pressed', String(k === cur)); b.onclick = () => { set(k); lAll = false; lRedraw(); }; g.append(b); }); return g; };
  const S = LSET[lView];
  const sel = document.createElement('select'); sel.setAttribute('aria-label', 'Your state');
  sel.append(new Option('Your state…', ''), ...[...new Set([...LGP(), ...LMC()])].sort().map((s) => new Option(s, s))); sel.value = lState; sel.onchange = () => lPick(sel.value);
  el.append(seg([['gp', 'Gram Panchayats'], ['mc', 'Municipal Corporations']], lView, (k) => { lView = k; }, 'Which local body'),
    seg(Object.entries(S.q).map(([k, q]) => [k, q.b]), lQ, (k) => { lQ = k; }, 'Which question'), sel);
});
// your state, in two short lines
dash.draw('lcard', (el) => {
  el.replaceChildren(); if (!lState) return;   // empty hides it (CSS :empty)
  const line = (lab, m, y, list) => { const v = lv(m, lState, y); if (v === null) return `${lab}: no RBI figures for ${lState}.`;
    const r = lrank(m, y, list), i = r.findIndex((x) => x[0] === lState) + 1; return `${lab}: ${r100(v)} of every ₹100 is their own money (India ${r100(lv(m, 'India', y))}), ${ord(i)} of ${r.length} states.`; };
  [line('Gram Panchayats', 'gp_own', LBY, LGP), line('Municipal Corporations', 'mc_own', LMY, LMC)].forEach((t) => { const p = document.createElement('p'); p.textContent = t; el.append(p); });
});
// the answer, in one line
dash.draw('lsay', (el) => {
  const S = LSET[lView], N = S.list().length;
  const big = (m, y0, y1) => { const b = S.list().filter((st) => lv(m, st, y0) !== null && lv(m, st, y1) !== null && Math.abs(lv(m, st, y1) - lv(m, st, y0)) >= 10); return b.length ? ` Big jumps (${lnames(b)}) may come from provisional figures.` : ''; };
  const updown = (m, y0, y1) => { const D = S.list().map((s) => [lv(m, s, y0), lv(m, s, y1)]).filter((x) => x[0] !== null && x[1] !== null); return [D.filter((x) => x[1] > x[0] + 0.5).length, D.filter((x) => x[1] < x[0] - 0.5).length]; };
  let t = '';
  if (lView === 'gp' && lQ === 'fund') { const n = S.list().filter((s) => lv('gp_own', s, LBY) < 10).length, top = lrank('gp_own', LBY, LGP)[0];
    t = `Most Gram Panchayats live on grants: in ${n} of ${N} states they raise less than ₹10 of every ₹100 themselves. ${top[0]} raises the most (${Math.round(top[1])}%).`; }
  if (lView === 'gp' && lQ === 'spend') t = `Water and sanitation is the biggest cost: ${r100(lv('gp_sp_water', 'India', LBY))} of every ₹100 across India, and ${Math.round(lrank('gp_sp_water', LBY, LGP)[0][1])}% in ${lrank('gp_sp_water', LBY, LGP)[0][0]}.`;
  if (lView === 'gp' && lQ === 'trend') { const [u, d] = updown('gp_own', LBY0, LBY); t = `From ${LBY0} to ${LBY}, the share of their own money rose in ${u} states and fell in ${d}.` + big('gp_own', LBY0, LBY); }
  if (lView === 'mc' && lQ === 'fund') { const low = lrank('mc_own', LMY, LMC).pop(); t = `Cities raise much more of their own money: ${r100(lv('mc_own', 'India', LMY))} of every ₹100 across India. Lowest: ${low[0]} (${Math.round(low[1])}%).`; }
  if (lView === 'mc' && lQ === 'spend') t = `Salaries and pensions are the biggest cost: ${r100(lv('mc_estab', 'India', LMY))} of every ₹100, ${(lv('mc_estab', 'India', LMY) / lv('mc_om', 'India', LMY)).toFixed(1)} times what goes on running services.`;
  if (lView === 'mc' && lQ === 'trend') { const [u, d] = updown('mc_own', LMY0, LMY); t = `From ${LMY0} to ${LMY}, the share of their own money rose in ${u} states and fell in ${d}.`; }
  el.textContent = t;
});
// the chart: India, the top five and the bottom five (and your state), or every state
dash.draw('lchart', (el) => {
  el.replaceChildren();
  const S = LSET[lView], Q = S.q[lQ], trend = lQ === 'trend', m = trend ? Q.m : Q.val, y = trend ? Q.y1 : S.y;
  let L = S.list().filter((s) => dfOK(s) && lv(m, s, y) !== null && (!trend || lv(m, s, Q.y0) !== null));
  L.sort(trend ? (a, b) => (lv(m, b, y) - lv(m, b, Q.y0)) - (lv(m, a, y) - lv(m, a, Q.y0)) : (a, b) => lv(m, b, y) - lv(m, a, y));
  const total = L.length, cut = !lAll && total > 12;
  let rows = cut ? [...L.slice(0, 5), '…', ...L.slice(-5)] : L;
  if (cut && lState && L.includes(lState) && !rows.includes(lState)) rows = [...L.slice(0, 5), '…', lState, '…', ...L.slice(-5)];
  const note = document.createElement('p'); note.className = 'ei-note';
  note.textContent = trend ? `Share of money raised by themselves: open dot ${Q.y0}, filled dot ${Q.y1}. Green rose, red fell; the number is the change in points.` : `${S.name}, ${y}. Each bar is ₹100; the number on the right is ${Q.lab}.`;
  el.append(note);
  if (!trend) {
    const key = document.createElement('div'); key.className = 'ei-key';
    [...Q.segs.map(([, l, c]) => [c, l]), [LREST, Q.rest]].forEach(([c, l]) => { const s = document.createElement('span'), i = document.createElement('i'); i.style.background = c; s.append(i, l); key.append(s); });
    el.append(key);
  }
  const box = document.createElement('div'); box.className = 'ei-lstack'; el.append(box);
  ['India', ...rows].forEach((st) => {
    const row = document.createElement('div');
    if (st === '…') { row.className = 'ei-lrow ei-lgap'; row.textContent = '···'; box.append(row); return; }
    row.className = 'ei-lrow' + (st === 'India' ? ' india' : '') + (st === lState ? ' on' : '');
    const name = document.createElement('button'); name.type = 'button'; name.className = 'ei-lname'; name.textContent = st; name.onclick = () => lPick(st === lState || st === 'India' ? '' : st);
    const bar = document.createElement('div'), val = document.createElement('span'); val.className = 'ei-lval';
    if (trend) {
      const a = lv(m, st, Q.y0), b = lv(m, st, y), up = b >= a, c = up ? '#1f8a5c' : '#c8452f', mx = 100;
      bar.className = 'ei-ldots'; bar.title = `${st}: ${a.toFixed(1)}% in ${Q.y0}, ${b.toFixed(1)}% in ${Q.y1}`;
      const ln = document.createElement('i'); ln.className = 'ln'; ln.style.left = Math.min(a, b) / mx * 100 + '%'; ln.style.width = Math.abs(b - a) / mx * 100 + '%'; ln.style.background = c;
      const d0 = document.createElement('i'); d0.className = 'd0'; d0.style.left = a / mx * 100 + '%'; d0.style.borderColor = c;
      const d1 = document.createElement('i'); d1.className = 'd1'; d1.style.left = b / mx * 100 + '%'; d1.style.background = c;
      bar.append(ln, d0, d1); val.textContent = `${b - a >= 0 ? '+' : '−'}${Math.abs(b - a).toFixed(1)}`; val.style.color = c;
    } else {
      const p = Q.segs.map(([k]) => lv(k, st, y)), rest = Math.max(0, 100 - p.reduce((s, v) => s + (v || 0), 0));
      bar.className = 'ei-lbar'; bar.title = [st, ...Q.segs.map(([, l], i) => `${l}: ${p[i] === null ? 'no figure' : p[i].toFixed(1) + '%'}`), `${Q.rest}: ${rest.toFixed(1)}%`].join('\n');
      Q.segs.forEach(([, , c], i) => { if (p[i]) { const s = document.createElement('i'); s.style.width = p[i] + '%'; s.style.background = c; bar.append(s); } });
      if (rest > 0.05) { const s = document.createElement('i'); s.style.width = rest + '%'; s.style.background = LREST; bar.append(s); }
      val.textContent = `${Math.round(lv(m, st, y))}%`;
    }
    bar.setAttribute('role', 'img'); bar.setAttribute('aria-label', bar.title.replace(/\n/g, '; '));
    row.append(name, bar, val); box.append(row);
  });
  if (total > 12) { const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-lmorebtn'; b.textContent = lAll ? 'Show fewer' : `Show all ${total} states`; b.onclick = () => { lAll = !lAll; dash.draw('lchart'); }; el.append(b); }
});
window.addEventListener('resize', () => { if (devTopic === 'dev-local') LDRAW.forEach((k) => dash.draw(k)); });

// ===================== Making sense of the figures =====================
// One list of measures (DEV) drives everything below: a 0-100 score per section, an overall rank, a trend badge per
// measure, the change since each state's last assembly election, averages by ruling party and alliance, the state
// report card, the two-measure chart and the Development choices on the map. To add a measure, add one line to DEV.
const DSEC = [['infra', 'Power and roads', '#b88a2e'], ['econ', 'Income and industry', '#3a86d6'], ['health', 'Health', '#33a862'],
  ['edu', 'Jobs, poverty and school', '#9b70e6'], ['fin', 'State finances', '#d97a2c'], ['safe', 'Safety', '#d0473a']];
const dpct = (v) => v.toFixed(1) + '%';
const DEV = [
  {id: 'power_pc', sec: 'infra', short: 'Electricity per person', fmt: (v) => ifmt(v) + ' kWh'},
  {id: 'road_area', sec: 'infra', short: 'Roads per 100 sq km', fmt: (v) => ifmt(v) + ' km'},
  {id: 'income', sec: 'econ', short: 'Income per person', fmt: (v) => rupee(v)},
  {id: 'workers_lakh', sec: 'econ', short: 'Factory workers per lakh people', fmt: (v) => ifmt(v)},
  {id: 'mfg_share', sec: 'econ', short: 'Manufacturing share of the economy', fmt: dpct},
  {id: 'imr', sec: 'health', lower: true, short: 'Infant deaths per 1,000 births', fmt: (v) => ifmt(v)},
  {id: 'mmr', sec: 'health', lower: true, short: 'Mothers’ deaths per lakh births', fmt: (v) => ifmt(v)},
  {id: 'life_exp', sec: 'health', short: 'Life expectancy at birth', fmt: (v) => v.toFixed(1) + ' years'},
  {id: 'unemp_rural', sec: 'edu', lower: true, short: 'Unemployment, rural', fmt: (v) => (v / 10).toFixed(1) + '%'},
  {id: 'unemp_urban', sec: 'edu', lower: true, short: 'Unemployment, urban', fmt: (v) => (v / 10).toFixed(1) + '%'},
  {id: 'mpi_poor', sec: 'edu', lower: true, short: 'People in multidimensional poverty', fmt: dpct},
  {id: 'ger_sec', sec: 'edu', short: 'Secondary school enrolment', fmt: dpct},
  {id: 'gfd_gsdp', sec: 'fin', lower: true, upto: '2023-24', short: 'Fiscal deficit, % of GSDP', fmt: dpct},
  {id: 'debt_gsdp', sec: 'fin', lower: true, upto: '2023-24', short: 'Debt, % of GSDP', fmt: dpct},
  {id: 'capex_gsdp', sec: 'fin', upto: '2023-24', short: 'Spending on building assets, % of GSDP', fmt: dpct},
  {id: 'social_pc', sec: 'fin', upto: '2023-24', short: 'Social spending per person', fmt: (v) => rupee(v)},
  {id: 'crime_rate', sec: 'safe', lower: true, short: 'Crimes per lakh people', fmt: (v) => ifmt(v)},
  {id: 'crime_women', sec: 'safe', lower: true, short: 'Crimes against women per lakh women', fmt: (v) => ifmt(v, 1)},
  {id: 'crime_sc', sec: 'safe', lower: true, short: 'Crimes against SCs per lakh SC people', fmt: (v) => ifmt(v, 1)},
];
// a year label as a point in time: '2023-24' a financial year (its middle, October 2023), '2022' a calendar year, '2019-21' a span (its middle)
const dT = (y) => {
  const m = /^(\d{4})(?:-(\d{2}))?$/.exec(y || ''); if (!m) return null; const a = +m[1]; if (!m[2]) return a + 0.5;
  let b = Math.floor(a / 100) * 100 + +m[2]; if (b < a) b += 100; return b === a + 1 ? a + 0.75 : (a + b + 1) / 2;
};
const dSeries = (d, st) => {
  const s = d.id === 'income' ? epc().filter((r) => r.state === st).map((r) => [r.year, num(r.value)]) : iSeries(d.id, st);
  return s.filter((p) => p[1] !== null && Number.isFinite(p[1]) && dT(p[0]) !== null && (!d.upto || dT(p[0]) <= dT(d.upto))).sort((a, b) => dT(a[0]) - dT(b[0]));
};
// direction over about the last five years: yearly change, 'Improving' / 'Flat' / 'Worsening' (under 1% a year either way is Flat)
function dTrend(d, s, Y) {
  const pts = s.filter((p) => dT(p[0]) <= dT(Y)), last = pts[pts.length - 1];
  if (!last || last[0] !== Y) return null;
  const win = pts.filter((p) => dT(p[0]) >= dT(Y) - 5.01), first = win[0], span = dT(Y) - dT(first[0]);
  if (win.length < 2 || span < 2 || !(first[1] > 0) || !(last[1] > 0)) return null;
  const rate = 100 * (Math.pow(last[1] / first[1], 1 / span) - 1), good = d.lower ? -rate : rate;
  return {from: first[0], to: Y, rate, good, word: good > 1 ? 'Improving' : good < -1 ? 'Worsening' : 'Flat', pts: win};
}
// since the state's last assembly election: the last figure from before it against the latest one (under 2% either way is Flat)
function dSince(d, s, Y, gov) {
  if (!gov) return null;
  const te = gov.year + 0.3, pts = s.filter((p) => dT(p[0]) <= dT(Y)), last = pts[pts.length - 1];
  if (!last || last[0] !== Y) return null;
  const before = pts.filter((p) => dT(p[0]) <= te).pop();
  if (!before) return null;
  if (before === last || dT(last[0]) - te < 0.5) return {soon: true};
  const rel = before[1] ? (last[1] - before[1]) / Math.abs(before[1]) : 0, good = d.lower ? -rel : rel;
  return {from: before[0], to: last[0], a: before[1], b: last[1], rel, word: Math.abs(good) < 0.02 ? 'Flat' : good > 0 ? 'Better' : 'Worse'};
}
let DCACHE = null;
const DSUM = {};   // filled in by 11_build_site.py from data/state_summaries.json
function devScores() {
  const key = [ePrice, eyearNow(), erows().length].join('|');
  if (DCACHE && DCACHE.key === key) return DCACHE;
  const G = new Map(GOV.map((g) => [ename(g.state), g]));
  const states = [...new Set(DEV.flatMap((d) => d.id === 'income' ? epc().map((r) => r.state) : Object.keys(INFRA[d.id] || {})))].filter((s) => s !== 'India' && s !== 'Others');
  const M = DEV.map((d) => {
    const Y = d.id === 'income' ? eyearNow() : d.upto || latestYear(d.id), S = new Map();
    [...states, 'India'].forEach((st) => S.set(st, dSeries(d, st)));
    const val = (st) => { const p = (S.get(st) || []).find((q) => q[0] === Y); return p ? p[1] : null; };
    const vals = states.map((st) => [st, val(st)]).filter((x) => x[1] !== null).sort((a, b) => d.lower ? a[1] - b[1] : b[1] - a[1]);
    const n = vals.length, rank = new Map(), pct = new Map();
    vals.forEach(([st, v]) => { const j = vals.findIndex((x) => x[1] === v); rank.set(st, j + 1); pct.set(st, n > 1 ? 100 * (n - 1 - j) / (n - 1) : 50); });
    return {...d, Y, S, val, india: val('India'), n, rank, pct};
  });
  const R = states.map((st) => {
    const gov = G.get(st) || null, sec = {};
    DSEC.forEach(([k]) => { const ms = M.filter((m) => m.sec === k), have = ms.filter((m) => m.pct.has(st)); sec[k] = have.length && have.length * 2 >= ms.length ? d3.mean(have, (m) => m.pct.get(st)) : null; });
    const sv = Object.values(sec).filter((v) => v !== null);
    const items = M.map((m) => { const s = m.S.get(st) || [], v = m.val(st); return {m, v, pct: m.pct.has(st) ? m.pct.get(st) : null, rank: m.rank.get(st) || null, trend: v === null ? null : dTrend(m, s, m.Y), since: v === null ? null : dSince(m, s, m.Y, gov)}; });
    const sc = items.map((i) => i.since).filter((x) => x && !x.soon);
    return {state: st, gov, sec, overall: sv.length >= 4 ? d3.mean(sv) : null, nsec: sv.length, items,
      better: sc.filter((x) => x.word === 'Better').length, worse: sc.filter((x) => x.word === 'Worse').length, nsince: sc.length};
  });
  const rankBy = (f) => { const v = R.filter((r) => f(r) !== null).sort((a, b) => f(b) - f(a)); return new Map(v.map((r) => [r.state, v.findIndex((x) => f(x) === f(r)) + 1])); };
  const orank = rankBy((r) => r.overall), srank = Object.fromEntries(DSEC.map(([k]) => [k, rankBy((r) => r.sec[k])]));
  R.forEach((r) => { r.rank = orank.get(r.state) || null; r.srank = Object.fromEntries(DSEC.map(([k]) => [k, srank[k].get(r.state) || null])); });
  const avg = (f) => d3.groups(R.filter((r) => r.overall !== null && r.gov), f).map(([p, v]) => ({p, n: v.length, avg: d3.mean(v, (r) => r.overall), states: v.map((r) => r.state).sort(),
    sec: Object.fromEntries(DSEC.map(([k]) => [k, d3.mean(v, (r) => r.sec[k])]))})).sort((a, b) => b.n - a.n || b.avg - a.avg);
  DCACHE = {key, M, R, n: orank.size, byParty: avg((r) => r.gov.formed_party), byAlliance: avg((r) => r.gov.alliance || 'Neither')};
  return DCACHE;
}
// score colours: a word goes with every colour
const DBAND = [[66.5, '#2f9e8f', 'Strong'], [33.5, '#b07f00', 'Middling'], [-1, '#c8452f', 'Weak']];
const dband = (v) => DBAND.find(([t]) => v >= t);
const dcell = (v, sub) => {
  const s = document.createElement('span'); if (v === null || v === undefined || !Number.isFinite(v)) { s.className = 'ei-dna'; s.textContent = '—'; return s; }
  const [, c, w] = dband(v); s.className = 'ei-dheat'; s.style.background = c + '33'; s.style.boxShadow = `inset 0 -2px 0 ${c}99`; s.textContent = Math.round(v); s.title = `${w}: ${Math.round(v)} out of 100${sub ? ' · ' + sub : ''}`; return s;
};
const dTW = {Improving: ['▲', '#2f9e8f'], Worsening: ['▼', '#c8452f'], Flat: ['▶', '#8a97b0'], Better: ['▲', '#2f9e8f'], Worse: ['▼', '#c8452f']};
const dbadge = (word, text) => { const s = document.createElement('span'); s.className = 'ei-dbadge'; const [a, c] = dTW[word]; s.style.color = c; s.textContent = `${a} ${text || word}`; return s; };
const dgov = (g) => { const t = document.createElement('small'), dot = document.createElement('i'); dot.className = 'ei-gdot'; dot.style.background = GPC[g.formed_party] || GOTH; t.append(dot, `${epname(g.formed_party)}, elected ${g.year}`); return t; };
const dToCard = (st) => { epick(st); devShow('dev-card', true); };

// ---- the scorecard: every state's overall score and six section scores ----
let dSortBy = 'overall', dSortDir = -1, dShowAll = false;
const DCOLS = [['rank', '#'], ['state', 'State'], ['overall', 'Overall score'], ...DSEC.map(([k, t]) => [k, t]), ['since', 'Since its last election'], ['gov', 'Governed by']];
dash.draw('dscorehead', (tr) => {
  tr.replaceChildren(...DCOLS.map(([k, t]) => {
    const th = document.createElement('th'); th.setAttribute('aria-sort', dSortBy === k ? (dSortDir < 0 ? 'descending' : 'ascending') : 'none');
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-sortbtn'; b.title = 'Sort by this column';
    b.textContent = t + (dSortBy === k ? (dSortDir < 0 ? ' ↓' : ' ↑') : '');
    b.onclick = () => { if (dSortBy === k) dSortDir = -dSortDir; else { dSortBy = k; dSortDir = k === 'state' || k === 'rank' || k === 'gov' ? 1 : -1; } dash.draw('dscorehead'); dash.draw('dscore'); dash.draw('dscoresort'); };
    th.append(b); return th;
  }));
});
dash.draw('dscore', (tb) => {
  const {R, n} = devScores();
  const key = (r) => dSortBy === 'state' ? r.state : dSortBy === 'gov' ? (r.gov ? epname(r.gov.formed_party) : '~') : dSortBy === 'rank' ? r.rank : dSortBy === 'overall' ? r.overall
    : dSortBy === 'since' ? (r.nsince ? (r.better - r.worse) / r.nsince : null) : r.sec[dSortBy];
  const S = [...R].sort((a, b) => { const x = key(a), y = key(b); if (x === null || x === undefined) return 1; if (y === null || y === undefined) return -1;
    return typeof x === 'string' ? dSortDir * x.localeCompare(y) : dSortDir * (x - y) || a.state.localeCompare(b.state); });
  const F = S.filter((r) => dfOK(r.state)), show = dShowAll || dfOn() ? F : F.slice(0, 12).concat(F.slice(12).filter((r) => r.state === eState));
  tb.replaceChildren(...show.map((r) => {
    const tr = document.createElement('tr'); if (r.state === eState) tr.className = 'on';
    const c0 = tr.insertCell(); c0.className = 'ei-n'; c0.textContent = r.rank ? r.rank : '—';
    const c1 = tr.insertCell(), b = document.createElement('button'); b.type = 'button'; b.className = 'ei-erow'; b.textContent = r.state; b.title = 'Open its report card';
    b.setAttribute('aria-pressed', String(r.state === eState)); b.onclick = () => dToCard(r.state); c1.append(b);
    const ln = dLine(r); if (ln) c1.append(Object.assign(document.createElement('small'), {className: 'ei-dline', textContent: ln}));
    const c2 = tr.insertCell(); c2.className = 'ei-dov';
    if (r.overall === null) { c2.textContent = `Too few figures (${r.nsec} of 6 sections)`; c2.classList.add('ei-dna'); }
    else { const [, c, w] = dband(r.overall), v = document.createElement('b'), bar = document.createElement('i'), wd = document.createElement('small');
      v.textContent = Math.round(r.overall); bar.style.width = r.overall.toFixed(1) + '%'; bar.style.background = c + '99'; wd.textContent = `${w} · ${ord(r.rank)} of ${n}`; c2.append(v, wd, bar); }
    DSEC.forEach(([k, t]) => { const td = tr.insertCell(); td.className = 'ei-dsc'; td.append(dcell(r.sec[k], `${t}${r.srank[k] ? `, ${ord(r.srank[k])}` : ''}`)); });
    const c8 = tr.insertCell();
    if (r.nsince) { c8.append(dbadge('Better', `${r.better} better`), ' ', dbadge('Worse', `${r.worse} worse`)); const s = document.createElement('small'); s.textContent = `of ${r.nsince} measures with figures from both sides`; c8.append(s); }
    else c8.append(Object.assign(document.createElement('small'), {textContent: r.gov ? 'Too soon to tell' : 'No state assembly'}));
    const c9 = tr.insertCell(); if (r.gov) c9.append(dgov(r.gov)); else c9.textContent = '—';
    return tr;
  }));
});
dash.draw('dscoremore', (b) => {
  const {R} = devScores(); b.hidden = dfOn(); b.textContent = dShowAll ? 'Show the top 12 only' : `Show all ${R.length} states and union territories`; b.setAttribute('aria-expanded', String(dShowAll));
  b.onclick = () => { dShowAll = !dShowAll; dash.draw('dscore'); dash.draw('dscoremore'); };
});
dash.draw('dscorenote', (el) => {
  const {R, n, M} = devScores(), O = R.filter((r) => r.overall !== null).sort((a, b) => b.overall - a.overall);
  if (!O.length) { el.textContent = ''; return; }
  const best = (k) => R.filter((r) => r.sec[k] !== null).sort((a, b) => b.sec[k] - a.sec[k])[0];
  const imp = R.filter((r) => r.nsince >= 8).map((r) => ({...r, net: (r.better - r.worse) / r.nsince})).sort((a, b) => b.net - a.net);
  const ul = document.createElement('ul'); ul.className = 'ei-gnote';
  [`Highest overall: ${O.slice(0, 3).map((r) => `${r.state} (${Math.round(r.overall)})`).join(', ')}. Lowest: ${O.slice(-3).reverse().map((r) => `${r.state} (${Math.round(r.overall)})`).join(', ')}. ${n} states and UTs have enough figures to be scored, on ${M.length} measures.`,
    `Best in each section: ${DSEC.map(([k, t]) => `${t.toLowerCase()}, ${best(k).state}`).join('; ')}.`,
    imp.length ? `Most improved since their last election: ${imp.slice(0, 3).map((r) => `${r.state} (${r.better} of ${r.nsince} measures better)`).join(', ')}. Most slipped: ${imp.slice(-2).reverse().map((r) => `${r.state} (${r.worse} of ${r.nsince} worse)`).join(', ')}.` : '',
  ].filter(Boolean).forEach((t) => { const li = document.createElement('li'); li.textContent = t; ul.append(li); });
  el.replaceChildren(ul);
});

// ---- the scorecard told as stories: who leads, who trails, and what lies behind it ----
const DSN = Object.fromEntries(DSEC.map(([k, t]) => [k, t.toLowerCase()]));
const dList = (a) => a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1];
const dSecs = (r, f) => DSEC.filter(([k]) => r.sec[k] !== null && f(r.sec[k])).sort((a, b) => r.sec[b[0]] - r.sec[a[0]]).map(([k]) => DSN[k]);
const dItems = (r, sec) => r.items.filter((i) => i.pct !== null && (!sec || i.m.sec === sec));
const dFig = (i) => `${i.m.short}: ${i.m.fmt(i.v)}${i.m.india !== null && i.m.india !== undefined ? ` (India: ${i.m.fmt(i.m.india)})` : ''}`;
const dEnds = (r) => { const s = DSEC.filter(([k]) => r.sec[k] !== null).sort((a, b) => r.sec[b[0]] - r.sec[a[0]]); return s.length ? [s[0][0], s[s.length - 1][0]] : [null, null]; };
function dLine(r) {
  const [hi, lo] = dEnds(r); if (!hi) return '';
  const strong = dSecs(r, (v) => v >= 66.5), weak = dSecs(r, (v) => v < 33.5);
  if (strong.length >= 4) return `Strong almost everywhere; least so in ${DSN[lo]}`;
  if (weak.length >= 4) return `Behind in most areas; best in ${DSN[hi]}`;
  return `Best in ${DSN[hi]}; weakest in ${DSN[lo]}`;
}
const dSquares = (r) => { const w = document.createElement('span'); w.className = 'ei-dsq'; DSEC.forEach(([k, t]) => { const i = document.createElement('i'), v = r.sec[k];
  i.style.background = v === null ? 'repeating-linear-gradient(45deg, #b9ad99 0 3px, #e7ddcb 3px 6px)' : dband(v)[1]; i.title = `${t}: ${v === null ? 'not enough figures' : `${dband(v)[2].toLowerCase()} (${Math.round(v)})`}`; w.append(i); }); return w; };
const dPos = (st) => st + (/s$/.test(st) ? '’' : '’s');
const dChange = (r, word) => r.items.filter((i) => i.since && !i.since.soon && i.since.word === word).sort((a, b) => Math.abs(b.since.rel) - Math.abs(a.since.rel))[0];
dash.draw('dstory', (el) => {
  const {R, n, M} = devScores(), pool = R.filter((r) => r.overall !== null && dfOK(r.state)).sort((a, b) => b.overall - a.overall);
  el.replaceChildren();
  if (!pool.length) { el.textContent = 'None of the states you picked has enough figures to be scored.'; return; }
  const secN = (k) => R.filter((r) => r.sec[k] !== null).length;
  const inc = M.find((m) => m.id === 'income'), incI = (r) => r.items.find((i) => i.m.id === 'income');
  const top = pool[0], bot = pool[pool.length - 1], used = new Set([top.state, bot.state]);
  const lead = document.createElement('p'); lead.className = 'ei-dstorylead';
  lead.textContent = pool.length === 1 ? `${top.state} is ${ord(top.rank)} of ${n} states and union territories, scored on ${M.length} official measures in six areas.`
    : `${dfOn() ? `Among the ${pool.length} states and UTs you picked` : `Across ${n} states and union territories`}, ${top.state} comes out on top and ${bot.state} has the most ground to make up. Here is what lies behind the scores.`;
  el.append(lead);
  if (pool.length < 2) return;
  const cards = [];
  const card = (kicker, colour, r, head, body) => cards.push({kicker, colour, r, head, body});
  // leader
  { const strong = dSecs(top, (v) => v >= 66.5), best = dItems(top).sort((a, b) => b.pct - a.pct)[0], next = pool.slice(1, 3).map((r) => r.state);
    card('Top of the table', '#2f9e8f', top, `${top.state} leads${dfOn() ? ' this group' : ' the country'}`,
      [strong.length ? `Strong in ${dList(strong)}.` : `No single area stands out; it is steady across the board.`, best ? `Stand-out figure: ${dFig(best)}.` : '', next.length ? `${dList(next)} follow${next.length > 1 ? '' : 's'}.` : ''].join(' ')); }
  // the one furthest behind, with a bright spot
  { const weak = dSecs(bot, (v) => v < 33.5), worst = dItems(bot).sort((a, b) => a.pct - b.pct)[0], [hi] = dEnds(bot);
    card('Most ground to make up', '#c8452f', bot, `${bot.state} trails, but not everywhere`,
      [weak.length ? `Behind in ${dList(weak)}.` : '', worst ? `Widest gap: ${dFig(worst)}.` : '', hi ? `A bright spot: ${DSN[hi]}, where it is ${ord(bot.srank[hi])} of ${secN(hi)}.` : ''].join(' ')); }
  // rich but behind somewhere
  { const rich = pool.filter((r) => incI(r) && incI(r).rank && incI(r).rank <= Math.ceil(inc.n / 3) && !used.has(r.state)).map((r) => { const lo = dEnds(r)[1]; return {r, lo, gap: incI(r).pct - r.sec[lo]}; })
      .sort((a, b) => b.gap - a.gap)[0];
    if (rich && rich.gap > 40) { used.add(rich.r.state); const w = dItems(rich.r, rich.lo).sort((a, b) => a.pct - b.pct)[0];
      card('Money isn’t everything', '#3a86d6', rich.r, `${rich.r.state} is rich, yet ${rich.r.srank[rich.lo] === secN(rich.lo) ? 'last' : ord(rich.r.srank[rich.lo])} of ${secN(rich.lo)} on ${DSN[rich.lo]}`,
        `Income per person is ${ord(incI(rich.r).rank)} highest of ${inc.n}: ${inc.fmt(incI(rich.r).v)}. ${w ? `But ${w.m.short.toLowerCase()} is ${w.m.fmt(w.v)}${w.m.india !== null ? `, against ${w.m.fmt(w.m.india)} for India` : ''}.` : ''}`); } }
  // more with less
  { const lean = pool.filter((r) => incI(r) && incI(r).rank > inc.n / 2 && r.rank && !used.has(r.state)).map((r) => ({r, lift: incI(r).rank / inc.n - r.rank / n})).sort((a, b) => b.lift - a.lift)[0];
    if (lean && lean.lift > 0.15) { used.add(lean.r.state); const strong = dSecs(lean.r, (v) => v >= 50).filter((t) => t !== DSN.econ);
      card('More with less', '#9b70e6', lean.r, `${lean.r.state} does more with less`,
        `Its income per person is only ${ord(incI(lean.r).rank)} of ${inc.n}, yet it is ${ord(lean.r.rank)} of ${n} overall${strong.length ? `, carried by ${dList(strong.slice(0, 3))}` : ''}.`); } }
  // since the last election: climbing and slipping
  const minN = dfOn() ? 5 : 8, imp = pool.filter((r) => r.nsince >= minN).map((r) => ({r, net: (r.better - r.worse) / r.nsince})).sort((a, b) => b.net - a.net);
  if (imp.length >= 2) {
    const up = imp[0].r, dn = imp[imp.length - 1].r, ex = (r, w) => { const i = dChange(r, w); return i ? `${i.m.short} went from ${i.m.fmt(i.since.a)} to ${i.m.fmt(i.since.b)} (${i.since.from} to ${i.since.to}).` : ''; };
    if (imp[0].net > 0) card('Climbing', '#2f9e8f', up, `${up.state} has improved most since its ${up.gov.year} election`, `Better on ${up.better} of ${up.nsince} measures, worse on ${up.worse}. ${ex(up, 'Better')}`);
    if (imp[imp.length - 1].net < 0) card('Slipping', '#d97a2c', dn, `${dn.state} has slipped most since its ${dn.gov.year} election`, `Worse on ${dn.worse} of ${dn.nsince} measures, better on ${dn.better}. ${ex(dn, 'Worse')}`);
  }
  // plain paragraphs, like a short newspaper piece: a bold first sentence, then the detail
  const g = document.createElement('div'); g.className = 'ei-dstories';
  cards.forEach((c) => {
    const p = document.createElement('p'); p.className = 'ei-dstory';
    const h = document.createElement('b'); h.textContent = c.head + '. ';
    const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-dmore'; b.textContent = 'Report card'; b.title = `Open ${dPos(c.r.state)} report card`; b.onclick = () => dToCard(c.r.state);
    p.append(h, c.body.replace(/\s+/g, ' ').trim() + ' ', b); g.append(p);
  });
  el.append(g);
  const how = document.createElement('p'); how.className = 'ei-note';
  how.textContent = 'Ranks are always out of every state and UT with figures, even when you filter.';
  el.append(how);
});

// ---- averages by ruling party and by alliance ----
dash.draw('dparty', (el) => {
  const {byParty, byAlliance} = devScores(); el.replaceChildren();
  const block = (title, rows, label) => {
    const w = document.createElement('div'); w.className = 'ei-dpblock';
    const h = document.createElement('h4'); h.className = 'ei-igrp'; h.textContent = title; w.append(h);
    const t = document.createElement('table'); t.className = 'ei-table ei-dptable';
    const hr = t.createTHead().insertRow(); [label, 'States', 'Average overall', ...DSEC.map(([, x]) => x)].forEach((x) => { const th = document.createElement('th'); th.textContent = x; hr.append(th); });
    const tb = t.createTBody();
    rows.forEach((r) => {
      const tr = tb.insertRow(), c1 = tr.insertCell(), dot = document.createElement('i'); dot.className = 'ei-gdot'; dot.style.background = GPC[r.p] || GOTH;
      c1.append(dot, r.p.length > 12 ? r.p : epname(r.p));
      const c2 = tr.insertCell(); c2.textContent = r.n; c2.title = r.states.join(', '); c2.className = 'ei-n';
      const s = document.createElement('small'); s.textContent = r.states.join(', '); c1.append(s);
      const c3 = tr.insertCell(); c3.append(dcell(r.avg));
      DSEC.forEach(([k]) => { const td = tr.insertCell(); td.className = 'ei-dsc'; td.append(dcell(Number.isFinite(r.sec[k]) ? r.sec[k] : null)); });
    });
    const sc = document.createElement('div'); sc.className = 'ei-scroll'; sc.append(t); w.append(sc); el.append(w);
  };
  const big = byParty.filter((r) => r.n >= 2), rest = byParty.filter((r) => r.n < 2);
  const restRow = rest.length ? [{p: 'Other parties, one state each', n: d3.sum(rest, (r) => r.n), avg: d3.sum(rest, (r) => r.avg * r.n) / d3.sum(rest, (r) => r.n), states: rest.map((r) => `${r.states[0]} (${epname(r.p)})`),
    sec: Object.fromEntries(DSEC.map(([k]) => [k, d3.mean(rest.filter((r) => Number.isFinite(r.sec[k])), (r) => r.sec[k])]))}] : [];
  block('By the party that formed the state government', [...big, ...restRow], 'Party');
  block('By alliance', byAlliance, 'Alliance');
});

// ---- the state report card ----
dash.draw('dcardpick', (sel) => {
  estateNow(); const {R} = devScores(), st = R.map((r) => r.state).sort();
  sel.replaceChildren(...st.map((x) => new Option(x))); sel.value = st.includes(eState) ? eState : st[0]; sel.onchange = () => epick(sel.value);
});
function dspark(pts, w = 84, h = 24) {
  const svg = d3.create('svg').attr('width', w).attr('height', h).attr('class', 'ei-dspark').attr('aria-hidden', 'true');
  if (!pts || pts.length < 2) return svg.node();
  const x = d3.scaleLinear(d3.extent(pts, (p) => dT(p[0])), [3, w - 3]), y = d3.scaleLinear(d3.extent(pts, (p) => p[1]), [h - 4, 4]);
  if (y.domain()[0] === y.domain()[1]) y.domain([y.domain()[0] - 1, y.domain()[1] + 1]);
  svg.append('path').attr('d', d3.line((p) => x(dT(p[0])), (p) => y(p[1]))(pts)).attr('fill', 'none').attr('stroke', '#a7b8bd').attr('stroke-width', 1.5);
  const l = pts[pts.length - 1]; svg.append('circle').attr('cx', x(dT(l[0]))).attr('cy', y(l[1])).attr('r', 2.5).attr('fill', '#221d17');
  return svg.node();
}
dash.draw('dcard', (el) => {
  estateNow(); const {R, n} = devScores(), r = R.find((x) => x.state === eState) || R[0]; el.replaceChildren(); if (!r) return;
  const mk = (tag, cls, txt) => { const x = document.createElement(tag); if (cls) x.className = cls; if (txt !== undefined) x.textContent = txt; return x; };
  const su = DSUM[r.state], rnd = (v) => v === null ? null : Math.round(v);
  if (su && su.o === rnd(r.overall) && su.k === (r.overall === null ? null : r.rank) && su.b === (r.nsince ? r.better : null) && su.w === (r.nsince ? r.worse : null)) {
    const box = mk('div', 'ei-dsum'); box.append(mk('p', '', su.t), mk('small', '', 'Written by AI from the figures below.')); el.append(box);
  }
  const tiles = mk('div', 'ei-dtiles');
  const tile = (lab, big, sub, color) => { const t = mk('div', 'ei-dtile'); t.append(mk('span', 'ei-dtl', lab)); const b = mk('b', '', big); if (color) b.style.color = color; t.append(b); if (sub) t.append(mk('small', '', sub)); tiles.append(t); };
  const secs = DSEC.filter(([k]) => r.sec[k] !== null).sort((a, b) => r.sec[b[0]] - r.sec[a[0]]);
  tile('Overall score', r.overall === null ? '—' : `${Math.round(r.overall)} / 100`, r.overall === null ? `Too few figures (${r.nsec} of 6 sections)` : `${dband(r.overall)[2]} · ${ord(r.rank)} of ${n}`, r.overall === null ? null : dband(r.overall)[1]);
  if (secs.length) {
    const [a, z] = [secs[0], secs[secs.length - 1]];
    tile('Strongest section', a[1], `${Math.round(r.sec[a[0]])} / 100 · ${ord(r.srank[a[0]])} in India`);
    tile('Weakest section', z[1], `${Math.round(r.sec[z[0]])} / 100 · ${ord(r.srank[z[0]])} in India`);
  }
  tile('Since its last election', r.nsince ? `${r.better} better, ${r.worse} worse` : '—', r.nsince ? `of ${r.nsince} measures with figures from before and after ${r.gov.year}` : r.gov ? `Too soon to tell: elected ${r.gov.year}` : 'No state assembly');
  el.append(tiles);
  if (r.gov) { const p = mk('p', 'ei-note'); p.append('Governed by ', dgov(r.gov)); el.append(p); }
  const sb = mk('div', 'ei-dsecbars');
  DSEC.forEach(([k, t]) => {
    const row = mk('div', 'ei-dsecbar'), v = r.sec[k];
    row.append(mk('span', '', t));
    const track = mk('div', 'ei-dtrack'), fill = mk('i'); if (v !== null) { fill.style.width = Math.max(1, v).toFixed(1) + '%'; fill.style.background = dband(v)[1]; } track.append(fill);
    row.append(track, mk('b', '', v === null ? 'No score' : `${Math.round(v)} · ${dband(v)[2]} · ${ord(r.srank[k])} in India`));
    sb.append(row);
  });
  el.append(sb);
  const have = r.items.filter((i) => i.pct !== null).sort((a, b) => b.pct - a.pct);
  const sw = mk('div', 'ei-dsw');
  [['Strengths', have.slice(0, 3)], ['Needs work', have.slice(-3).reverse()]].forEach(([t, list]) => {
    const box = mk('div', 'ei-dswbox'); box.append(mk('h4', 'ei-igrp', t));
    list.forEach((i) => { const p = mk('p'); p.append(mk('b', '', i.m.short + ': '), `${i.m.fmt(i.v)}, ${ord(i.rank)} of ${i.m.n}`, mk('small', '', `India ${i.m.india === null ? '—' : i.m.fmt(i.m.india)}`)); box.append(p); });
    sw.append(box);
  });
  el.append(sw);
  const t = mk('table', 'ei-table ei-dcardtable'), hr = t.createTHead().insertRow();
  ['Measure', r.state, 'India', 'Place among the states', 'Last 5 years', `Since the ${r.gov ? r.gov.year + ' ' : ''}election`].forEach((x) => hr.append(mk('th', '', x)));
  const tb = t.createTBody();
  DSEC.forEach(([k, title]) => {
    const g = tb.insertRow(), gc = g.insertCell(); gc.colSpan = 6; gc.className = 'ei-dgrp'; gc.textContent = title + (r.sec[k] !== null ? ` · score ${Math.round(r.sec[k])} of 100` : '');
    r.items.filter((i) => i.m.sec === k).forEach((i) => {
      const tr = tb.insertRow(), m = i.m;
      const a = tr.insertCell(); a.append(m.short, mk('small', '', `${m.Y}${m.lower ? ' · lower is better' : ''}`));
      const b = tr.insertCell(); b.className = 'ei-n'; b.textContent = i.v === null ? '—' : m.fmt(i.v);
      const c = tr.insertCell(); c.className = 'ei-n ei-dmuted'; c.textContent = m.india === null ? '—' : m.fmt(m.india);
      const d = tr.insertCell(); if (i.rank) d.append(dcell(i.pct, 'position among the states, 100 = first'), ' ', mk('small', '', `${ord(i.rank)} of ${m.n}`)); else d.textContent = '—';
      const e = tr.insertCell(); e.className = 'ei-dtrend';
      if (i.trend) e.append(dspark(i.trend.pts), dbadge(i.trend.word), mk('small', '', `${i.trend.rate >= 0 ? 'up' : 'down'} ${Math.abs(i.trend.rate).toFixed(1)}% a year, ${i.trend.from} to ${i.trend.to}`));
      else e.append(mk('small', 'ei-dmuted', i.v === null ? '' : 'Not enough years'));
      const f = tr.insertCell();
      if (!i.since) f.append(mk('small', 'ei-dmuted', i.v === null || !r.gov ? '' : 'No figure from before it'));
      else if (i.since.soon) f.append(mk('small', 'ei-dmuted', 'Too soon to tell'));
      else f.append(dbadge(i.since.word), mk('small', '', `${m.fmt(i.since.a)} (${i.since.from}) → ${m.fmt(i.since.b)} (${i.since.to})`));
    });
  });
  const wrap = mk('div', 'ei-scroll'); wrap.append(t); el.append(wrap);
});

// ---- any two measures against each other, one dot per state, coloured by the party that formed its government ----
const dOpts = () => { const {M} = devScores(); return [{id: 'overall', short: 'Overall score', g: 'Scores'}, ...DSEC.map(([k, t]) => ({id: 's_' + k, short: `${t} score`, g: 'Scores'})), ...M.map((m) => ({id: m.id, short: m.short, g: DSEC.find(([k]) => k === m.sec)[1]}))]; };
let dX = 'income', dY = 'imr';
const dGet = (id) => {
  const {M, R} = devScores(), by = new Map(R.map((r) => [r.state, r]));
  if (id === 'overall') return {short: 'Overall score', fmt: (v) => Math.round(v) + '', get: (st) => by.get(st)?.overall ?? null};
  if (id.startsWith('s_')) { const k = id.slice(2); return {short: DSEC.find(([x]) => x === k)[1] + ' score', fmt: (v) => Math.round(v) + '', get: (st) => by.get(st)?.sec[k] ?? null}; }
  const m = M.find((x) => x.id === id); return {short: m.short, fmt: m.fmt, lower: m.lower, Y: m.Y, india: m.india, get: (st) => m.val(st)};
};
const dPick = (which) => (sel) => {
  const O = dOpts(); sel.replaceChildren(...d3.groups(O, (o) => o.g).map(([g, v]) => { const og = document.createElement('optgroup'); og.label = g; og.append(...v.map((o) => new Option(o.short, o.id))); return og; }));
  sel.value = which === 'x' ? dX : dY; sel.onchange = () => { if (which === 'x') dX = sel.value; else dY = sel.value; dash.draw('dscat'); dash.draw('dscatnote'); };
};
dash.draw('dscatx', dPick('x'));
dash.draw('dscaty', dPick('y'));
const dPairs = () => { const {R} = devScores(), X = dGet(dX), Y = dGet(dY); return {X, Y, D: R.map((r) => ({state: r.state, gov: r.gov, x: X.get(r.state), y: Y.get(r.state)})).filter((d) => d.x !== null && d.y !== null && dfOK(d.state))}; };
dash.draw('dscatnote', (el) => {
  const {X, Y, D} = dPairs(); if (D.length < 5) { el.textContent = dfOn() ? `Only ${D.length} states match the filters and have both figures: too few to judge a link.` : 'Too few states have both figures.'; return; }
  const mx = d3.mean(D, (d) => d.x), my = d3.mean(D, (d) => d.y);
  const r = d3.sum(D, (d) => (d.x - mx) * (d.y - my)) / Math.sqrt(d3.sum(D, (d) => (d.x - mx) ** 2) * d3.sum(D, (d) => (d.y - my) ** 2));
  const s = Math.abs(r) < 0.2 ? 'no clear link' : Math.abs(r) < 0.45 ? 'a weak link' : Math.abs(r) < 0.7 ? 'a clear link' : 'a strong link';
  el.textContent = `${D.length} states. There is ${s} between the two` + (Math.abs(r) >= 0.2 ? `: states higher on “${X.short.toLowerCase()}” tend to be ${r > 0 ? 'higher' : 'lower'} on “${Y.short.toLowerCase()}”` : '') + ` (correlation ${r.toFixed(2)}, on a scale from −1 to 1). A link does not show that one causes the other.`;
});
dash.draw('dscat', (el) => {
  el.replaceChildren(); estateNow();
  const {X, Y, D} = dPairs(), tip = tipFor(el); if (!D.length) { el.textContent = 'No states have both figures.'; return; }
  const W = el.clientWidth || 640, H = Math.round(Math.min(460, Math.max(300, W * 0.6))), L = 64, Rm = 16, T = 22, B = 40;
  const pad = (e) => { const s = (e[1] - e[0]) * 0.06 || 1; return [e[0] - s, e[1] + s]; };
  const x = d3.scaleLinear(pad(d3.extent(D, (d) => d.x)), [L, W - Rm]).nice(), y = d3.scaleLinear(pad(d3.extent(D, (d) => d.y)), [H - B, T]).nice();
  const svg = d3.select(el).insert('svg', '.ei-tip').attr('height', H).attr('viewBox', `0 0 ${W} ${H}`).attr('role', 'group').attr('aria-label', `${X.short} against ${Y.short}, one dot per state. The same figures are in the state report cards.`);
  svg.append('g').selectAll('line').data(y.ticks(5)).join('line').attr('class', 'ei-egrid').attr('x1', L).attr('x2', W - Rm).attr('y1', (d) => y(d)).attr('y2', (d) => y(d));
  const tf = (f) => (v) => f(v).replace(/ (kWh|km|years)$/, '');
  const ax = svg.append('g').attr('class', 'ei-eaxis').attr('transform', `translate(0,${H - B})`).call(d3.axisBottom(x).ticks(W < 520 ? 3 : 6).tickFormat(tf(X.fmt)).tickSizeOuter(0)); ax.select('.domain').remove();
  const ay = svg.append('g').attr('class', 'ei-eaxis').attr('transform', `translate(${L},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(tf(Y.fmt)).tickSize(0)); ay.select('.domain').remove();
  svg.append('text').attr('class', 'ei-eaxlab').attr('x', W - Rm).attr('y', H - 4).attr('text-anchor', 'end').text(`${X.short}${X.lower ? ' (lower is better)' : ''} →`);
  svg.append('text').attr('class', 'ei-eaxlab').attr('x', 4).attr('y', 12).text(`${Y.short}${Y.lower ? ' (lower is better)' : ''} ↑`);
  if (X.india !== undefined && X.india !== null) { svg.append('line').attr('class', 'ei-eindia').attr('x1', x(X.india)).attr('x2', x(X.india)).attr('y1', T).attr('y2', H - B); svg.append('text').attr('class', 'ei-eindialab').attr('x', x(X.india) + 4).attr('y', T + 10).text('India'); }
  if (Y.india !== undefined && Y.india !== null) { svg.append('line').attr('class', 'ei-eindia').attr('x1', L).attr('x2', W - Rm).attr('y1', y(Y.india)).attr('y2', y(Y.india)); svg.append('text').attr('class', 'ei-eindialab').attr('x', W - Rm).attr('y', y(Y.india) - 4).attr('text-anchor', 'end').text('India'); }
  const say = (d) => `${d.state}\n${X.short}: ${X.fmt(d.x)}\n${Y.short}: ${Y.fmt(d.y)}\n${d.gov ? `Government formed by ${epname(d.gov.formed_party)} (${d.gov.year})` : 'No state assembly'}\nClick for its report card`;
  const g = svg.append('g').selectAll('g').data([...D].sort((a, b) => (a.state === eState) - (b.state === eState))).join('g').style('cursor', 'pointer').attr('transform', (d) => `translate(${x(d.x)},${y(d.y)})`);
  g.append('circle').attr('r', (d) => d.state === eState ? 8 : 6).attr('class', (d) => 'ei-edot' + (d.state === eState ? ' on' : ''))
    .style('fill', (d) => d.gov ? GPC[d.gov.formed_party] || GOTH : 'transparent').style('stroke', (d) => d.gov ? null : GOTH).style('stroke-width', (d) => d.gov ? null : 1.5);
  g.append('circle').attr('r', 14).style('fill', 'transparent').on('pointermove', (ev, d) => tip.show(ev, say(d))).on('pointerleave', () => tip.hide()).on('click', (ev, d) => { tip.hide(); dToCard(d.state); });
  // names: the chosen state, and the states at each end of both axes
  const ends = new Set([eState, ...[d3.least(D, (d) => d.x), d3.greatest(D, (d) => d.x), d3.least(D, (d) => d.y), d3.greatest(D, (d) => d.y)].map((d) => d && d.state)]);
  svg.append('g').attr('class', 'ei-dlab').selectAll('text').data(D.filter((d) => ends.has(d.state))).join('text')
    .attr('x', (d) => x(d.x) + (x(d.x) > W - 140 ? -11 : 11)).attr('y', (d) => y(d.y) + 4).attr('text-anchor', (d) => x(d.x) > W - 140 ? 'end' : 'start').attr('class', (d) => d.state === eState ? 'on' : null).text((d) => eshort(d.state));
});
dash.draw('dscatkey', (el) => {
  const items = [[GPC.BJP, 'BJP'], [GPC.INC, 'INC'], [GOTH, 'Other parties'], ['ring', 'No state assembly']];
  el.replaceChildren(...items.map(([c, l]) => { const s = document.createElement('span'), i = document.createElement('i'); i.style.borderRadius = '50%'; if (c === 'ring') { i.style.background = 'transparent'; i.style.border = `1.5px solid ${GOTH}`; } else i.style.background = c; s.append(i, l); return s; }));
});

// ---- the map on the States and Development pages: the scores and every measure become choices ----
window.EI_DEV = () => {
  let S; try { S = devScores(); } catch (e) { return []; }
  const by = new Map(S.R.map((r) => [r.state, r]));
  const sc = (v) => Math.round(v) + ' / 100';
  return [
    {id: 'dev_overall', group: 'Development scores', label: 'Overall development score', short: 'Overall development score', color: '#3f9e78', fmt: sc, get: (st) => by.get(st)?.overall ?? null,
      about: 'This site’s own index: the average of the six section scores. A section score is the state’s average position among the states on that section’s measures, from 0 (last) to 100 (first).'},
    ...DSEC.map(([k, t, c]) => ({id: 'dev_s_' + k, group: 'Development scores', label: `${t} score`, short: `${t} score`, color: c, fmt: sc, get: (st) => by.get(st)?.sec[k] ?? null})),
    ...S.M.filter((m) => m.id !== 'income').map((m) => ({id: 'dev_' + m.id, group: 'Development: ' + DSEC.find(([k]) => k === m.sec)[1].toLowerCase(), label: `${m.short}, ${m.Y}`, short: m.short, lower: m.lower,
      color: DSEC.find(([k]) => k === m.sec)[2], fmt: m.fmt, get: (st) => m.val(st), ref: m.india, refLabel: 'India'})),
  ];
};

// ---- the Development page as a set of topics: a grid of picture tiles, and one topic open at a time ----
// To use a real photo on a tile, set img to its path inside docs/ (for example 'img/dev-health.jpg'); empty shows the placeholder.
const DICON = {
  score: 'M4 6h16M4 12h11M4 18h6', card: 'M7 3h10a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM9 8h6M9 12h6M9 16h3',
  scat: 'M4 4v16h16M8 15h0M12 11h0M16 8h0M11 16h0M17 13h0', map: 'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15',
  party: 'M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM3 20a6 6 0 0 1 12 0M16 5a3 3 0 0 1 0 6M21 20a6 6 0 0 0-4-5.6',
  power: 'M13 2L4 14h7l-1 8 9-12h-7z', factory: 'M3 21V10l6 4v-4l6 4V5h6v16zM3 21h18M18 9v0',
  health: 'M12 20s-8-5-8-10.5A4.5 4.5 0 0 1 12 7a4.5 4.5 0 0 1 8 2.5C20 15 12 20 12 20zM7 12h3l1.5-2 2 4 1.5-2h2',
  school: 'M2 9l10-5 10 5-10 5zM6 11v5c3 2.5 9 2.5 12 0v-5M22 9v6', budget: 'M6 4h12M6 9h12M8 4c7 0 7 10 0 10h-2l9 7',
  safety: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4',
  local: 'M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6',
};
const DTOPICS = [
  {g: 'Make sense of it', id: 'dev-score', t: 'Scorecard', d: 'Every state ranked overall and in six sections', icon: 'score', c: '#2f9e7d', img: ''},
  {g: 'Make sense of it', id: 'dev-card', t: 'State report card', d: 'One state: strengths, weak spots, trends, change since its election', icon: 'card', c: '#3a86d6', img: ''},
  {g: 'Make sense of it', id: 'dev-scat', t: 'Compare two measures', d: 'Pick any two figures and see how the states line up', icon: 'scat', c: '#7d62d9', img: ''},
  {g: 'Make sense of it', id: 'dev-map', t: 'Colour the map', d: 'Any score or measure on the map of India', icon: 'map', c: '#2d8fa8', img: ''},
  {g: 'Make sense of it', id: 'dev-party', t: 'By ruling party', d: 'Average scores of the states each party and alliance governs', icon: 'party', c: '#b0698f', img: ''},
  {g: 'The figures', id: 'dev-infra', t: 'Electricity and roads', d: 'Power per person, shortages, road density', icon: 'power', c: '#c99a2e', img: ''},
  {g: 'The figures', id: 'dev-industry', t: 'Factories and manufacturing', d: 'Factories, factory jobs, manufacturing’s share', icon: 'factory', c: '#3a86d6', img: ''},
  {g: 'The figures', id: 'dev-health', t: 'Health', d: 'Infant and maternal deaths, life expectancy', icon: 'health', c: '#33a862', img: ''},
  {g: 'The figures', id: 'dev-jobs', t: 'Jobs, poverty and school', d: 'Unemployment, poverty, school enrolment', icon: 'school', c: '#9b70e6', img: ''},
  {g: 'The figures', id: 'dev-budget', t: 'State budgets', d: 'Borrowing, debt, building and social spending', icon: 'budget', c: '#d97a2c', img: ''},
  {g: 'The figures', id: 'dev-crime', t: 'Crime', d: 'All crimes, crimes against women and Scheduled Castes', icon: 'safety', c: '#d9534f', img: ''},
  {g: 'The figures', id: 'dev-local', t: 'Gram Panchayats and Municipal Corporations', d: 'Who pays for village councils and city governments', icon: 'local', c: '#7a8f3c', img: ''},
];
let devTopic = '';
function devShow(id, scroll) {
  const page = document.getElementById('dev'); if (!page) return;
  const T = DTOPICS.find((x) => x.id === id); devTopic = T ? id : '';
  page.querySelectorAll(':scope > section.ei-card').forEach((s) => { s.hidden = s.id !== devTopic; });
  document.getElementById('dev-home').hidden = !!devTopic;
  const bar = document.getElementById('dev-bar'); bar.hidden = !devTopic;
  const fb = document.getElementById('dev-filter'); if (fb) fb.hidden = !DFTOPICS.has(devTopic); if (window.EI_DFSYNC) window.EI_DFSYNC();
  page.querySelector('.ei-hero').hidden = !!devTopic;
  if (T) {
    bar.querySelector('h2').textContent = T.t;
    const i = DTOPICS.indexOf(T), nx = DTOPICS[(i + 1) % DTOPICS.length], pv = DTOPICS[(i - 1 + DTOPICS.length) % DTOPICS.length];
    const [bp, bn] = bar.querySelectorAll('.ei-devstep');
    bp.textContent = '‹ ' + pv.t; bp.onclick = () => devShow(pv.id, true);
    bn.textContent = nx.t + ' ›'; bn.onclick = () => devShow(nx.id, true);
    if (id === 'dev-map') { if (!eInd.startsWith('dev_')) { eInd = 'dev_overall'; dash.draw('eindpick'); } dash.draw('eindmap'); }   // drawn while hidden they have no width
    if (id === 'dev-scat') dash.draw('dscat');
    if (id === 'dev-local') LDRAW.forEach((k) => dash.draw(k));
  }
  if (scroll) document.querySelectorAll('#title').forEach((h) => h.scrollIntoView({block: 'start'}));
  if (T) bar.querySelector('.ei-devback').focus({preventScroll: true});
}
(function devTiles() {
  const home = document.getElementById('dev-home'); if (!home) return;
  const svg = (p) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${p}"/></svg>`;
  d3.groups(DTOPICS, (x) => x.g).forEach(([g, v]) => {
    const h = document.createElement('h3'); h.className = 'ei-devgh'; h.textContent = g; home.append(h);
    const grid = document.createElement('div'); grid.className = 'ei-devgrid'; home.append(grid);
    v.forEach((x) => {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'ei-devtile';
      const pic = document.createElement('div'); pic.className = 'ei-devpic';
      if (x.img) { pic.style.backgroundImage = `url("${x.img}")`; pic.classList.add('photo'); }
      else { pic.style.background = `radial-gradient(circle at 78% 22%, ${x.c}cc 0, transparent 55%), linear-gradient(135deg, ${x.c} 0%, #fbf6ec 92%)`; pic.innerHTML = svg(DICON[x.icon]); }
      const t = document.createElement('b'); t.textContent = x.t;
      const d = document.createElement('span'); d.textContent = x.d;
      b.append(pic, t, d); b.onclick = () => devShow(x.id, true); grid.append(b);
    });
  });
  document.querySelector('#dev-bar .ei-devback').onclick = () => { const was = devTopic; devShow('', false); const t = [...home.querySelectorAll('.ei-devtile')][DTOPICS.findIndex((x) => x.id === was)]; if (t) t.focus(); };
  devShow('', false);
})();

// ---- cartoon figures on the topic tiles ----
// Politician figures are made up and generic: no real person, no caps, turbans or beards that point to anyone, and no party
// colours or symbols (clothes are greys, browns and muted tones). Four are drawn at random on every visit, two men and two women.
// Sensitive topics (health, budgets, crime, ruling party) get only a cartoon object, never a person.
const TPICK = (a) => a[Math.floor(Math.random() * a.length)];
const TSHUF = (a) => { const b = [...a]; for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
const TSKIN = ['#f1c38e', '#e3ad78', '#cf9461', '#b07444', '#8d5a33'];
const THAIR = ['#211812', '#33261c', '#4a3a2c', '#7a7266', '#bdbdbd'];
const TJACK = ['#5c6470', '#7d6e5d', '#4a525e', '#8b8378', '#6d5f69'];
const TKURTA = ['#f3efe6', '#e9e4d8', '#dfe3e8'];
const TSAREE = ['#7d5a6b', '#6a6f86', '#8a7258', '#5f6b73', '#866a7a'];
const tdark = (c, k = 0.25) => d3.color(c).darker(k * 4).formatHex();
// what a figure holds up in its raised hand, so it fits the topic; the top of it is where the pointer clicks
const THELD = {
  bolt: '<path d="M106 22l-11 15h7l-4 12 12-16h-7l4-11z" fill="#ffd23c" stroke="#24190f" stroke-width="1.2" stroke-linejoin="round"/>',
  clip: '<rect x="91" y="24" width="22" height="28" rx="2.5" fill="#f4efe2" stroke="#24190f" stroke-width="1.4"/><rect x="97" y="21" width="10" height="6" rx="2" fill="#9aa5b8" stroke="#24190f" stroke-width="1"/><path d="M95 33l2.5 2.5 4.5-4.5M95 42l2.5 2.5 4.5-4.5" stroke="#2f9e7d" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M104 33h6M104 42h6" stroke="#9aa5b8" stroke-width="2"/>',
  report: '<rect x="91" y="22" width="22" height="30" rx="2" fill="#fff" stroke="#24190f" stroke-width="1.4"/><path d="M95 46v-6M100 46v-11M105 46v-8M110 46v-14" stroke="#3a86d6" stroke-width="3"/><path d="M95 27h12" stroke="#9aa5b8" stroke-width="2"/>',
  lens: '<path d="M101 45l-3 9" stroke="#5b4636" stroke-width="4.5" stroke-linecap="round"/><circle cx="104" cy="33" r="10.5" fill="#d8ecff" fill-opacity=".55" stroke="#24190f" stroke-width="2.6"/><path d="M99 29a6 6 0 0 1 5-3" stroke="#fff" stroke-width="2" fill="none" stroke-linecap="round"/>',
  pin: '<path d="M102 20c-6 0-10.5 4.5-10.5 10.2 0 7.3 10.5 17.8 10.5 17.8s10.5-10.5 10.5-17.8C112.5 24.5 108 20 102 20z" fill="#d0473a" stroke="#24190f" stroke-width="1.5"/><circle cx="102" cy="30.5" r="3.8" fill="#fff"/>',
  wrench: '<g transform="rotate(18 103 40)"><rect x="100" y="30" width="6.5" height="24" rx="3" fill="#b9c2cc" stroke="#24190f" stroke-width="1.1"/><circle cx="103.2" cy="28" r="7" fill="#b9c2cc" stroke="#24190f" stroke-width="1.1"/><circle cx="103.2" cy="25.5" r="3" fill="#1b2740"/></g>',
  book: '<rect x="89" y="28" width="26" height="19" rx="2" fill="#f2efe8" stroke="#24190f" stroke-width="1.3"/><path d="M102 28v19" stroke="#24190f" stroke-width="1.3"/><path d="M92 33h7M92 37h7M105 33h7M105 37h7" stroke="#9aa5b8" stroke-width="1.4"/>',
};
function toonPerson(o) {
  const ink = '#24190f', s = [];
  // hair behind the head
  if (o.hair === 'bun') s.push(`<circle cx="60" cy="40" r="23" fill="${o.hc}"/><circle cx="60" cy="16" r="8.5" fill="${o.hc}"/>`);
  if (o.hair === 'long') s.push(`<path d="M35 48C33 24 46 17 60 17s27 7 25 31l3 26-11-4-1-26H44l-1 26-11 4z" fill="${o.hc}"/>`);
  // body: saree, or kurta with an optional sleeveless jacket, or a work shirt
  const body = 'M26 122C28 94 40 79 60 79s32 15 34 43z';
  if (o.saree) s.push(`<path d="${body}" fill="${o.saree}"/><path d="M40 82l40 40H66L36 88z" fill="${tdark(o.saree)}"/><path d="M41 85l38 37" stroke="#e8d9b0" stroke-width="2" opacity=".7"/>`);
  else {
    s.push(`<path d="${body}" fill="${o.top}"/>`);
    if (o.jacket) s.push(`<path d="M28 122C29 97 38 84 53 80l3 42z" fill="${o.jacket}"/><path d="M92 122C91 97 82 84 67 80l-3 42z" fill="${o.jacket}"/>`);
    if (o.strap) s.push(`<path d="M47 82l-6 40" stroke="${o.strap}" stroke-width="5"/><path d="M73 82l6 40" stroke="${o.strap}" stroke-width="5"/>`);
  }
  s.push(`<rect x="54" y="62" width="12" height="19" rx="4" fill="${o.skin}"/>`);
  // the waving arm
  const sleeve = o.saree ? tdark(o.saree, 0.1) : o.top;
  s.push(`<g class="ei-wave"><path d="M86 92Q97 79 101 60" stroke="${sleeve}" stroke-width="11" stroke-linecap="round" fill="none"/><circle cx="101.5" cy="55" r="6.5" fill="${o.skin}"/>${THELD[o.held] || ''}</g>`);
  // head
  s.push(`<circle cx="40" cy="46" r="4.5" fill="${o.skin}"/><circle cx="80" cy="46" r="4.5" fill="${o.skin}"/><circle cx="60" cy="44" r="20" fill="${o.skin}"/>`);
  if (o.hair === 'short') s.push(`<path d="M40 43c0-16 9-23 20-23 12 0 20 7 20 23-4-8-10-11-20-11s-16 3-20 11z" fill="${o.hc}"/>`);
  if (o.hair === 'side') s.push(`<path d="M40 47c0-10 2-15 6-17v11zM80 47c0-10-2-15-6-17v11z" fill="${o.hc}"/>`);
  if (o.hair === 'bun' || o.hair === 'long') s.push(`<path d="M40 43c2-14 11-20 20-20s18 6 20 20c-6-9-13-12-20-12S46 34 40 43z" fill="${o.hc}"/>`);
  if (o.hat) s.push(`<path d="M38 37c0-17 44-17 44 0z" fill="${o.hat}"/><rect x="34" y="34" width="52" height="5.5" rx="2.5" fill="${tdark(o.hat, 0.15)}"/>`);
  s.push(`<circle cx="52.5" cy="45" r="2.3" fill="${ink}"/><circle cx="67.5" cy="45" r="2.3" fill="${ink}"/>`);
  s.push(`<path d="M49 39.5q3.5-2 7 0M64 39.5q3.5-2 7 0" stroke="${ink}" stroke-width="1.4" fill="none" stroke-linecap="round"/>`);
  if (o.glasses) s.push(`<g stroke="${ink}" stroke-width="1.5" fill="none"><rect x="45.5" y="40" width="13" height="10" rx="3"/><rect x="61.5" y="40" width="13" height="10" rx="3"/><path d="M58.5 44h3"/></g>`);
  if (o.dot) s.push(`<circle cx="60" cy="36" r="1.6" fill="#8b2b3a"/>`);
  if (o.stache) s.push(`<path d="M50 53q5-3.5 10 0q5-3.5 10 0q-5 3.5-10 1.3q-5 2.2-10-1.3z" fill="${o.hc === '#bdbdbd' ? '#a5a5a5' : o.hc}"/>`);
  s.push(`<path d="M53 ${o.stache ? 57 : 55}q7 6 14 0" stroke="${ink}" stroke-width="1.8" fill="none" stroke-linecap="round"/>`);
  return s.join('');
}
function toonPolitician(female, held) {
  const skin = TPICK(TSKIN), hc = TPICK(THAIR);
  if (female) return toonPerson({skin, hc, hair: TPICK(['bun', 'long']), saree: TPICK(TSAREE), glasses: Math.random() < 0.4, dot: Math.random() < 0.5, held});
  return toonPerson({skin, hc, hair: TPICK(['short', 'short', 'side']), top: TPICK(TKURTA), jacket: TPICK(TJACK), glasses: Math.random() < 0.45, stache: Math.random() < 0.45, held});
}
// cartoon objects for the sensitive topics: no people
const TOBJ = {
  health: '<g class="ei-bob"><path d="M60 104S26 84 26 58c0-11 9-19 19-19 7 0 12 4 15 9 3-5 8-9 15-9 10 0 19 8 19 19 0 26-34 46-34 46z" fill="#ef6f6c" stroke="#24190f" stroke-width="2"/><path d="M36 64h12l5-8 7 16 5-8h19" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>',
  budget: '<g class="ei-bob">' + [0, 1, 2, 3, 4].map((i) => `<ellipse cx="44" cy="${108 - i * 9}" rx="20" ry="6" fill="#e6b93f" stroke="#24190f" stroke-width="1.6"/><path d="M24 ${108 - i * 9}v-4M64 ${108 - i * 9}v-4" stroke="#24190f" stroke-width="1.6"/>`).join('') + '<circle cx="82" cy="72" r="20" fill="#f2c94c" stroke="#24190f" stroke-width="2"/><path d="M74 63h16M74 69h16M77 63c8 0 8 12 0 12l10 9" stroke="#24190f" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>',
  safety: '<g class="ei-bob"><path d="M60 18l34 13v26c0 24-15 39-34 46-19-7-34-22-34-46V31z" fill="#5b7bb5" stroke="#24190f" stroke-width="2.2"/><path d="M60 26l26 10v21c0 19-11 31-26 37-15-6-26-18-26-37V36z" fill="#86a3d6"/><path d="M60 44l5 10 11 1.5-8 7.5 2 11-10-5.5-10 5.5 2-11-8-7.5 11-1.5z" fill="#ffd23c" stroke="#24190f" stroke-width="1.3" stroke-linejoin="round"/></g>',
  ballot: '<g class="ei-drop"><rect x="50" y="14" width="22" height="30" rx="2" fill="#fff" stroke="#24190f" stroke-width="1.6"/><path d="M55 22h12M55 28h12M55 34h8" stroke="#9aa5b8" stroke-width="2"/></g><rect x="28" y="50" width="66" height="56" rx="6" fill="#d9dee8" stroke="#24190f" stroke-width="2.2"/><rect x="28" y="50" width="66" height="12" rx="6" fill="#b9c1d1" stroke="#24190f" stroke-width="2.2"/><rect x="46" y="54" width="30" height="4" rx="2" fill="#24190f"/><path d="M50 82l8 8 16-16" stroke="#6a2bb0" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>',
};
(function devToons() {
  const tiles = [...document.querySelectorAll('#dev-home .ei-devtile')]; if (!tiles.length) return;
  const sexes = TSHUF([true, true, false, false]);
  const worker = {
    power: () => toonPerson({skin: TPICK(TSKIN), hc: TPICK(THAIR.slice(0, 3)), hair: 'short', top: '#7f8c99', hat: '#f2c230', held: 'bolt', stache: Math.random() < 0.4}),
    factory: () => toonPerson({skin: TPICK(TSKIN), hc: TPICK(THAIR.slice(0, 3)), hair: 'short', top: '#56708a', hat: '#eef1f5', held: 'wrench', stache: Math.random() < 0.3}),
    school: () => { const f = Math.random() < 0.5; return toonPerson({skin: TPICK(TSKIN), hc: TPICK(THAIR.slice(0, 2)), hair: f ? 'long' : 'short', top: TPICK(['#e8eef6', '#f2ece0']), strap: '#5b6b85', held: 'book', dot: f && Math.random() < 0.3}); },
  };
  const OBJ = {health: 'health', budget: 'budget', safety: 'safety', party: 'ballot'};
  // over a tile the figure is the pointer: it holds something that fits the topic, and the top of that is the click point.
  // A new figure is drawn every time the pointer comes onto a tile (mouse and pen only; touch screens have no hover)
  const PHELD = {score: 'clip', card: 'report', scat: 'lens', map: 'pin'};
  const HOT = {health: [60, 40], budget: [82, 52], safety: [60, 18], ballot: [61, 52]};
  const figure = (T) => {
    if (OBJ[T.icon]) return {svg: TOBJ[OBJ[T.icon]], hot: HOT[OBJ[T.icon]]};
    if (worker[T.icon]) return {svg: worker[T.icon](), hot: [103, 22]};
    return {svg: toonPolitician(Math.random() < 0.5, PHELD[T.icon]), hot: [103, 22]};
  };
  if (!matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  document.body.classList.add('ei-toonon');
  const box = document.createElement('div'); box.className = 'ei-curtoon'; box.setAttribute('aria-hidden', 'true'); box.hidden = true; document.body.append(box);
  const W = 72, H = 73; let hot = [0, 0];
  const move = (ev) => { box.style.transform = `translate(${ev.clientX - hot[0] * W / 120}px, ${ev.clientY - hot[1] * H / 122}px)`; };
  tiles.forEach((tile, i) => {
    const T = DTOPICS[i]; if (!T) return;
    tile.addEventListener('pointerenter', (ev) => {
      const f = figure(T); hot = f.hot;
      box.innerHTML = `<svg viewBox="0 0 120 122"><g class="ei-sway" style="transform-origin:${f.hot[0]}px ${f.hot[1]}px">${f.svg}</g></svg>`;
      move(ev); box.hidden = false;
    });
    tile.addEventListener('pointermove', move);
    tile.addEventListener('pointerleave', () => { box.hidden = true; });
  });
})();

// ---- the filter bar under the topic title, kept across topics ----
(function devFilter() {
  const bar = document.getElementById('dev-filter'); if (!bar) return;
  const mk = (tag, props) => Object.assign(document.createElement(tag), props || {});
  const q = mk('input', {type: 'search', className: 'dash-select ei-dfq', placeholder: 'Find a state', value: DF.q}); q.setAttribute('aria-label', 'Find a state');
  const zone = mk('select', {className: 'dash-select'}); zone.setAttribute('aria-label', 'Region');
  zone.append(new Option('All regions', ''), ...Object.keys(DZONE).map((z) => new Option(z, z)));
  const ally = mk('select', {className: 'dash-select'}); ally.setAttribute('aria-label', 'Governed by');
  ally.append(new Option('Any government', ''), ...['NDA', 'Congress-led bloc', 'Neither', 'No state assembly'].map((a) => new Option(a === 'Neither' ? 'Neither alliance' : a, a)));
  const seg = mk('div', {className: 'ei-seg'}); seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', 'States or union territories');
  const segb = [['', 'All'], ['state', 'States'], ['ut', 'Union territories']].map(([v, t]) => { const b = mk('button', {type: 'button', textContent: t}); b.dataset.v = v; seg.append(b); return b; });
  const clear = mk('button', {type: 'button', className: 'ei-btn', textContent: 'Clear filters'});
  const count = mk('span', {className: 'ei-dfcount'}); count.setAttribute('aria-live', 'polite');
  const lab = (t, el) => { const l = mk('label'); l.append(t + ' ', el); return l; };
  bar.append(q, lab('Region', zone), seg, lab('Governed by', ally), clear, count);
  const all = () => { try { return devScores().R.map((r) => r.state); } catch (e) { return []; } };
  const sync = () => {
    q.value = DF.q; zone.value = DF.zone; ally.value = DF.ally;
    segb.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === DF.type)));
    clear.hidden = !dfOn();
    const A = all(), n = A.filter(dfOK).length; count.textContent = dfOn() ? `${n} of ${A.length} states and UTs` : `All ${A.length} states and UTs`;
  };
  const apply = () => { sync(); DFDRAW.forEach((k) => dash.draw(k)); };
  q.addEventListener('input', () => { DF.q = q.value.trim(); apply(); });
  zone.onchange = () => { DF.zone = zone.value; apply(); };
  ally.onchange = () => { DF.ally = ally.value; apply(); };
  segb.forEach((b) => { b.onclick = () => { DF.type = b.dataset.v; apply(); }; });
  clear.onclick = () => { DF = {q: '', zone: '', type: '', ally: ''}; apply(); q.focus(); };
  window.EI_DFSYNC = sync; sync();
  // stick just under the top bar, whose height changes when the page tabs wrap onto more lines
  const mast = document.querySelector(".ei-mast");
  if (mast && window.ResizeObserver) new ResizeObserver(() => document.documentElement.style.setProperty("--ei-masth", (mast.offsetHeight + 8) + "px")).observe(mast);
})();
// ---- sort choice on the scorecard, kept in step with its column headings ----
dash.draw('dscoresort', (sel) => {
  if (!sel.options.length) {
    sel.append(...[['overall', 'Overall score'], ...DSEC.map(([k, t]) => [k, t + ' score']), ['since', 'Most improved since its election'], ['state', 'Name, A to Z']].map(([v, t]) => new Option(t, v)));
    sel.onchange = () => { dSortBy = sel.value; dSortDir = sel.value === 'state' ? 1 : -1; dash.draw('dscorehead'); dash.draw('dscore'); dash.draw('dscoresort'); };
  }
  sel.value = [...sel.options].some((o) => o.value === dSortBy) ? dSortBy : 'overall';
  const dir = document.getElementById('dscoredir');
  if (dir) { dir.textContent = dSortDir < 0 ? '↓ Highest first' : '↑ Lowest first'; if (dSortBy === 'state') dir.textContent = dSortDir > 0 ? '↓ A to Z' : '↑ Z to A';
    dir.onclick = () => { dSortDir = -dSortDir; dash.draw('dscorehead'); dash.draw('dscore'); dash.draw('dscoresort'); }; }
});

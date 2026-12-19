// Prints, as JSON, each state's Development report-card figures, computed by the built site's own code (dashboard/site.html), so text written from them matches the page.
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..'), R = path.join(ROOT, 'dashboard');
function csv(t) { const out = []; let row = [], f = '', q = false; for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i+1] === '"') { f += '"'; i++; } else q = false; } else f += c; } else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n') { row.push(f.replace(/\r$/, '')); out.push(row); row = []; f = ''; } else f += c; }
  const h = out.shift(); return out.map(r => Object.fromEntries(h.map((k, i) => [k, r[i] === '' || r[i] === undefined ? null : (isNaN(+r[i]) ? r[i] : +r[i])]))); }
const D = {}; for (const f of fs.readdirSync(R).filter(f => f.endsWith('.csv'))) D[f.slice(0, -4)] = csv(fs.readFileSync(path.join(R, f), 'utf8'));
D.shapes = JSON.parse(fs.readFileSync(path.join(R, 'map.json'), 'utf8'));
let params = {}; const calcs = {}, draws = {};
const val = n => D[n] || (calcs[n] ? calcs[n].fn(...calcs[n].inputs.map(val)) : []);
const dash = { params: () => params, calc: (n, c) => { calcs[n] = c; }, draw: (n, f) => { draws[n] = f; }, data: n => ({ status: 'ok', data: val(n) }), colors: ['#000'], setLink() {}, setParams() {} };
const mean = (a, f) => { const v = a.map((x, i) => f ? f(x, i) : x).filter(x => x !== null && x !== undefined && !isNaN(x)); return v.length ? v.reduce((s, x) => s + +x, 0) / v.length : undefined; };
const groups = (a, f) => { const m = new Map(); a.forEach(x => { const k = f(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); }); return [...m]; };
const d3 = new Proxy(require(path.join(__dirname, 'd3shim.js')), {
  get: (t, k) => k in t ? t[k] : (() => { const s = () => s; return new Proxy(s, { get: () => s }); })() });
const el = () => new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : el(), apply: () => el(), set: () => true });
const document = new Proxy({ querySelectorAll: () => [], querySelector: () => null, getElementById: () => null, createElement: el, addEventListener() {}, documentElement: el(), body: el() }, { get: (t, k) => k in t ? t[k] : el() });
const location = { hash: '', search: '' }, window = new Proxy({ addEventListener() {}, matchMedia: () => ({ matches: false, addEventListener() {} }), innerWidth: 1200 }, { get: (t, k) => k in t ? t[k] : el() });
const html = fs.readFileSync(path.join(R, 'site.html'), 'utf8');
const js = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]).sort((a, b) => b.length - a.length)[0];
const api = {}; Object.assign(globalThis, { history: {}, requestAnimationFrame: () => 0, matchMedia: window.matchMedia, getComputedStyle: () => el(), fetch: () => new Promise(() => {}), ResizeObserver: function () { return el(); }, IntersectionObserver: function () { return el(); }, MutationObserver: function () { return el(); } });
new Function('dash', 'd3', 'document', 'location', 'window', 'localStorage', 'setTimeout', 'clearTimeout', '__api',
  js + '\n;__api.devScores = devScores; __api.DSEC = DSEC; __api.ord = ord; __api.dband = dband;')(dash, d3, document, location, window, { getItem: () => null, setItem() {} }, () => 0, () => {}, api);
const S = api.devScores(), secName = Object.fromEntries(api.DSEC);
const out = S.R.map(r => ({
  state: r.state,
  governed_by: r.gov ? { party: r.gov.formed_party, alliance: r.gov.alliance || null, elected: r.gov.year } : null,
  overall_score: r.overall === null ? null : Math.round(r.overall), overall_band: r.overall === null ? null : api.dband(r.overall)[2], overall_rank: r.rank, of_states: S.n,
  sections: api.DSEC.filter(([k]) => r.sec[k] !== null).map(([k, t]) => ({ section: t, score: Math.round(r.sec[k]), rank: r.srank[k] })),
  measures: r.items.filter(i => i.v !== null).map(i => ({ measure: i.m.short, section: secName[i.m.sec], year: String(i.m.Y), value: i.m.fmt(i.v), india: i.m.india === null ? null : i.m.fmt(i.m.india),
    rank: i.rank, of: i.m.n, lower_is_better: !!i.m.lower, since_election: i.since && !i.since.soon ? i.since.word : null })),
  since_election: r.nsince ? { better: r.better, worse: r.worse, measures: r.nsince } : null,
}));
process.stdout.write(JSON.stringify(out));

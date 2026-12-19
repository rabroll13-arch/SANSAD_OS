const num = (a, f) => a.map((x, i) => f ? f(x, i, a) : x).filter(x => x != null && !isNaN(x = +x)).map(Number);
const grp = (a, red, ...ks) => { if (!ks.length) return red(a); const m = new Map(); a.forEach(x => { const k = ks[0](x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); }); for (const [k, v] of m) m.set(k, grp(v, red, ...ks.slice(1))); return m; };
const toArr = (m) => m instanceof Map ? [...m].map(([k, v]) => [k, toArr(v)]) : m;
const real = {
  sum: (a, f) => num(a, f).reduce((s, x) => s + x, 0),
  mean: (a, f) => { const v = num(a, f); return v.length ? v.reduce((s, x) => s + x, 0) / v.length : undefined; },
  max: (a, f) => { const v = num(a, f); return v.length ? Math.max(...v) : undefined; },
  min: (a, f) => { const v = num(a, f); return v.length ? Math.min(...v) : undefined; },
  extent: (a, f) => { const v = num(a, f); return v.length ? [Math.min(...v), Math.max(...v)] : [undefined, undefined]; },
  group: (a, ...ks) => grp(a, (x) => x, ...ks), groups: (a, ...ks) => toArr(grp(a, (x) => x, ...ks)),
  rollup: (a, r, ...ks) => grp(a, r, ...ks), rollups: (a, r, ...ks) => toArr(grp(a, r, ...ks)),
  ascending: (a, b) => a == null || b == null ? NaN : a < b ? -1 : a > b ? 1 : a >= b ? 0 : NaN,
  greatest: (a, f) => { let b; for (const x of a) if (b === undefined || (f.length > 1 ? f(x, b) > 0 : f(x) > f(b))) b = x; return b; },
  least: (a, f) => { let b; for (const x of a) if (b === undefined || (f.length > 1 ? f(x, b) < 0 : f(x) < f(b))) b = x; return b; },
  quantileSorted: (v, p, f) => { v = num(v, f); if (!v.length) return; const i = (v.length - 1) * p, l = Math.floor(i); return v[l] + (v[Math.min(l + 1, v.length - 1)] - v[l]) * (i - l); },
  format: () => (x) => Number(x).toLocaleString('en-US', { maximumFractionDigits: 20 }),
};
real.quantile = (a, p, f) => real.quantileSorted(num(a, f).sort((x, y) => x - y), p);
module.exports = real;

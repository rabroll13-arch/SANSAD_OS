const fs = require('fs'), path = require('path'), R = path.join(__dirname, '..', 'dashboard');
function csv(t) { const out = []; let row = [], f = '', q = false; for (let i = 0; i < t.length; i++) { const c = t[i]; if (q) { if (c === '"') { if (t[i+1] === '"') { f += '"'; i++; } else q = false; } else f += c; } else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; } else if (c === '\n') { row.push(f.replace(/\r$/, '')); out.push(row); row = []; f = ''; } else f += c; }
  const h = out.shift(); return out.map(r => Object.fromEntries(h.map((k, i) => [k, r[i] === '' ? null : r[i]]))); }
const D = {}; for (const n of ['seats','candidates','elections','parties','booths','boothseats','people']) D[n] = csv(fs.readFileSync(path.join(R, n + '.csv'), 'utf8'));
let params = {}; const calcs = {}, draws = {};
const val = n => D[n] || calcs[n].fn(...calcs[n].inputs.map(val));
const dash = { params: () => params, calc: (n, c) => { calcs[n] = c; }, draw: (n, f) => { draws[n] = f; }, data: n => ({ status: 'ok', data: val(n) }), colors: ['#000'] };
const location = { hash: '' }, window = { addEventListener(){} }; D.shapes = JSON.parse(fs.readFileSync(path.join(R,'map.json'),'utf8')); dash.setLink = () => {}; const d3 = { format: () => String }, document = { querySelectorAll: () => [] };
new Function('dash', 'd3', 'document', 'location', 'window', fs.readFileSync(path.join(R, 'site.html'), 'utf8').match(/<script>([\s\S]*)<\/script>/)[1])(dash, d3, document, location, window);
const html = fs.readFileSync(path.join(R, 'site.html'), 'utf8');
console.log('drawings without code:', [...new Set([...html.matchAll(/data-draw="(\w+)"/g)].map(m => m[1]))].filter(n => !draws[n]));
for (const e of D.elections.map(x => x.election)) for (const st of ['', ...(e === 'LS2024' ? new Set(D.seats.filter(s => s.election === e).map(s => s.state)) : [])]) {
  params = { election: e, state: st, seat: '' }; const k = val('kpi')[0]; const n = Object.keys(calcs).filter(c => c !== 'across').map(c => val(c));
  const seats = val('parties_view').reduce((a, r) => a + r.seats, 0), bad = Object.entries(k).filter(([a, v]) => typeof v === 'number' ? !Number.isFinite(v) : v === null);
  if (bad.length || seats !== k.seats || !val('seatcands').length) console.log('PROBLEM', e, st, bad, seats, k.seats);
  if (!st && (e === 'LS2024' || e === 'AE2026-TamilNadu')) console.log(JSON.stringify(k), JSON.stringify(val('partybars').slice(0, 3)), JSON.stringify(val('marginbins').map(b => b.seats)));
}
console.log(JSON.stringify(val('across').map(a => [a.election, +a.men.toFixed(1), +a.women.toFixed(1), +a.cand.toFixed(1), +a.won.toFixed(1)])));
for (const n of ['mapseat','pstats','bstats']) console.log(n, JSON.stringify(val(n))); console.log(val('boothview').length);

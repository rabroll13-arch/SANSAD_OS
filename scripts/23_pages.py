"""Builds docs/, a standalone copy of the dashboard for GitHub Pages (Settings > Pages > branch main, folder /docs).
The dashboard page (dashboard/site.html, from 11_build_site.py) expects a small runtime that hands it the data and
redraws when a filter changes. This file supplies that runtime and copies the data files next to the page.
Rerun after 11_build_site.py or after any data file in dashboard/ changes."""
import shutil
from pathlib import Path

R = Path(__file__).resolve().parent.parent
SRC, OUT = R / 'dashboard', R / 'docs'
DATA = ['seats', 'candidates', 'elections', 'parties', 'booths', 'boothseats', 'people', 'members', 'divisions', 'votes', 'benches', 'state_economy']

OUT.mkdir(exist_ok=True)
for n in DATA:
    shutil.copyfile(SRC / f'{n}.csv', OUT / f'{n}.csv')
shutil.copyfile(SRC / 'map.json', OUT / 'map.json')
for f in ('families.html', 'families.json'):   # the Families page, loaded only when its tab is opened (30_families.py)
    if (SRC / f).exists():
        shutil.copyfile(SRC / f, OUT / f)
(OUT / '.nojekyll').write_text('')        # serve the files as they are, without GitHub's Jekyll step

h = (SRC / 'site.html').read_text(encoding='utf8')
i = h.rindex('<script>')

head = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Indian elections and Parliament: results, candidates and recorded votes</title>
<meta name="description" content="Election results from the Election Commission of India, candidates' declarations, Delhi 2025 booth results, and how members of the Lok Sabha and Rajya Sabha voted in recorded divisions.">
<script src="https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js" crossorigin="anonymous"></script>
<style>
:root{--font-anthropic-sans:system-ui,-apple-system,"Segoe UI",sans-serif;--font-anthropic-serif:Georgia,"Times New Roman",serif;
--cds-font-size-caption:12px;--cds-font-size-body:14px;--cds-font-size-heading:17px;--cds-font-size-title:26px;
--cds-gap-xs:4px;--cds-gap-sm:8px;--cds-gap-md:12px;--cds-gap-lg:16px;--cds-gap-xl:24px;--cds-pad-lg:16px;--cds-radius:8px;
--cds-font-weight-medium:500;--cds-ease-out:cubic-bezier(.2,.8,.2,1)}
[hidden]{display:none!important}
/* the dashboard fills the whole window: the top bar and the quote ribbon run edge to edge, the content uses the full width */
html{color-scheme:light;background:#fbf6ec}
body{margin:0;min-height:100vh;font-family:var(--font-anthropic-sans);color:#221d17;-webkit-text-size-adjust:100%;
background:#fbf6ec}
#dash-root{width:100%;box-sizing:border-box}
#dash-root .ei{background:transparent;padding-top:8px}
#dash-root svg{max-width:100%}
#ei-loading{padding:48px 16px;text-align:center;font-size:15px;color:#5f574c}
</style>
</head>
<body>
<div id="ei-loading">Loading the data…</div>
<div id="dash-root">'''

runtime = '''</div>
<script>
// Stand-in for the dashboard runtime: filters live in `params`, derived tables are computed on demand,
// and every drawing is rerun when a filter changes. The page number lives in the address (#map, #results ...).
(() => {
  const DEF = {election: 'LS2024', state: '', seat: '', mapseat: '', boothseat: '50'};
  const params = window.params = {...DEF}, D = {}, C = {}, DR = {};
  const dash = window.dash = {
    params: () => params,
    setParams(p) { Object.assign(params, p); redraw(); },
    resetParams() { Object.assign(params, DEF); redraw(); },
    calc(n, c) { C[n] = c; },
    draw(n, f) { if (f) DR[n] = f; else run(n); },
    data(n) {
      if (D[n]) return {status: 'ok', data: D[n]};
      if (!C[n]) return {status: 'error', data: null};
      try { return {status: 'ok', data: C[n].fn(...C[n].inputs.map((x) => dash.data(x).data))}; }
      catch (e) { console.error(n, e); return {status: 'error', data: null}; }
    },
    colors: ['#1c6dd0'],
    setLink(p) { if (p && location.hash !== '#' + p) history.replaceState(null, '', '#' + p); }
  };
  function run(n) { document.querySelectorAll('[data-draw="' + n + '"]').forEach((e) => { if (!e.closest('[hidden]')) { try { DR[n](e); } catch (x) { console.error(n, x); } } }); }
  function redraw() { Object.keys(DR).forEach(run); }
  const csv = async (n) => { const r = await fetch(n + '.csv'); if (!r.ok) throw new Error(n + '.csv ' + r.status);
    return d3.csvParse(await r.text(), (row) => { for (const k in row) if (row[k] === '') row[k] = null; return row; }); };
  (async () => {
    try {
      const got = await Promise.all(DATA.map(csv));
      DATA.forEach((n, k) => { D[n] = got[k]; });
      D.shapes = await (await fetch('map.json')).json();
    } catch (e) {
      document.getElementById('ei-loading').textContent = 'The data could not be loaded. Please reload the page.';
      console.error(e); return;
    }
    document.getElementById('ei-loading').remove();
    const s = document.createElement('script');
    s.textContent = '(()=>{' + document.getElementById('app').textContent + '})()';
    document.body.append(s);
    redraw();
    // buttons change state inside the page's own code: redraw just after each click
    document.addEventListener('click', (ev) => { if (ev.target.closest('button')) setTimeout(redraw, 20); });
    const open = () => { const p = location.hash.slice(1), b = p && document.querySelector('[data-go="' + p + '"]'); if (b) b.click(); };
    window.addEventListener('hashchange', open); open();
    window.addEventListener('resize', (() => { let t; return () => { clearTimeout(t); t = setTimeout(redraw, 200); }; })());
  })();
})();
</script>
</body>
</html>
'''.replace('DATA.map', '%s.map').replace('DATA.forEach', '%s.forEach') % (repr(DATA), repr(DATA))

page = head + h[:i] + '<script type="text/plain" id="app">' + h[i + 8:] + runtime
(OUT / 'index.html').write_text(page, encoding='utf8')
print('docs/ written:', len(page) // 1024, 'KB page,', len(DATA) + 1, 'data files')

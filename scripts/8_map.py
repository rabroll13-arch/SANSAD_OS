"""Simplify the 2024 Lok Sabha boundaries (shijithpk/2024_maps_supplement, Unlicense) and join to result ids.
Vertices are snapped to a shared grid before thinning so neighbouring seats stay aligned."""
import json, re, sys, difflib
import pandas as pd
sys.stdout.reconfigure(encoding='utf8')
j = json.load(open('map/india_ls_seats_543.geojson', encoding='utf8'))
c = pd.read_csv('data/constituencies.csv'); c = c[c.election_id == 'LS2024']
nk = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', str(s)).lower().replace('&', 'and'))
alias = {'delhi': 'nctofdelhi', 'orissa': 'odisha', 'andamanandnicobar': 'andamanandnicobarislands'}
byname = {}
for r in c.itertuples():
    byname.setdefault(nk(r.state), []).append((r.no, r.constituency, f"LS2024-{r.state.replace(' ', '')}-{r.no}"))
print(sorted(set(p['properties']['state_ut_name'] for p in j['features'])))
def thin(ring, tol):
    # Douglas-Peucker, iterative
    if len(ring) < 5: return ring
    keep = [False] * len(ring); keep[0] = keep[-1] = True
    far = max(range(len(ring)), key=lambda i: (ring[i][0]-ring[0][0])**2 + (ring[i][1]-ring[0][1])**2); keep[far] = True
    st = [(0, far), (far, len(ring) - 1)]
    while st:
        a, b = st.pop()
        if b - a < 2: continue
        (x1, y1), (x2, y2) = ring[a], ring[b]; dx, dy = x2 - x1, y2 - y1; L = (dx*dx + dy*dy) ** 0.5
        m, mi = -1, None
        for i in range(a + 1, b):
            x, y = ring[i]
            d = abs(dy*(x-x1) - dx*(y-y1)) / L if L else ((x-x1)**2 + (y-y1)**2) ** 0.5
            if d > m: m, mi = d, i
        if m > tol: keep[mi] = True; st += [(a, mi), (mi, b)]
    return [p for p, k in zip(ring, keep) if k]
def area(r): return abs(sum(r[i][0]*r[i-1][1] - r[i-1][0]*r[i][1] for i in range(len(r)))) / 2
out, used, bad = [], set(), []
for f in j['features']:
    p = f['properties']; s = nk(p['state_ut_name']); s = alias.get(s, s)
    cand = byname.get(s)
    if not cand:
        g = difflib.get_close_matches(s, list(byname), 1, 0.6); cand = byname[g[0]] if g else []
        print('state fuzzy', p['state_ut_name'], g)
    n = nk(p['ls_seat_name'])
    best = max(cand, key=lambda t: difflib.SequenceMatcher(None, n, nk(t[1])).ratio())
    r = difflib.SequenceMatcher(None, n, nk(best[1])).ratio()
    codehit = next((t for t in cand if str(t[0]) == str(p['ls_seat_code'])), None)
    if r < 0.75 and codehit: bad.append((p['state_ut_name'], p['ls_seat_name'], p['ls_seat_code'], 'name->', best[1], round(r, 2), 'code->', codehit[1])); best = codehit
    elif codehit and codehit[2] != best[2]: bad.append((p['state_ut_name'], p['ls_seat_name'], p['ls_seat_code'], 'name->', best[1], round(r, 2), 'code says', codehit[1]))
    if best[2] in used: bad.append(('DUP', p['ls_seat_name'], best[2]))
    used.add(best[2])
    g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
    rings = []
    for poly in polys:
        for ring in poly[:1]:
            q = thin([(round(x, 3), round(y, 3)) for x, y, *_ in ring], 0.008)
            rings.append(q)
    rings.sort(key=area, reverse=True)
    rings = [q for i, q in enumerate(rings) if i == 0 or area(q) > 0.0008]
    out.append(dict(id=best[2], rings=json.dumps([[[round(x, 2), round(y, 2)] for x, y in q] for q in rings], separators=(',', ':'))))
print(len(out), len(used)); [print(b) for b in bad]
print('missing', set(f"LS2024-{r.state.replace(' ', '')}-{r.no}" for r in c.itertuples()) - used)
json.dump(out, open('dashboard/map.json', 'w', encoding='utf8'), separators=(',', ':'))
import os; print(os.path.getsize('dashboard/map.json'))

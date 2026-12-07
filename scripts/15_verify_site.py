"""Independent check: figures in dashboard/seats.csv (what the site shows) against ECI's own report columns,
read fresh from the downloaded workbooks. Writes data/verification_LS2024.csv."""
import json, re, sys
from pathlib import Path
import pandas as pd, openpyxl
sys.stdout.reconfigure(encoding='utf8')
sys.path.insert(0, str(Path(__file__).parent))
from lay import R, path
man = json.load(open(R / 'data/manifest.json', encoding='utf8'))
find = lambda cat, pat: next(m for m in man if m['category_id'] == cat and re.search(pat, m['title'], re.I))
rows = lambda m: [list(r) for r in openpyxl.load_workbook(path(m), data_only=True).worksheets[0].iter_rows(values_only=True)]
site = pd.read_csv(R / 'dashboard/seats.csv')
site = site[site.election == 'LS2024'].set_index(['state', 'no'])
out = []
# Report 4 "List of Successful Candidate": winner party, margin, margin %
m4 = find(1, r'^4\.List')
for r in rows(m4):
    if isinstance(r[0], (int, float)) and isinstance(r[2], (int, float)):
        k = (r[1].strip(), int(r[2]))
        s = site.loc[k]
        out.append(dict(state=k[0], no=k[1], seat=s.constituency, check='winner party', site=s.party, eci=str(r[9]).strip(), source=m4['title']))
        out.append(dict(state=k[0], no=k[1], seat=s.constituency, check='margin (votes)', site=int(s.margin), eci=int(r[18]), source=m4['title']))
        out.append(dict(state=k[0], no=k[1], seat=s.constituency, check='margin %', site=float(s.margin_pct), eci=float(r[19]), source=m4['title']))
        out.append(dict(state=k[0], no=k[1], seat=s.constituency, check='total valid votes', site=int(s.valid_votes), eci=int(r[5]), source=m4['title']))
# Report 13 "PC Wise Voters Turn Out": electors, voters, turnout %
m13 = find(1, r'^13\.')
for r in rows(m13):
    if isinstance(r[1], (int, float)) and r[2]:
        k = (r[0].strip(), int(r[1]))
        if k not in site.index:
            continue
        s = site.loc[k]
        out.append(dict(state=k[0], no=k[1], seat=s.constituency, check='electors', site=int(s.electors), eci=int(r[7]), source=m13['title']))
        out.append(dict(state=k[0], no=k[1], seat=s.constituency, check='turnout %', site=float(s.turnout_pct), eci=float(r[16]), source=m13['title']))
o = pd.DataFrame(out)
num = o.site.apply(lambda v: isinstance(v, (int, float)))
o['match'] = [abs(a - b) <= 0.011 if n else str(a) == str(b) for a, b, n in zip(o.site, o.eci, num)]
o.to_csv(R / 'data/verification_LS2024.csv', index=False, encoding='utf-8-sig')
print(o.groupby('check').match.agg(['count', 'sum']))
bad = o[~o.match]
print('mismatches', len(bad))
print(bad.head(30).to_string())
for m in (m4, m13):
    print(m['title'], '->', m['url'])

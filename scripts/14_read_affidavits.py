"""Run the affidavit reader over recognised words and write affidavits/people.json (totals only)."""
import sys, json, glob, os, collections
from pathlib import Path
sys.stdout.reconfigure(encoding='utf8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aff_extract as a
R = Path(__file__).resolve().parent.parent
OCR = Path(sys.argv[1])
key = {}
import pandas as pd
ca = pd.read_csv(R / 'data/candidates.csv')
ca = ca[(ca.election_id == 'LS2024') & ca.position.isin([1, 2])]
import re
for r in ca.itertuples():
    key[re.sub(r'[^A-Za-z0-9]+', '', r.state) + f'_{int(r.no):02d}_{int(r.position)}'] = f"LS2024-{r.state.replace(' ', '')}-{int(r.no)}-{int(r.position)}"
out, st, dbg = [], collections.Counter(), {}
for f in sorted(OCR.glob('*.json')):
    P = json.load(open(f, encoding='utf8'))
    x = a.extract(P)
    x.update(a.cases(P))
    st[x['status']] += 1
    dbg[f.stem] = x
    rec = dict(id=key[f.stem], affidavit={'read': 'figures read'}.get(x['status'], x['status']))
    for k in ('movable', 'immovable', 'assets', 'liabilities', 'spouse_assets', 'contracts', 'cases_pending', 'cases_convicted'):
        if x.get(k) is not None:
            rec[k] = x[k]
    out.append(rec)
json.dump(out, open(R / 'affidavits/people.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
json.dump(dbg, open(OCR / '_debug.jsn', 'w', encoding='utf8'), ensure_ascii=False)
print(st)
print('assets', sum('assets' in r for r in out), 'liabilities', sum('liabilities' in r for r in out), 'spouse', sum('spouse_assets' in r for r in out), 'contracts none', sum(r.get('contracts') == 'None declared' for r in out))
c = collections.Counter()
for k, x in dbg.items():
    if x['status'].startswith('table'):
        s = x['detail']['self']
        c[(s['mov'][0], s['imm'][0])] += 1
print(c.most_common(12))

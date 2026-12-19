"""Lok Sabha 2014: ECI's spreadsheet of report 33 (constituency-wise detailed results) leaves out Odisha and Chhattisgarh.
The PDF of the same report has them. This reads just those states from the PDF by word position and writes
raw/eci_archive/x/ls2014_pdf_rows.csv for 3_build.py. Each seat is checked: general + postal = total for every row,
and the rows add up to the seat's own TOTAL line. Run with python -I (the PDF is an untrusted download)."""
import csv, re, sys
from pathlib import Path
import pdfplumber
sys.stdout.reconfigure(encoding='utf-8')
R = Path(__file__).resolve().parents[1]
X = R / 'raw' / 'eci_archive' / 'x'
PDF = next((X / 'LS2014').glob('Constituency wise detailed result*.pdf'))
WANT = {'orissa': 'Odisha', 'chattisgarh': 'Chhattisgarh', 'chhattisgarh': 'Chhattisgarh'}
COLS = [('name', 40, 140), ('sex', 140, 170), ('age', 170, 195), ('cat', 195, 230), ('party', 230, 270), ('symbol', 270, 320),
        ('general', 320, 382), ('postal', 382, 424), ('total', 424, 470)]
out, bad, state, seat = [], [], None, None
pdf = pdfplumber.open(PDF)
seats = {}
for pg in pdf.pages:
    ws = pg.extract_words()
    lines = {}
    for w in ws:
        lines.setdefault(round(w['top']), []).append(w)
    tops = sorted(lines)
    # state headers: a line starting at the left margin whose words are a state name
    marks = []
    for t in tops:
        L = sorted(lines[t], key=lambda w: w['x0'])
        txt = ' '.join(w['text'] for w in L)
        if L[0]['x0'] < 20 and not txt.startswith('CONSTITUENCY'):
            nm = ' '.join(w['text'] for w in L if w['x0'] < 100).lower()
            if re.fullmatch(r'[a-z &]+', nm) and len(nm) > 3:
                marks.append((t, 'state', nm))
        m = re.match(r'CONSTITUENCY : (\d+) \. (.+?) \( Total Electors', txt)
        if m:
            el = [w for w in ws if abs(w['top'] - t) < 4 and 300 < w['x0'] < 365 and w['text'].isdigit()]
            marks.append((t, 'seat', (int(m[1]), m[2].strip(), int(el[0]['text']) if el else None)))
        if L[0]['x0'] < 40 and L[0]['text'].isdigit() and any(230 <= w['x0'] < 270 for w in L):   # serial no. with a party beside it
            marks.append((t, 'cand', int(L[0]['text'])))
        if any(w['text'] == 'TOTAL:' and 200 < w['x0'] < 240 for w in L):
            nums = [int(w['text']) for w in sorted(L, key=lambda w: w['x0']) if w['text'].isdigit() and w['x0'] > 320 and w['x0'] < 470]
            marks.append((t, 'total', nums))
    marks.sort(key=lambda m: m[0])
    for i, (t, kind, v) in enumerate(marks):
        if kind == 'state':
            state = WANT.get(v) if v in WANT else (None if v not in ('none of the above',) else state)
        elif kind == 'seat':
            seat = (state, *v) if state else None
            if seat:
                seats[(state, v[0])] = dict(name=v[1], electors=v[2], rows=[], total=None)
        elif kind == 'total' and seat:
            seats[(seat[0], seat[1])]['total'] = v
        elif kind == 'cand' and seat:
            nxt = marks[i + 1][0] if i + 1 < len(marks) else 1e9
            got = {c: [] for c, _, _ in COLS}
            for w in ws:
                if t - 9 <= w['top'] < nxt - 9 and not (w['x0'] < 40):
                    for c, a, b in COLS:
                        if a <= w['x0'] < b:
                            got[c].append(w)
            j = lambda c: ' '.join(w['text'] for w in sorted(got[c], key=lambda w: (round(w['top']), w['x0'])))
            n = lambda c: [int(w['text']) for w in got[c] if w['text'].isdigit()]
            r = dict(state=seat[0], no=seat[1], constituency=seat[2], sl=v, candidate=j('name'), sex=j('sex'), age=j('age'), category=j('cat'),
                     party=j('party'), symbol=j('symbol'), general=n('general'), postal=n('postal'), total=n('total'))
            seats[(seat[0], seat[1])]['rows'].append(r)
for (st, no), s in sorted(seats.items()):
    tg = tp = tt = 0
    for r in s['rows']:
        ok = len(r['general']) == 1 and len(r['postal']) == 1 and len(r['total']) == 1 and r['general'][0] + r['postal'][0] == r['total'][0]
        if not ok:
            bad.append((st, no, r['sl'], r['candidate'], r['general'], r['postal'], r['total']))
            continue
        r['general'], r['postal'], r['total'] = r['general'][0], r['postal'][0], r['total'][0]
        tg += r['general']; tp += r['postal']; tt += r['total']
        out.append(r)
    if s['total'] != [tg, tp, tt]:
        bad.append((st, no, 'TOTAL', s['total'], [tg, tp, tt]))
    sl = [r['sl'] for r in s['rows']]
    if sl != list(range(1, len(sl) + 1)):
        bad.append((st, no, 'serial numbers', sl))
print('seats', len(seats), {k: sum(1 for x in seats if x[0] == k) for k in set(WANT.values())}, 'rows', len(out))
print('problems', len(bad)); [print(' ', b) for b in bad[:40]]
if '--write' in sys.argv and not bad:
    f = X / 'ls2014_pdf_rows.csv'
    with open(f, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    print('wrote', f)

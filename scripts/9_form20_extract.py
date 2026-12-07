"""Booth-level votes from Delhi Assembly 2025 Form 20.
Digital PDFs: exact tables. Scans: Windows text recognition (reads numbers of 2+ digits).
A column is tied to a candidate only by its total agreeing with ECI's published EVM votes. Rows failing arithmetic are dropped."""
import sys, json, re, os, subprocess, collections
from pathlib import Path
import pandas as pd, pdfplumber, pypdfium2

sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
R = Path(__file__).resolve().parent.parent
F = R / 'form20' / 'delhi2025'
TMP = Path(sys.argv[1])
TMP.mkdir(parents=True, exist_ok=True)
ca = pd.read_csv(R / 'data/candidates.csv')
ca = ca[ca.election_id == 'AE2025-NCTofDelhi']
PS = re.compile(r'\d{1,3}[A-Z]?')


def digital(f):
    out = []
    with pdfplumber.open(f) as p:
        for pg in p.pages:
            for t in pg.extract_tables():
                for r in t:
                    r = [(x or '').replace('\n', '').replace(' ', '') for x in r]
                    if len(r) > 6 and r[0].isdigit() and PS.fullmatch(r[1]) and all(x.isdigit() for x in r[2:]):
                        out.append([r[1]] + [int(x) for x in r[2:]])
    return out


def ocr_dir(d):
    subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(R / 'scripts/ocr.ps1'), str(d)], capture_output=True)


def load(p):
    q = str(p) + '.json'
    return json.load(open(q, encoding='utf8'))['words'] if os.path.exists(q) else []


def scan(f, n, px=2900):
    d = TMP / f'ac{n:02d}_{px}'
    d.mkdir(exist_ok=True)
    doc = pypdfium2.PdfDocument(f)
    if not list(d.glob('p*.json')):
        ims = []
        for i in range(len(doc)):
            pg = doc[i]
            w, h = pg.get_size()
            ims.append(pg.render(scale=px / max(w, h)).to_pil().convert('L'))
        for a in (0, -90, 90):
            ims[0].rotate(a, expand=True).save(d / f'o{a}.png')
        ocr_dir(d)
        rot = max((0, -90, 90), key=lambda a: sum(1 for w in load(d / f'o{a}.png') if re.search(r'[A-Za-z]{4,}|^\d{2,4}$', w[0])))
        for x in d.glob('o*'):
            x.unlink()
        for i, im in enumerate(ims):
            im.rotate(rot, expand=True).save(d / f'p{i:02d}.png')
        ocr_dir(d)
        for x in d.glob('*.png'):
            x.unlink()
    recs = []   # (page, [(xnorm, value)], valid, total, serial)
    for i in range(len(doc)):
        nums = [(w[1] + w[3] / 2, w[2] + w[4] / 2, int(w[0])) for w in load(d / f'p{i:02d}.png') if re.fullmatch(r'\d{1,4}', w[0])]
        if len(nums) < 30:
            continue
        bs, bv = 0, -1
        for s in [k / 1000 for k in range(-24, 25, 2)]:
            ys = sorted(y - s * x for x, y, _ in nums)
            v = sum(1 for a, b in zip(ys, ys[1:]) if b - a < 3)
            if v > bv:
                bs, bv = s, v
        rows = []
        for x, y, v in sorted(nums, key=lambda t: t[1] - bs * t[0]):
            yy = y - bs * x
            if rows and yy - rows[-1][0] < 13:
                rows[-1][1].append((x, v))
            else:
                rows.append([yy, [(x, v)]])
        rows = [sorted(r) for _, r in rows if len(r) >= 5]
        if len(rows) < 3:
            continue
        xs = sorted(x for r in rows for x, _ in r)
        cl = []
        for x in xs:
            if cl and x - cl[-1][-1] < 20:
                cl[-1].append(x)
            else:
                cl.append([x])
        cen = [sum(c) / len(c) for c in cl if len(c) >= max(3, 0.4 * len(rows))]
        near = lambda x: min(cen, key=lambda q: abs(q - x))
        R2 = [{round(near(x)): v for x, v in r if abs(near(x) - x) < 30} for r in rows]
        keys = sorted(round(c) for c in cen)
        best = None
        for a in range(len(keys)):
            for b in range(a + 1, len(keys)):
                A, B = keys[a], keys[b]
                dif = [(r[B] - r[A]) for r in R2 if A in r and B in r]
                big = [r[A] for r in R2 if A in r]
                if len(dif) >= 0.5 * len(R2) and sum(0 <= q <= 40 for q in dif) / len(dif) > 0.8 and sorted(big)[len(big) // 2] > 100:
                    if best is None or A > best[0] or (A == best[0] and B > best[1]):
                        best = (A, B)
        if not best:
            continue
        V, T = best
        for r in R2:
            if V in r and T in r and 0 <= r[T] - r[V] <= 40:
                recs.append((i, {(k - V) / (T - V): v for k, v in r.items() if k < V}, r[V], r[T]))
    return recs


def solve(recs, n):
    top = ca[(ca.no == n) & (ca.party != 'NOTA')].sort_values('votes', ascending=False).head(3)
    pts = sorted(x for _, c, _, _ in recs for x in c)
    cl = []
    for x in pts:
        if cl and x - cl[-1][-1] < 0.06:
            cl[-1].append(x)
        else:
            cl.append([x])
    cen = [sum(c) / len(c) for c in cl if len(c) >= 0.3 * len(recs)]
    if not cen:
        return [], 'no columns'
    near = lambda x: min(range(len(cen)), key=lambda q: abs(cen[q] - x))
    rows = []
    for i, c, v, t in recs:
        rows.append(({near(x): val for x, val in c.items() if abs(cen[near(x)] - x) < 0.12}, v, t))
    tv = sum(v for _, v, _ in rows)
    allv = ca[(ca.no == n) & (ca.party != 'NOTA')].votes_general.sum()
    cover = tv / allv
    sums = {k: sum(r.get(k, 0) for r, _, _ in rows) for k in range(len(cen))}
    cols = {}
    for p in top.itertuples():
        want = p.votes_general * cover
        k = min((q for q in sums if q not in cols), key=lambda q: abs(sums[q] - want), default=None)
        if k is not None and want > 0 and abs(sums[k] - want) / want < 0.06:
            cols[k] = p.party
    parties = [p.party for p in top.itertuples()]
    if not set(parties[:2]) <= set(cols.values()) or not 0.6 <= cover <= 1.02:
        return [], f'rejected: cover {cover:.2f} cols {list(cols.values())} want {parties}'
    out = []
    for r, v, t in rows:
        vv = {cols[k]: r[k] for k in cols if k in r}
        if all(q in vv for q in parties[:2]) and sum(vv.values()) <= v and sum(vv.values()) >= 0.8 * v:
            out.append((vv, v, t, r.get(0) if 0 not in cols else None))   # leftmost column = serial number of the polling station
    return out, f'cover {cover:.3f} rows {len(recs)} kept {len(out)}'


final, rep = [], []
for n in range(1, 71):
    f = F / f'AC{n:02d}.pdf'
    try:
        doc = pypdfium2.PdfDocument(f)
        txt = len(doc[0].get_textpage().get_text_range())
    except Exception:
        rep.append((n, 'missing or unreadable'))
        continue
    C = ca[(ca.no == n) & (ca.party != 'NOTA')]
    V = [(r.party, int(r.votes_general)) for r in C.itertuples()]
    k = len(V)
    rows = digital(f) if txt > 500 else []
    if rows:
        good = [r for r in rows if len(r) == k + 6 and sum(r[1:k + 1]) == r[k + 1]]
        sums = [sum(r[j] for r in good) for j in range(1, k + 1)]
        oc = sorted(range(k), key=lambda j: -sums[j])
        ov = sorted(range(k), key=lambda q: -V[q][1])
        m = dict(zip(oc, ov))
        err = sum(abs(sums[j] - V[q][1]) for j, q in m.items())
        rep.append((n, 'digital', f'rows {len(rows)} ok {len(good)} column difference from ECI {err} of {sum(v for _, v in V)}'))
        if good and err <= 0.02 * sum(v for _, v in V):
            for r in good:
                vv = {}
                for j, q in m.items():
                    p = V[q][0]
                    if p == 'IND':
                        vv['IND'] = max(vv.get('IND', 0), r[j + 1])
                    else:
                        vv[p] = r[j + 1]
                final.append(dict(no=n, booth=r[0], valid=r[k + 1], total=r[k + 4], votes=vv, src='digital'))
    else:
        out, msg = solve(scan(f, n), n)
        for px in (3700, 2300):
            if out:
                break
            out, msg = solve(scan(f, n, px), n)
            msg += f' (retry {px})'
        rep.append((n, 'scan', msg))
        # keep a serial number only where serials run in order down the sheet (a misread one would break the sequence)
        ser = [o[3] for o in out]
        for i, (vv, v, t, s) in enumerate(out):
            prev = next((x for x in reversed(ser[:i]) if x), None)
            nxt = next((x for x in ser[i + 1:] if x), None)
            ok = s and (prev is None or prev < s) and (nxt is None or s < nxt) and s <= 3 * len(out)
            final.append(dict(no=n, booth=str(s) if ok else f'row {i + 1}', serial=s if ok else None, order=i, valid=v, total=t, votes=vv, src='scan'))
    print(rep[-1])
json.dump(dict(rows=final, report=rep), open(R / 'form20/booths.json', 'w'))
print('rows', len(final), 'seats', len(set(x['no'] for x in final)))

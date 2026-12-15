"""Check the Development page's numbers against the source PDFs, read locally.
1. Every value extracted from the RBI handbook tables the page uses must be printed on the PDF page it was read from,
   and, by the position of each printed word (pdfplumber), on the row whose label is that state and under the heading of its year.
   (pdftotext -layout cannot be used for the row test: on many of these pages it interleaves rows.)
2. Every NCRB value (cases and rate) is checked the same way on its page.
3. Derived figures are recomputed here independently from the extracted values and compared with dashboard/state_infra.csv.
Usage: python -I scripts/29_check_numbers.py"""
import csv
import re
import subprocess
import pdfplumber
import sys
from collections import defaultdict
from pathlib import Path

R = Path(__file__).resolve().parent.parent
RBI = next(Path(r'D:/Sansad/RBI/handbook/2026').glob('0HSIS*.pdf'))
NCRB = {'I': Path(r'D:/Sansad/NCRB/2024/1CrimeinIndia2024-VolumeI.pdf'), 'II': Path(r'D:/Sansad/NCRB/2024/2CrimeinIndia2024-VolumeII.pdf')}
USED = {'1', '4', '5', '7', '8', '9', '10', '19', '21', '23', '25', '33', '116', '122', '134', '135', '136', '137', '142', '160', '170', '171', '172'}
NUM = re.compile(r'-?\d[\d,]*\.?\d*')
# the PDF's own spelling of names the extraction tidied
ALIAS = {'NCT of Delhi': ['Delhi'], 'Jammu & Kashmir': ['Jammu'], 'Andaman & Nicobar Islands': ['Andaman', 'A & N', 'A&N'], 'All States and UTs': ['All'],
         'Dadra & Nagar Haveli and Daman & Diu': ['Dadra', 'D&N', 'DNH', 'Dadar'], 'Chhattisgarh': ['Chhattisgarh', 'Chattisgarh'], 'Uttar Pradesh': ['Uttar', 'Utta'],
         'Uttarakhand': ['Uttarakhand', 'Uttarkhand'], 'Telangana': ['Telangana', 'Telengana'], 'India': ['India', 'All India', 'ALL INDIA', 'TOTAL']}
PAGES = {}


def page_text(pdf, p):
    k = (pdf, p)
    if k not in PAGES:
        PAGES[k] = subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), str(pdf), '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
    return PAGES[k]


def nums(s):
    out = set()
    for m in NUM.findall(s):
        try:
            out.add(round(float(m.replace(',', '')), 2))
        except ValueError:
            pass
    return out


def lines_for(text, state):
    keys = ALIAS.get(state, [state.split(' ')[0]])
    return [ln for ln in text.splitlines() if any(k.lower() in ln.lower() for k in keys)]


GEOM = {}


def geom(pdf, p):
    """(label rows, numbers, year headings) of one page, from word positions."""
    k = (str(pdf), p)
    if k in GEOM:
        return GEOM[k]
    if str(pdf) not in OPEN:
        OPEN[str(pdf)] = pdfplumber.open(pdf)
    pg = OPEN[str(pdf)].pages[p - 1]; W = pg.extract_words(keep_blank_chars=False)
    left = pg.width * 0.33
    lab = [w for w in W if re.search(r'[A-Za-z]', w['text']) and w['x0'] < left]
    rows = defaultdict(list)
    for w in lab:
        rows[round((w['top'] + w['bottom']) / 2)].append(w)
    labels = [(yc, ' '.join(x['text'] for x in sorted(v, key=lambda x: x['x0']))) for yc, v in rows.items()]
    numbers = []
    for w in W:
        t = w['text'].replace(',', '')
        if re.fullmatch(r'-?\d*\.?\d+', t):
            numbers.append((round(float(t), 2), (w['x0'] + w['x1']) / 2, (w['top'] + w['bottom']) / 2, w['x1']))
    heads = defaultdict(list)
    for w in W:   # year headings, including ones printed run together ('2017-182018-19'), split evenly
        parts = re.findall(r'\d{4}-\d{2}|\d{4}', w['text'])
        if parts and ''.join(parts) == w['text']:
            step = (w['x1'] - w['x0']) / len(parts)
            for i, y in enumerate(parts):
                heads[y].append((w['x0'] + step * (i + 0.5), w['top'], w['x0'] + step * (i + 1)))
    # heading phrases across the top (a state's name may be several words, or two lines)
    hw0 = sorted([w for w in W if re.search(r'[A-Za-z&]', w['text']) and w['x0'] >= left * 0.4], key=lambda w: (round(w['top']), w['x0']))
    heads_w = []
    for w in hw0:
        if heads_w and abs(heads_w[-1]['top'] - w['top']) < 2 and w['x0'] - heads_w[-1]['x1'] < 8:
            heads_w[-1] = {'text': heads_w[-1]['text'] + ' ' + w['text'], 'top': heads_w[-1]['top'], 'x1': w['x1']}
        else:
            heads_w.append({'text': w['text'], 'top': w['top'], 'x1': w['x1']})
    GEOM[k] = (labels, numbers, heads, hw0)
    return GEOM[k]


OPEN = {}


def located(pdf, p, state, value, year):
    """'ok', or why not: the value printed on the state's row (nearest label row) and, where the year heading is on the page, in its column."""
    labels, numbers, heads, hw0 = geom(pdf, p)
    keys = [k.lower() for k in ALIAS.get(state, [state.split(' ')[0]])]
    hits = [n for n in numbers if n[0] == value]
    if not hits:
        return 'not on page'
    for v, xc, yc, x1 in hits:
        near = sorted(labels, key=lambda l: abs(l[0] - yc))[:3]
        if not near or abs(near[0][0] - yc) > 9:
            continue
        # the nearest label row, or a name printed over two lines just above and below the figures
        if not any(k in near[0][1].lower() for k in keys) and not any(abs(l[0] - yc) <= 12 and any(k in l[1].lower() for k in keys) for l in near[1:]):
            continue
        if year and year in heads:
            if not any(abs(hx1 - x1) < 10 or abs(hx - xc) < 20 for hx, ht, hx1 in heads[year] if ht < yc):
                continue
        return 'ok'
    # tables printed the other way round: states across the top, years down the side
    for v, xc, yc, x1 in hits:
        # the heading words printed above this figure's column (right-aligned with it), joined: 'Tamil' 'Nadu', 'Andhra' / 'Pradesh'
        above = ' '.join(w['text'] for w in hw0 if w['top'] < yc and x1 - 42 <= w['x1'] <= x1 + 3).lower()
        if not any(k in above for k in keys):
            continue
        near = sorted(labels, key=lambda l: abs(l[0] - yc))[:1]
        if year and not (near and abs(near[0][0] - yc) <= 6 and year in near[0][1]):
            row = [w for w in OPEN[str(pdf)].pages[p - 1].extract_words() if w['text'] == year and abs((w['top'] + w['bottom']) / 2 - yc) <= 6]
            if not row:
                continue
        return 'ok'
    return 'not on its row/column'


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    bad, n = defaultdict(list), defaultdict(int)
    for r in csv.DictReader(open(R / 'data' / 'rbi_hsis_2026.csv', encoding='utf-8')):
        if r['table'] not in USED or not r['value']:
            continue
        n[r['table']] += 1
        if r['table'] == '172' and not r['column'].startswith('Outstanding Liabilities'):
            continue   # the page uses only this column of Table 172
        yr = re.match(r'\d{4}(-\d{2})?', r['column']); yr = yr.group(0) if yr and '/' not in r['column'] else ''
        why = located(RBI, int(r['page']), r['state'], round(float(r['value']), 2), yr)
        if why != 'ok':
            bad[r['table']].append((why, r['state'], r['column'], r['value'], r['page']))
    print('RBI handbook: values checked per table, and problems')
    for t in sorted(n, key=int):
        print(f'  Table {t}: {n[t]} values, {len(bad[t])} problems')
    for t in sorted((t for t in bad if bad[t]), key=int):
        pages = defaultdict(int)
        for b in bad[t]:
            pages[b[4]] += 1
        print('   ', t, 'problems by page:', dict(pages), '| e.g.', *bad[t][0])
    nb, m = [], 0
    for r in csv.DictReader(open(R / 'data' / 'ncrb_2024.csv', encoding='utf-8')):
        vol = 'II' if r['table'] == '7A.1' else 'I'
        for k in ('cases_2024', 'rate_2024'):
            if r[k]:
                m += 1
                why = located(NCRB[vol], int(r['page']), 'India' if r['state'] == 'India' else r['state'], round(float(r[k]), 2), '')
                if why != 'ok':
                    nb.append((why, r['table'], r['state'], k, r[k], r['page']))
    print(f'NCRB: {m} values checked, {len(nb)} problems')
    for b in nb[:12]:
        print('   ', *b)


def derived():
    """Recompute the figures the page derives (shares, per person, % of GSDP) straight from the extracted values."""
    rb = defaultdict(dict)
    for r in csv.DictReader(open(R / 'data' / 'rbi_hsis_2026.csv', encoding='utf-8')):
        if r['value']:
            rb[r['table']][(r['state'], r['column'], r['page'])] = float(r['value'])
    def get(t, st, col):
        v = [x for (s, c, p), x in rb[t].items() if s == st and c.split(' ')[0] == col]
        return v[0] if v else None
    def ol(st, fy):   # Table 172, outstanding liabilities at the end of March of the year a financial year ends
        end = int(fy[:4]) + 1
        v = [x for (s, c, p), x in rb['172'].items() if s == st and c.startswith('Outstanding Liabilities') and 2016 + (int(p) - 401) // 2 == end]
        return v[0] if v else None
    nc = defaultdict(dict)
    for r in csv.DictReader(open(R / 'data' / 'ncrb_2024.csv', encoding='utf-8')):
        nc[r['table']][r['state']] = r
    site = list(csv.DictReader(open(R / 'dashboard' / 'state_infra.csv', encoding='utf-8')))
    pop = lambda st, y: (get('23', st, y) * 1e5 / get('19', st, y)) if get('23', st, y) and get('19', st, y) else None
    gsdp = lambda st, y: get('21', st, y) / 100 if get('21', st, y) else None
    rules = {
        'mfg_share': lambda st, y: 100 * get('33', st, y) / get('25', st, y) if get('33', st, y) and get('25', st, y) else None,
        'workers_lakh': lambda st, y: get('122', st, y) / pop(st, y) * 1e5 if get('122', st, y) and pop(st, y) else None,
        'gfd_gsdp': lambda st, y: 100 * get('160', st, y) / gsdp(st, y) if get('160', st, y) is not None and gsdp(st, y) else None,
        'capex_gsdp': lambda st, y: 100 * get('170', st, y) / gsdp(st, y) if get('170', st, y) is not None and gsdp(st, y) else None,
        'social_gsdp': lambda st, y: 100 * get('171', st, y) / gsdp(st, y) if get('171', st, y) is not None and gsdp(st, y) else None,
        'social_pc': lambda st, y: get('171', st, y) * 1e7 / pop(st, y) if get('171', st, y) and pop(st, y) else None,
        'debt_gsdp': lambda st, y: 100 * ol(st, y) / gsdp(st, y) if ol(st, y) and gsdp(st, y) else None,
        'crime_rate': lambda st, y: float(nc['1A.1'][st]['rate_2024']) + float(nc['1A.2'][st]['rate_2024']) if st in nc['1A.1'] and st in nc['1A.2'] else None,
        'crime_women': lambda st, y: float(nc['3A.1'][st]['rate_2024']) if st in nc['3A.1'] else None,
        'crime_sc': lambda st, y: float(nc['7A.1'][st]['rate_2024']) if st in nc['7A.1'] else None,
    }
    print('Derived figures, recomputed here and compared with what the page shows:')
    for m, f in rules.items():
        rows = [r for r in site if r['measure'] == m and r['state'] != 'India']
        ok = bad = skip = 0; ex = []
        for r in rows:
            y = r['year'].split(' ')[0]
            try:
                v = f(r['state'], y)
            except (KeyError, ZeroDivisionError, TypeError):
                v = None
            if v is None:
                skip += 1; continue
            if abs(v - float(r['value'])) <= max(0.06, abs(v) * 0.005):
                ok += 1
            else:
                bad += 1; ex.append((r['state'], r['year'], r['value'], round(v, 2)))
        print(f'  {m}: {ok} match, {bad} differ, {skip} not recomputed', ex[:3])


if __name__ == '__main__':
    main()
    derived()

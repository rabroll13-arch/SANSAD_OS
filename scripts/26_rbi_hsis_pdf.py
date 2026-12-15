"""State tables from the RBI Handbook of Statistics on Indian States (2025-26 edition, PDF saved by hand).
Reads the PDF's ruled tables locally with pdfplumber (no OCR, nothing sent anywhere) and writes:
  data/rbi_hsis_2026.csv         one row per table, state, column and value (long format)
  data/rbi_hsis_2026_tables.csv  one row per table: title, unit, pages, source line, rows read, and whether it parsed cleanly
Most tables have states down the side and years across; some (factories, workers ...) are turned the other way, with
years down the side and states across. Both are written the same way: state, column (the year or heading), value.
'qualifier' keeps the sub-heading of the page, such as Current Prices or Rural Male.
A table is 'clean' when every row has a value or blank for each heading and every state name is one the site knows.
Blank cells in RBI's tables ('-', '..', 'NA') are left out, not set to zero.
Usage: python -I scripts/26_rbi_hsis_pdf.py [path to the PDF]"""
import csv
import re
import sys
from pathlib import Path
import subprocess
import pdfplumber

R = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else next(Path(r'D:/Sansad/RBI/handbook/2026').glob('0HSIS*.pdf'))
EDITION = '2025-26'
OUT, OUT_T = R / 'data' / 'rbi_hsis_2026.csv', R / 'data' / 'rbi_hsis_2026_tables.csv'

TITLE = re.compile(r'TABLE\s+(\d+)\s*:\s*(.+)', re.S)
NUM = re.compile(r'^[-–]?\(?[\d,]*\.?\d+\)?[*#@$^]*$')
BLANK = re.compile(r'^(?:[-–—]+|\.{1,3}|N\.?A\.?|NA|\*|#|\$|@|&)$')
YEAR = re.compile(r'^(?:\d{4}(?:-\d{2,4})?|[A-Z][a-z]{2}[-. ]?\d{2,4})$')
NAME = {'Delhi': 'NCT of Delhi', 'Jammu And Kashmir': 'Jammu & Kashmir', 'Jammu and Kashmir': 'Jammu & Kashmir',
        'Andaman & Nicobar': 'Andaman & Nicobar Islands', 'Andaman and Nicobar Islands': 'Andaman & Nicobar Islands',
        'All India': 'India', 'All-India': 'India', 'All- India': 'India', 'India': 'India', 'Orissa': 'Odisha',
        'Pondicherry': 'Puducherry', 'Uttaranchal': 'Uttarakhand', 'Chattisgarh': 'Chhattisgarh', 'Utta Pradesh': 'Uttar Pradesh',
        'Uttarkhand': 'Uttarakhand', 'Tamil nadu': 'Tamil Nadu', 'NCT Delhi': 'NCT of Delhi', 'Telengana': 'Telangana', 'Dadar and Nagar Haveli & Daman & Diu': 'Dadra & Nagar Haveli and Daman & Diu'}
HEADCELL = re.compile(r'^(?:States?\b|Years?\b|Sr\.?\s*No|S\.\s*No|Name of)', re.I)
LAYVAL = re.compile(r'^(?:[-–]?\(?[\d,]*\.?\d+\)?[*#@$^]*|[-–—]|\.{2,3}|N\.?A\.?|NA)$')


def words_table(pg):
    """For pages drawn without ruling lines: rebuild rows from where each word is printed. A value belongs to the year
    heading whose right edge it lines up with (RBI right-aligns figures); headings printed run together
    ('2017-182018-19') are split evenly. pdftotext's layout text is not used for this: on some pages it shifts rows."""
    W = pg.extract_words(keep_blank_chars=False)
    lines = []
    for w in sorted(W, key=lambda w: (w['top'], w['x0'])):
        if lines and abs(w['top'] - lines[-1][0]) <= 3:
            lines[-1][1].append(w)
        else:
            lines.append([w['top'], [w]])
    rows, cols, pending = [], None, ''
    for _, ws in lines:
        ws.sort(key=lambda w: w['x0'])
        text = ' '.join(w['text'] for w in ws)
        yrs = []
        for w in ws:
            parts = re.findall(r'\d{4}-\d{2}|\d{4}', w['text'])
            if parts and ''.join(parts) == w['text'].replace(' ', ''):
                step = (w['x1'] - w['x0']) / len(parts)
                yrs += [(y, w['x0'] + step * (i + 1)) for i, y in enumerate(parts)]
        if len(yrs) >= 3 and HEADCELL.match(text):
            cols = yrs
            rows.append(['State/Union Territory'] + [y for y, _ in cols])
            pending = ''
            continue
        if cols is None:
            continue
        if re.match(r'^(Notes?\b|Sources?\b|[.\-–]\s*:|\d+\.\s|\*)', text, re.I):
            break   # footnotes: the table has ended
        name = [w for w in ws if not LAYVAL.match(w['text'])]
        vals = [w for w in ws if LAYVAL.match(w['text']) and w['x0'] > cols[0][1] - 60]
        label = re.sub(r'[ .]+$', '', ' '.join(w['text'] for w in name if w['x1'] < cols[0][1] - 20))
        if not vals:
            if label and not re.match(r'^(Note|Source)', label, re.I):
                pending = (pending + ' ' + label).strip()
            continue
        label = (pending + ' ' + label).strip(); pending = ''
        if not label:
            continue
        cells = [None] * len(cols)
        for w in vals:
            k = min(range(len(cols)), key=lambda i: abs(cols[i][1] - w['x1']))
            if abs(cols[k][1] - w['x1']) <= 14:
                cells[k] = w['text']
        rows.append([label] + cells)
    return rows if cols else None


def layout_table(page_text):
    """For pages drawn without ruling lines: rebuild rows from the PDF's own text layout (state name, then one value per year)."""
    rows, cols = [], None
    for l in page_text.splitlines():
        s = l.strip()
        if not s:
            continue
        if HEADCELL.match(s):
            toks = re.sub(r'^(?:State/?\s*Union\s*Territory|States?/?\s*UTs?|States?)\s*', '', s).split()
            if toks and all(YEAR.match(x) for x in toks):
                cols = toks
                rows.append(['State/Union Territory'] + cols)
            continue
        if cols is None:
            if s.startswith('(') and s.endswith(')'):
                rows.append([s] + [None] * 0)
            continue
        toks = s.split()
        i = len(toks)
        while i > 0 and LAYVAL.match(toks[i - 1]):
            i -= 1
        name = re.sub(r'[ .]+$', '', ' '.join(toks[:i]))
        if name and len(toks) - i == len(cols):
            rows.append([name] + toks[i:])
    return rows if cols else None
known = {r['state'] for r in csv.DictReader(open(R / 'dashboard' / 'state_economy.csv', encoding='utf-8'))}
known |= {'All States and UTs', 'Others', 'Dadra & Nagar Haveli', 'Daman & Diu', 'Dadra & Nagar Haveli and Daman & Diu', 'Ladakh', 'Lakshadweep'}


def clean(c):
    return re.sub(r'\s+', ' ', c or '').strip()


def state_name(s):
    s = re.sub(r'^\d+\.?\s+', '', clean(s)).rstrip('*#@$^0123456789 ').strip()
    if s.isupper():
        s = s.title().replace(' And ', ' and ').replace(' Of ', ' of ')
    s = s.replace(' and Daman', ' & Daman').replace('Nagar Haveli and Daman and Diu', 'Nagar Haveli & Daman & Diu')
    s = s.replace('Dadra and Nagar', 'Dadra & Nagar').replace('Daman and Diu', 'Daman & Diu')
    s = s.replace('Dadra & Nagar Haveli & Daman & Diu', 'Dadra & Nagar Haveli and Daman & Diu')
    return NAME.get(s, s)


def num(t):
    t = t.rstrip('*#@$^').replace(',', '').replace('–', '-')
    neg = t.startswith('(') and t.endswith(')')
    try:
        v = float(t.strip('()'))
    except ValueError:
        return None
    return -v if neg else v


def is_val(c):
    c = clean(c)
    return bool(NUM.match(c) or BLANK.match(c))


def fill_gaps(pg, ft, tb):
    """Rows whose inner grid lines are missing come back merged ('7,497 26 5,332 ...' in one cell) or empty.
    Rebuild such rows from the words printed on that line, placing each number in the column whose x-range holds it.
    Column ranges come from the fullest row of cells in the grid."""
    rows = ft.rows
    full = max(rows, key=lambda r: sum(1 for c in r.cells if c)) if rows else None
    if not full:
        return tb
    xr = [(c[0], c[2]) if c else None for c in full.cells]
    words = None
    for i, row in enumerate(rows):
        if i >= len(tb) or not clean(tb[i][0]) or HEADCELL.match(clean(tb[i][0])) or TITLE.search(clean(tb[i][0])):
            continue
        cells = tb[i][1:]
        merged = any(clean(c) and len(clean(c).split()) > 1 and all(is_val(x) for x in clean(c).split()) for c in cells)
        if not merged and not (any(c is None for c in cells) and any(clean(c) for c in cells) or all(c is None for c in cells)):
            continue
        if not any(c is None or merged for c in cells):
            continue
        if words is None:
            words = [w for w in pg.extract_words() if LAYVAL.match(w['text'])]
        top, bot = row.bbox[1], row.bbox[3]
        line = [w for w in words if top - 1 <= (w['top'] + w['bottom']) / 2 <= bot + 1]
        new = [None] * len(cells)
        for w in line:
            x = (w['x0'] + w['x1']) / 2
            # RBI right-aligns its numbers: a number belongs to the column whose right edge its own right edge sits at
            ks = [k for k in range(1, len(xr)) if xr[k] and xr[k][0] - 2 <= w['x1'] <= xr[k][1] + 4 and k - 1 < len(new)]
            if ks:
                k = min(ks, key=lambda k: abs(w['x1'] - xr[k][1]))
                new[k - 1] = w['text'] if new[k - 1] is None else new[k - 1] + ' ' + w['text']
        if any(new):
            tb[i] = [tb[i][0]] + [n if n is not None else (None if merged else c) for n, c in zip(new, cells)]
    return tb


def fill_right(pg, ft):
    """Some pages print the last column outside the ruled grid (IMR 2024, for example), so the grid cell comes back empty.
    When exactly one headed column is empty in every row, take the single number printed to the right of that row."""
    tb = ft.extract()
    if not tb:
        return tb
    width = max(len(r) for r in tb)
    tb = [list(r) + [None] * (width - len(r)) for r in tb]
    tb = fill_gaps(pg, ft, tb)
    head = next((i for i, r in enumerate(tb) if HEADCELL.match(clean(r[0]))), None)
    if head is None:
        return tb
    empty = [k for k in range(1, width) if clean(tb[head][k]) and not any(clean(r[k]) for r in tb[head + 1:])]
    if len(empty) != 1:
        return tb
    k = empty[0]
    hc = ft.rows[head].cells[k] if head < len(ft.rows) and k < len(ft.rows[head].cells) else None
    right = hc[0] if hc else ft.bbox[2]  # left edge of that column's heading
    words = [w for w in pg.extract_words() if w['x0'] >= right - 2 and LAYVAL.match(w['text'])]
    for i, row in enumerate(ft.rows[head + 1:], head + 1):
        top, bot = row.bbox[1], row.bbox[3]
        hit = [w['text'] for w in words if top - 1 <= (w['top'] + w['bottom']) / 2 <= bot + 1]
        if len(hit) == 1 and i < len(tb):
            tb[i][k] = hit[0]
    return tb


def main():
    out, tables = [], {}
    pdf = pdfplumber.open(SRC)
    lay = subprocess.run(['pdftotext', '-layout', str(SRC), '-'], capture_output=True, check=True).stdout.decode('utf-8', 'replace').split('\f')
    for pno, pg in enumerate(pdf.pages, 1):
        text = pg.extract_text() or ''
        m = TITLE.search(text[:500])
        if not m:
            continue
        n = int(m.group(1))
        title = re.sub(r'\s*\((?:Contd|Concld)\.?\)\s*', ' ', m.group(2).split('\n')[0]).strip()
        t = tables.setdefault(n, {'title': title, 'unit': '', 'pages': [], 'source': '', 'rows': 0, 'bad': 0, 'unknown': set()})
        t['pages'].append(pno)
        src = re.search(r'Sources?\s*:\s*(.+)', text)
        if src and not t['source']:
            t['source'] = clean(src.group(1))[:200]
        found = [fill_right(pg, ft) for ft in pg.find_tables({'vertical_strategy': 'lines', 'horizontal_strategy': 'lines'})]
        if not any(len(tb) > 3 for tb in found):
            lt = words_table(pg) or (layout_table(lay[pno - 1]) if pno <= len(lay) else None)
            found = [lt] if lt else []
        for tb in found:
            width = max(len(r) for r in tb)
            tb = [list(r) + [None] * (width - len(r)) for r in tb]
            data_at = next((i for i, r in enumerate(tb) if clean(r[0]) and not HEADCELL.match(clean(r[0])) and sum(1 for c in r[1:] if clean(c)) >= 1
                            and all(is_val(c) for c in r[1:] if clean(c))), None)
            if data_at is None:
                continue
            quals, heads = [], []
            for r in tb[:data_at]:
                cells = [clean(c) for c in r]
                filled = [c for c in cells if c]
                if not filled or TITLE.search(' '.join(filled)):
                    sub = re.findall(r'\(([^)]*)\)', ' '.join(filled)) if filled else []
                    quals += [s for s in sub if s not in ('Contd.', 'Concld.', 'Contd', 'Concld')]
                    continue
                if len(filled) == 1 and filled[0].startswith('('):
                    quals.append(filled[0].strip('()').strip())
                    continue
                ff, last = [], ''  # a heading cell spanning several columns covers them all
                for k, c in enumerate(r):
                    if c is None and k > 0:
                        ff.append(last)
                    else:
                        last = clean(c)
                        ff.append(last)
                heads.append(ff)
            unit = ''
            if quals and re.search(r'crore|lakh|per |kms?|kilowatt|megawatt|units?|numbers?|per ?cent|years|₹|rs|%|hectare|tonnes|thousand', quals[-1], re.I):
                unit = quals.pop()
            if unit and not t['unit']:
                t['unit'] = unit
            labels = []
            for k in range(1, width):
                parts = []
                for h in heads:
                    p = h[k] if k < len(h) else ''
                    if p and (not parts or parts[-1] != p):
                        parts.append(p)
                labels.append(' / '.join(parts))
            rowlab = [clean(r[0]) for r in tb[data_at:]]
            flipped = sum(1 for x in rowlab if YEAR.match(x)) > len(rowlab) / 2
            q = '; '.join(quals)
            for r in tb[data_at:]:
                lab = clean(r[0])
                if not lab or re.match(r'^(Note|Source)', lab, re.I):
                    continue
                if HEADCELL.match(lab):  # a second block of the table starts inside the same grid, with its own headings
                    labels = [clean(c) for c in r[1:]]
                    continue
                vals = r[1:]
                if any(clean(c) and not is_val(c) for c in vals):
                    t['bad'] += 1
                    continue
                t['rows'] += 1
                for k, c in enumerate(vals):
                    c = clean(c)
                    if not c or BLANK.match(c):
                        continue
                    head = labels[k] if k < len(labels) else ''
                    if not head:
                        t['bad'] += 1
                        continue
                    st, col = (state_name(head), lab) if flipped else (state_name(lab), head)
                    qq = q
                    base = re.match(r'^(Base:?\s*[\d-]+)\s*/\s*(.+)$', col)
                    if base:  # 'Base: 2011-12 / 2014-15' -> column 2014-15, base year kept with the sub-heading
                        col, qq = base.group(2), '; '.join(x for x in (q, base.group(1)) if x)
                    if st not in known:
                        t['unknown'].add(st)
                    out.append({'table': n, 'state': st, 'column': col, 'qualifier': qq, 'value': num(c), 'page': pno})
    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['table', 'state', 'column', 'qualifier', 'value', 'page'])
        w.writeheader(); w.writerows(out)
    with OUT_T.open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['table', 'title', 'unit', 'pages', 'rows', 'rows_with_problems', 'unknown_states', 'status', 'source', 'edition'])
        for n, t in sorted(tables.items()):
            ok = t['rows'] and not t['bad'] and not t['unknown']
            w.writerow([n, t['title'], t['unit'], f"{min(t['pages'])}-{max(t['pages'])}", t['rows'], t['bad'],
                        '; '.join(sorted(t['unknown'])), 'clean' if ok else 'check', t['source'], EDITION])
    good = sum(1 for t in tables.values() if t['rows'] and not t['bad'] and not t['unknown'])
    print(f'{len(tables)} tables, {good} clean, {len(tables) - good} to check; {len(out)} values -> {OUT.name}')


if __name__ == '__main__':
    main()

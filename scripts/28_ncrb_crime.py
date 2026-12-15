"""State crime rates from NCRB, Crime in India 2024 (PDFs saved in D:/Sansad/NCRB/2024; read locally, nothing sent anywhere).
Reads four state-wise tables by the position of each printed number, using the column-number row NCRB prints under
every heading ([1] [2] ... [10]) to tell the columns apart:
  1A.1  IPC/BNS crimes   (Volume I)  rate of cognizable crimes per lakh people, 2024
  1A.2  SLL crimes       (Volume I)  rate per lakh people, 2024 (special and local laws)
  3A.1  Crime against women (Volume I)  rate per lakh women, 2024
  7A.1  Crime/atrocities against Scheduled Castes (Volume II)  rate per lakh SC population (Census 2011), 2024
Writes data/ncrb_2024.csv: table, state, cases_2024, rate_2024, page.
Usage: python -I scripts/28_ncrb_crime.py"""
import csv
import re
import sys
from pathlib import Path
import pdfplumber

R = Path(__file__).resolve().parent.parent
SRC = Path(r'D:/Sansad/NCRB/2024')
OUT = R / 'data' / 'ncrb_2024.csv'
VOL = {'I': SRC / '1CrimeinIndia2024-VolumeI.pdf', 'II': SRC / '2CrimeinIndia2024-VolumeII.pdf'}
# table: (volume, first pdf page to search from, column number holding 2024 cases, column number holding the 2024 rate)
TABLES = {'1A.1': ('I', 40, 7, 9), '1A.2': ('I', 40, 5, 7), '3A.1': ('I', 320, 5, 7), '7A.1': ('II', 135, 5, 7)}
NAME = {'A&N Islands': 'Andaman & Nicobar Islands', 'A & N Islands': 'Andaman & Nicobar Islands', 'Delhi': 'NCT of Delhi', 'D&N Haveli and Daman & Diu': 'Dadra & Nagar Haveli and Daman & Diu', 'D&N Haveli and Daman and Diu': 'Dadra & Nagar Haveli and Daman & Diu',
        'DNH and Daman & Diu': 'Dadra & Nagar Haveli and Daman & Diu', 'Jammu & Kashmir': 'Jammu & Kashmir', 'TOTAL ALL INDIA': 'India', 'TOTAL (ALL INDIA)': 'India'}
NUM = re.compile(r'^-?[\d,]*\.?\d+$')


def rows_of(page):
    """Yield (label, {column number: text}) for each printed row of a state-wise table page."""
    W = page.extract_words(keep_blank_chars=False)
    marks = sorted([((w['x0'] + w['x1']) / 2, int(w['text'][1:-1]), w['top']) for w in W if re.fullmatch(r'\[\d+\]', w['text'])], key=lambda m: m[0])
    if len(marks) < 4:
        return
    top = max(m[2] for m in marks)
    x_state = next((m[0] for m in marks if m[1] == 2), 0)
    # group words into printed lines: a word joins the line whose first word sits within 4 points vertically
    lines = []
    for w in sorted((w for w in W if w['top'] > top + 3), key=lambda w: w['top']):
        if lines and abs(w['top'] - lines[-1][0]) <= 4:
            lines[-1][1].append(w)
        else:
            lines.append([w['top'], [w]])
    out, prefix = [], ''
    for _, ws in lines:
        ws.sort(key=lambda w: w['x0'])
        name = [w['text'] for w in ws if not NUM.match(w['text']) and w['text'] not in ('-', '–')]
        label = re.sub(r'^\d+\s+', '', ' '.join(name)).strip()
        label = re.sub(r'^\d+$', '', label)
        cells = {}
        for w in ws:
            if NUM.match(w['text']) and w['x0'] > x_state - 20:
                c = (w['x0'] + w['x1']) / 2
                cells[min(marks, key=lambda m: abs(m[0] - c))[1]] = w['text']
        if cells:
            out.append([(prefix + ' ' + label).strip(), cells]); prefix = ''
        elif re.search(r'(\band|&)$', label):
            prefix = label  # first half of a name printed on two lines, e.g. 'D&N Haveli and' / 'Daman & Diu'
        elif label and out and not label.isupper() and not label.startswith(('STATES', 'UNION', 'Note', 'Source')):
            out[-1][0] = (out[-1][0] + ' ' + label).strip()  # a name printed on two lines
    for label, cells in out:
        if label:
            yield label, cells


def find_pages(pdf, code, start):
    hits = []
    for i in range(start, len(pdf.pages)):
        t = (pdf.pages[i].extract_text() or '')
        if re.search(r'TABLE\s+' + re.escape(code) + r'\b', t) and '[1]' in t:
            hits.append(i)
        elif hits:
            break
    return hits


def main():
    out = []
    for code, (vol, start, ccol, rcol) in TABLES.items():
        pdf = pdfplumber.open(VOL[vol])
        pages = find_pages(pdf, code, start)
        if not pages:
            print('not found:', code); continue
        n = 0
        for i in pages:
            page = pdf.pages[i]
            text = page.extract_text() or ''
            for label, cells in rows_of(page):
                if label.upper().startswith('TOTAL') and 'ALL INDIA' not in label.upper():
                    continue
                st = NAME.get(label, NAME.get(label.upper(), label))
                if rcol in cells:
                    out.append({'table': code, 'state': st, 'cases_2024': cells.get(ccol, '').replace(',', ''), 'rate_2024': cells[rcol].replace(',', ''), 'page': i + 1})
                    n += 1
        print(code, 'pages', [p + 1 for p in pages], 'rows', n)
    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['table', 'state', 'cases_2024', 'rate_2024', 'page'])
        w.writeheader(); w.writerows(out)
    print(len(out), 'rows ->', OUT.name)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

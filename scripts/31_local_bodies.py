"""Local bodies: money of gram panchayats and municipal corporations, by state, from two RBI reports the user downloaded by hand.

In:  D:/Sansad/RBI/RBI_panchayati raj institutionds/*APPENDIXI*.XLSX   (RBI, Panchayati Raj Institutions report, Appendix I and II:
     receipts and spending per gram panchayat, 2022-23 to 2024-25; a balanced panel of 2.25 lakh gram panchayats; MoPR data)
     D:/Sansad/RBI/Report on Municipal Finances/0[138]STATEMENTS*.XLSX  (RBI, Report on Municipal Finances, November 2024,
     Statements 1, 3 and 8; municipal corporations only, not smaller municipalities)
Out: data/local_bodies.csv, same columns as dashboard/state_infra.csv (state, measure, year, value, unit, source);
     11_build_site.py adds it to the Development figures.

Run with: python -I 31_local_bodies.py   (it reads downloaded files)
"""
import csv, glob, re
from pathlib import Path
import openpyxl

R = Path(__file__).resolve().parent.parent
RBI = Path('D:/Sansad/RBI')
OUT = R / 'data' / 'local_bodies.csv'
GP_SRC = 'RBI, Report on Panchayati Raj Institutions, Appendix {t} (MoPR data; RBI staff estimates)'
MC_SRC = 'RBI, Report on Municipal Finances, November 2024, Statement {t}'

FIX = {'Jammu And Kashmir': 'Jammu & Kashmir', 'Delhi': 'NCT of Delhi', 'Nct Of Delhi': 'NCT of Delhi', 'Andaman And Nicobar Islands': 'Andaman & Nicobar Islands',
       'Dadra And Nagar Haveli And Daman And Diu': 'Dadra & Nagar Haveli and Daman & Diu', 'Puducherry': 'Puducherry', 'Keralam': 'Kerala'}
def sname(s):
    s = re.sub(r'^\d+\.\s*', '', str(s)).strip().title().replace(' And ', ' and ')
    t = s.replace(' and ', ' And ')
    return FIX.get(t, s)

def num(v):
    if v is None: return None
    if isinstance(v, (int, float)): return float(v)
    v = str(v).strip().replace(',', '')
    try: return float(v)
    except ValueError: return None

def sheets(f):
    # the panchayat workbooks hold two sheets of two states each; the municipal statements one sheet
    return [[list(r) for r in ws.iter_rows(values_only=True)] for ws in openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets]
def rows(f):
    return sheets(f)[0]

out = []
def add(st, m, y, v, unit, src):
    if v is not None: out.append({'state': st, 'measure': m, 'year': y, 'value': round(v, 2), 'unit': unit, 'source': src})

# ---- gram panchayats: Appendix I (receipts) and II (spending), each split over 7 files, 2 states per file, 3 years per state ----
YRS = ['2022-23', '2023-24', '2024-25']
def gp(kind):
    got = {}
    for f in sorted(glob.glob(str(RBI / 'RBI_panchayati raj institutionds' / f'*APPENDIX{kind}1*.XLSX'))):
      for sh in sheets(f):
        R_ = [r[1:] for r in sh]   # column A is empty
        hi = next(i for i, r in enumerate(R_) if r and str(r[0] or '').strip() == 'Item')
        head = R_[hi]
        cols = [(j, sname(c) if str(c).strip() != 'All-India' else 'India') for j, c in enumerate(head) if j and c not in (None, '')]
        for r in R_[hi + 3:]:
            if not r or r[0] in (None, ''): continue
            item = str(r[0]).strip()
            for j, st in cols:
                for k, y in enumerate(YRS):
                    v = num(r[j + k]) if j + k < len(r) else None
                    got.setdefault(st, {}).setdefault(item, {})[y] = v
    return got
REC, EXP = gp('I'), gp('II')
for st, d in REC.items():
    tot = d.get('TOTAL RECEIPTS (I+II+III)', {}); own = d.get('I. Own Source Revenue (A+B)', {})
    cen = d.get('1. Grants from Centre', {})
    for y in YRS:
        t = tot.get(y)
        if not t: continue
        add(st, 'gp_receipts', y, t / 1e5, '₹ lakh of receipts per gram panchayat', GP_SRC.format(t='I'))
        if own.get(y) is not None: add(st, 'gp_own', y, 100 * own[y] / t, 'own revenue, % of a gram panchayat’s receipts', GP_SRC.format(t='I'))
        if cen.get(y) is not None: add(st, 'gp_centre', y, 100 * cen[y] / t, 'grants from the Centre, % of receipts', GP_SRC.format(t='I'))
for st, d in EXP.items():
    tot = next((v for k, v in d.items() if k.startswith('Total Expenditure')), {})
    for y in YRS:
        if tot.get(y): add(st, 'gp_spend', y, tot[y] / 1e5, '₹ lakh spent per gram panchayat', GP_SRC.format(t='II'))

# funding mix and spending mix, as shares of the totals (all three years)
def item(d, pre):
    return next((v for k, v in d.items() if re.sub(r'\s+', ' ', k).startswith(pre)), {})
for st, d in REC.items():
    tot = d.get('TOTAL RECEIPTS (I+II+III)', {}); sg = item(d, '2. Grants from State')
    for y in YRS:
        if tot.get(y) and sg.get(y) is not None: add(st, 'gp_statesh', y, 100 * sg[y] / tot[y], 'Grants from State, % of Total Receipts', GP_SRC.format(t='I'))
HEADS = [('gp_sp_water', '26. Water Supply and Sanitation'), ('gp_sp_pr', '15. Panchayati Raj Programmes'), ('gp_sp_trans', '24. Transportation'),
         ('gp_sp_elec', '19. Rural Electrification'), ('gp_sp_welfare', '21. Social Security and Welfare')]
for st, d in EXP.items():
    tot = next((v for k, v in d.items() if k.startswith('Total Expenditure')), {})
    for m, pre in HEADS:
        h = item(d, pre)
        for y in YRS:
            if tot.get(y): add(st, m, y, 100 * (h.get(y) or 0) / tot[y], f'{pre[4:] if pre[2] == " " else pre[3:]}, % of Total Expenditure', GP_SRC.format(t='II'))

# ---- municipal corporations: Statement 1 (revenue receipts), 3 (own revenue ratio), 8 (capital outlay); 2021-22 is the latest year of accounts ----
MY = ['2019-20', '2020-21', '2021-22', '2022-23', '2023-24']
def stmt(n):
    f = glob.glob(str(RBI / 'Report on Municipal Finances' / f'0{n}STATEMENTS*.XLSX'))[0]
    res = {}
    for r in rows(f):
        c = [x for x in r if x is not None]
        if not c or not isinstance(c[0], str) or not (re.match(r'^\d+\.\s', c[0]) or c[0].strip() == 'Total'): continue
        st = 'India' if c[0].strip() == 'Total' else sname(c[0])
        res[st] = [num(x) for x in c[1:]]
    return res
S1, S3, S8 = stmt(1), stmt(3), stmt(8)
for st, v in S1.items():
    for k, y in enumerate(MY):
        add(st, 'mc_rev_gsdp', y, v[5 + k] if len(v) > 5 + k else None, 'municipal corporations’ revenue receipts, % of GSDP', MC_SRC.format(t='1'))
for st, v in S8.items():
    for k, y in enumerate(MY):
        add(st, 'mc_cap_gsdp', y, v[5 + k] if len(v) > 5 + k else None, 'municipal corporations’ capital outlay, % of GSDP', MC_SRC.format(t='8'))
for st, v in S3.items():
    for k, y in enumerate(MY):
        x = v[k] if len(v) > k else None
        add(st, 'mc_own', y, None if x is None else 100 * x, 'own revenue, % of municipal corporations’ revenue receipts', MC_SRC.format(t='3'))

S4, S5, S7 = stmt(4), stmt(5), stmt(7)
for st, v in S3.items():
    for k, y in enumerate(MY):
        a, b = (v[5 + k] if len(v) > 5 + k else None), (v[10 + k] if len(v) > 10 + k else None)
        add(st, 'mc_owntax', y, None if a is None else 100 * a, 'Own Tax Revenue / Revenue Receipts', MC_SRC.format(t='3'))
        add(st, 'mc_ownnontax', y, None if b is None else 100 * b, 'Own Non-Tax Revenue / Revenue Receipts', MC_SRC.format(t='3'))
for st, v in S5.items():
    e = S4.get(st)
    for k, y in enumerate(MY):
        if e and len(e) > k and e[k] and v[k] is not None:
            add(st, 'mc_estab', y, 100 * v[k] / e[k], 'Establishment Expenditure, % of Revenue Expenditure', MC_SRC.format(t='5 and 4'))
for st, v in S7.items():
    for k, y in enumerate(MY):
        add(st, 'mc_om', y, v[5 + k] if len(v) > 5 + k else None, 'Operational and Maintenance Expenditure, % of Revenue Expenditure', MC_SRC.format(t='7'))

with OUT.open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, ['state', 'measure', 'year', 'value', 'unit', 'source']); w.writeheader(); w.writerows(out)
by = {}
for o in out: by.setdefault(o['measure'], set()).add(o['state'])
print(len(out), 'rows ->', OUT.name, {k: len(v) for k, v in by.items()})
print('states:', sorted({o['state'] for o in out}))

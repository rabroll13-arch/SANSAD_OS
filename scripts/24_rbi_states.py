"""State economy from the RBI Handbook of Statistics on Indian Economy (one edition's Excel tables, downloaded by hand).
Reads the state-wise tables and writes dashboard/state_economy.csv, one row per state, year and measure:
  nsdp            Net State Domestic Product, Rs crore            (Table 5 current prices, Table 6 constant prices)
  per_capita_nsdp Per capita Net State Domestic Product, Rs       (Table 9 current, Table 10 constant)
  nsva            Net State Value Added by economic activity, Rs crore, one row per sector (Table 7 current, Table 8 constant)
Each figure keeps its base year: figures on different bases are not comparable and are never joined into one series.
Blank cells in RBI's tables ('-', '.') are left out, not set to zero.
Usage: python -I scripts/24_rbi_states.py [folder with the edition's .XLSX files]   (default D:/Sansad/RBI/handbook/2026)"""
import re
import sys
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r'D:/Sansad/RBI/handbook/2026')
EDITION = '2025-26'
PAGE = 'https://rbi.org.in/Scripts/AnnualPublications.aspx?head=Handbook%20of%20Statistics%20on%20Indian%20Economy'
TABLES = {5: ('nsdp', 'current'), 6: ('nsdp', 'constant'), 9: ('per_capita_nsdp', 'current'), 10: ('per_capita_nsdp', 'constant'),
          7: ('nsva', 'current'), 8: ('nsva', 'constant')}
UNIT = {'nsdp': 'Rs crore', 'per_capita_nsdp': 'Rs', 'nsva': 'Rs crore'}
# the spellings used in dashboard/seats.csv
NAME = {'Delhi': 'NCT of Delhi', 'Jammu And Kashmir': 'Jammu & Kashmir', 'All- India Per Capita Nni': 'India', 'All-India Per Capita Nni': 'India',
        'All India': 'India', 'All-India': 'India', 'Andaman & Nicobar': 'Andaman & Nicobar Islands'}
YEAR = re.compile(r'\d{4}-\d{2}')


def state_name(s):
    s = re.sub(r'\s+', ' ', str(s)).strip().rstrip('*#@ ').strip()
    if s.isupper():
        s = s.title().replace(' And ', ' and ').replace(' Of ', ' of ')
    s = re.sub(r'\bAnd\b', 'and', s)
    s = NAME.get(s, NAME.get(s.title(), s))
    return 'Jammu & Kashmir' if s == 'Jammu and Kashmir' else s


def base_of(text):
    m = re.search(r'Base(?: Year)?\s*:\s*(\d{4})\s*-\s*(\d{2,4})', str(text))
    return f'{m[1]}-{m[2][-2:]}' if m else None


def num(v):
    return pd.to_numeric(str(v).replace(',', '').strip(), errors='coerce')


def states_across(f, measure, prices, t):
    """Tables 5, 6, 9, 10: states across, years down, a 'Base' row before each base year's block."""
    out = []
    for s in pd.ExcelFile(f).sheet_names:
        df = pd.read_excel(f, sheet_name=s, header=None, dtype=object)
        hdr = df.index[df[1].astype(str).str.strip().isin(['Year', 'State / Union Territory'])][0]
        cols = {c: state_name(df.at[hdr, c]) for c in df.columns[2:] if pd.notna(df.at[hdr, c])}
        base = None
        for i in range(hdr + 1, len(df)):
            lab = str(df.at[i, 1]).strip()
            base = base_of(lab) or base
            if YEAR.fullmatch(lab):
                out += [dict(state=st, year=lab, base_year=base, measure=measure, sector='', prices=prices, value=num(df.at[i, c]), table=t)
                        for c, st in cols.items()]
    return out


def sectors_across(f, measure, prices, t):
    """Tables 7, 8: sectors across; a state's name, then its years down."""
    out = []
    for s in pd.ExcelFile(f).sheet_names:
        df = pd.read_excel(f, sheet_name=s, header=None, dtype=object)
        base = next((base_of(v) for v in df[1].head(6) if base_of(v)), None)
        hdr = df.index[df[1].astype(str).str.contains('State / Union Territory', na=False)][0]
        cols = {c: re.sub(r'\s+', ' ', str(df.at[hdr, c])).strip() for c in df.columns[2:] if pd.notna(df.at[hdr, c])}
        st = None
        for i in range(hdr + 2, len(df)):
            lab = str(df.at[i, 1]).strip()
            if lab in ('nan', '') or lab.startswith('(Contin'):
                continue
            if re.match(r'^(Note|Source|\d+\.)', lab):
                break
            if YEAR.fullmatch(lab):
                out += [dict(state=st, year=lab, base_year=base, measure=measure, sector=sec, prices=prices, value=num(df.at[i, c]), table=t)
                        for c, sec in cols.items()]
            elif not re.search(r'\d', lab):
                st = state_name(lab)
    return out


rows, found = [], []
for t, (measure, prices) in TABLES.items():
    f = next(iter(sorted(SRC.glob(f'T{t:03d} - *.xlsx')) + sorted(SRC.glob(f'{t}T_*.XLSX'))), None)   # renamed 'T006 - Title.xlsx', or RBI's own name
    if f is None:
        print(f'Table {t} ({measure}, {prices} prices): not downloaded, skipped')
        continue
    found.append(t)
    rows += (sectors_across if measure == 'nsva' else states_across)(f, measure, prices, t)

D = pd.DataFrame(rows).dropna(subset=['value'])
D.loc[D.sector.str.match(r'(?i)total'), 'sector'] = 'Total'

# checks: each state's sectors add up to its printed total (within rounding), and the 2011-12 base year's
# current and constant per capita figures are the same (that is what 'base year' means)
n = D[D.measure == 'nsva']
g = n.pivot_table(index=['state', 'year', 'prices'], columns='sector', values='value')
gap = (g.drop(columns='Total').sum(axis=1, min_count=1) - g.Total).abs()
print(f'sector sums vs total: {len(gap)} state-years, largest gap {gap.max():.0f} crore', '' if gap.max() <= 50 else gap.sort_values().tail(5).to_string())
p = D[(D.measure == 'per_capita_nsdp') & (D.year == '2011-12') & (D.base_year == '2011-12')].pivot_table(index='state', columns='prices', values='value')
print('2011-12 per capita, current = constant for', int((p.current == p.constant).sum()), 'of', len(p))
D['unit'] = D.measure.map(UNIT)
D['source'] = 'RBI Handbook of Statistics on Indian Economy ' + EDITION + ', Table ' + D.table.astype(str)
# the RBI page (PAGE) is cited once in the dataset's description, not on every row
D['value'] = D.value.round(2)
D = D.drop(columns='table').sort_values(['state', 'measure', 'prices', 'base_year', 'year', 'sector'])

dup = D.duplicated(['state', 'year', 'base_year', 'measure', 'sector', 'prices']).sum()
assert dup == 0, f'{dup} duplicate rows'
known = set(pd.read_csv(R / 'dashboard' / 'seats.csv', usecols=['state']).state) | {'India'}
odd = sorted(set(D.state) - known)
print('state names not in seats.csv:', odd or 'none')
D.to_csv(R / 'dashboard' / 'state_economy.csv', index=False)
print(f'tables {found}: {len(D)} rows, {D.state.nunique()} states/UTs')
print(D.groupby(['measure', 'prices', 'base_year']).year.agg(['min', 'max', 'count']).to_string())

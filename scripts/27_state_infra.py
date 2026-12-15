"""Power, roads and industry by state, from the RBI Handbook of Statistics on Indian States 2025-26 (read by 26_rbi_hsis_pdf.py).
Writes dashboard/state_infra.csv, one row per state, measure and year:
  power_pc      Per capita availability of power, kWh                 (Table 134; CEA)
  power_avail   Availability of power, crore units (crore kWh)         (Table 135; CEA)
  power_req     Power requirement, crore units                         (Table 137; CEA)
  capacity      Installed capacity of power, MW                        (Table 136; CEA)
  road_km       Length of roads at end-March, km                       (Table 142; MoRTH)
  road_lakh     Road km per lakh people. People = NSDP / per capita NSDP for the year ending that March (Tables 23 and 19,
                current prices), i.e. the population behind RBI's own income figures. No official area figures are loaded yet,
                so road density by area (km per 100 sq km) is not shown.
  road_area     Road km per 100 sq km of area. Area: Census of India 2011, Table A-01 (D:/Sansad/Census/2011). States formed
                later are built from their 2011 districts: Telangana = Adilabad to Khammam (codes 532-541), Andhra Pradesh = the rest
                (the 2014 move of seven Khammam mandals to Andhra Pradesh is not reflected); Jammu & Kashmir = the sum of its 2011
                districts, which is the area India administers (the state total of 2,22,236 sq km includes areas not under India's
                administration); Ladakh = Leh and Kargil; Dadra & Nagar Haveli and Daman & Diu = the two former UTs together.
Industry (same handbook):
  factories     Number of factories (Table 116; Annual Survey of Industries, MoSPI)
  workers       Number of workers in factories (Table 122; ASI)
  workers_lakh  Factory workers per lakh people (people as for road_lakh, same year)
  mfg_share     Manufacturing's share of the state's gross value added, %, current prices (Tables 33 and 25)
  India figures for workers_lakh and mfg_share are the sums of the states with figures, so the benchmark covers the same states.
Social (same handbook): imr (Table 4, SRS), mmr (Table 5, SRS), life_exp (Table 7, SRS life tables, both sexes),
  unemp_rural / unemp_urban (Tables 8 and 9, PLFS, per 1,000, all persons), mpi_poor (Table 10, NITI Aayog MPI headcount, %),
  ger_sec / ger_mid (Table 1, UDISE+ gross enrolment ratio, classes IX-XII and VI-VIII; the table prints one school year per page).
Budgets (same handbook), each as % of GSDP at current prices (Table 21): gfd_gsdp (Table 160 gross fiscal deficit),
  capex_gsdp (Table 170 capital outlay: spending on building assets; Table 169 also counts loans and debt repayment), social_gsdp (Table 171 social sector expenditure; also social_pc, Rs per person),
  debt_gsdp (Table 172 outstanding liabilities at end-March, set against GSDP of the year ending then). India = sum of the states.
Crime (NCRB, Crime in India 2024, via data/ncrb_2024.csv from 28_ncrb_crime.py): crime_rate (IPC/BNS + SLL per lakh people),
  crime_women (per lakh women), crime_sc (per lakh SC population, Census 2011; left out where fewer than 20 cases).
Usage: python -I scripts/27_state_infra.py"""
import csv
from pathlib import Path
import openpyxl

R = Path(__file__).resolve().parent.parent
SRC, OUT = R / 'data' / 'rbi_hsis_2026.csv', R / 'dashboard' / 'state_infra.csv'
CEA, MORTH = 'RBI Handbook of Statistics on Indian States 2025-26, Table {t} (Central Electricity Authority)', \
    'RBI Handbook of Statistics on Indian States 2025-26, Table {t} (Ministry of Road Transport and Highways)'
ASI = 'RBI Handbook of Statistics on Indian States 2025-26, Table {t} (Annual Survey of Industries, MoSPI)'
TABLES = {'116': ('factories', 'factories', ASI), '122': ('workers', 'workers', ASI), '134': ('power_pc', 'kWh', CEA), '135': ('power_avail', 'crore units', CEA), '137': ('power_req', 'crore units', CEA),
          '136': ('capacity', 'MW', CEA), '142': ('road_km', 'km', MORTH)}
CENSUS = Path(r'D:/Sansad/Census/2011/A-1_NO_OF_VILLAGES_TOWNS_HOUSEHOLDS_POPULATION_AND_AREA.xlsx')
CNAME = {'Jammu & Kashmir': 'Jammu & Kashmir', 'Nct of Delhi': 'NCT of Delhi', 'Andaman & Nicobar Islands': 'Andaman & Nicobar Islands'}


def areas():
    """State areas in sq km from Census 2011 A-01 (Total rows), with the later states rebuilt from 2011 districts."""
    ws = openpyxl.load_workbook(CENSUS, read_only=True, data_only=True).worksheets[0]
    st, dist = {}, {}
    for r in ws.iter_rows(min_row=5, values_only=True):
        if r[5] != 'Total' or r[13] is None:
            continue
        if r[3] == 'STATE':
            n = str(r[4]).replace('@', '').replace('&', ' & ').replace('$', '').strip()
            n = ' '.join(n.split()).title().replace(' And ', ' and ').replace(' Of ', ' of ')
            st[CNAME.get(n, n)] = float(r[13])
        elif r[3] == 'DISTRICT':
            dist[(r[0], r[1])] = float(r[13])
    tel = sum(v for (s, d), v in dist.items() if s == '28' and 532 <= int(d) <= 541)
    ap = sum(v for (s, d), v in dist.items() if s == '28') - tel
    lad = dist[('01', '003')] + dist[('01', '004')]
    jk = sum(v for (s, d), v in dist.items() if s == '01')
    st.update({'Telangana': tel, 'Andhra Pradesh': ap, 'Jammu & Kashmir': jk, 'Ladakh': lad,
               'Dadra & Nagar Haveli and Daman & Diu': st.get('Dadra & Nagar Haveli', 0) + st.get('Daman & Diu', 0)})
    return st


SKIP = {'All States and UTs', 'Others', 'Dadra & Nagar Haveli', 'Daman & Diu'}  # merged in 2020; RBI's older rows for them stop there


def main():
    rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
    out = []
    for r in rows:
        if r['table'] in TABLES and r['state'] not in SKIP and r['value']:
            m, unit, src = TABLES[r['table']]
            out.append({'state': r['state'], 'measure': m, 'year': r['column'], 'value': float(r['value']), 'unit': unit, 'source': src.format(t=r['table'])})
    # people behind RBI's income figures: NSDP (Rs lakh) / per capita NSDP (Rs), current prices, 2011-12 base
    nsdp = {(r['state'], r['column']): float(r['value']) for r in rows if r['table'] == '23' and r['value']}
    pc = {(r['state'], r['column']): float(r['value']) for r in rows if r['table'] == '19' and r['value']}
    for r in [o for o in out if o['measure'] == 'road_km']:
        fy = f"{int(r['year']) - 1}-{r['year'][2:]}"  # roads at end-March 2022 -> people in 2021-22
        k = (r['state'], fy)
        if k in nsdp and k in pc and pc[k] > 0:
            people = nsdp[k] * 1e5 / pc[k]
            out.append({'state': r['state'], 'measure': 'road_lakh', 'year': r['year'], 'value': round(r['value'] / people * 1e5, 1), 'unit': 'km per lakh people',
                        'source': r['source'] + f'; people from Tables 23 and 19 ({fy})'})
    # roads per 100 sq km of area
    A = areas()
    for r in [o for o in out if o['measure'] == 'road_km']:
        if r['state'] in A and r['state'] != 'India':
            out.append({'state': r['state'], 'measure': 'road_area', 'year': r['year'], 'value': round(r['value'] / A[r['state']] * 100, 1), 'unit': 'km per 100 sq km',
                        'source': r['source'] + '; area: Census of India 2011, Table A-01'})
    missing = sorted({o['state'] for o in out if o['measure'] == 'road_km'} - set(A) - {'India'})
    if missing:
        print('no Census area for:', missing)
    for y in sorted({o['year'] for o in out if o['measure'] == 'road_area'}):
        ra = [o for o in out if o['measure'] == 'road_area' and o['year'] == y]
        km = sum(o['value'] * A[o['state']] / 100 for o in ra)
        out.append({'state': 'India', 'measure': 'road_area', 'year': y, 'value': round(km / sum(A[o['state']] for o in ra) * 100, 1), 'unit': 'km per 100 sq km',
                    'source': f'Sum of the {len(ra)} states and UTs with figures'})
    # India: road km of the states above over their people, so the benchmark covers the same states
    for y in sorted({o['year'] for o in out if o['measure'] == 'road_lakh'}):
        rl = [o for o in out if o['measure'] == 'road_lakh' and o['year'] == y]
        km = sum(o2['value'] for o in rl for o2 in out if o2['measure'] == 'road_km' and o2['year'] == y and o2['state'] == o['state'])
        people = sum(o2['value'] / o['value'] * 1e5 for o in rl for o2 in out if o2['measure'] == 'road_km' and o2['year'] == y and o2['state'] == o['state'])
        out.append({'state': 'India', 'measure': 'road_lakh', 'year': y, 'value': round(km / people * 1e5, 1), 'unit': 'km per lakh people',
                    'source': f'Sum of the {len(rl)} states and UTs with figures'})
    # industry: workers per lakh people, and manufacturing's share of the economy
    def people(st, fy):
        k = (st, fy)
        return nsdp[k] * 1e5 / pc[k] if k in nsdp and k in pc and pc[k] > 0 else None
    tw = {}
    for r in [o for o in out if o['measure'] == 'workers' and o['state'] != 'India']:
        p = people(r['state'], r['year'])
        if p:
            out.append({'state': r['state'], 'measure': 'workers_lakh', 'year': r['year'], 'value': round(r['value'] / p * 1e5, 1), 'unit': 'factory workers per lakh people',
                        'source': r['source'] + f"; people from Tables 23 and 19 ({r['year']})"})
            a = tw.setdefault(r['year'], [0, 0, 0]); a[0] += r['value']; a[1] += p; a[2] += 1
    for y, (w, p, n) in tw.items():
        out.append({'state': 'India', 'measure': 'workers_lakh', 'year': y, 'value': round(w / p * 1e5, 1), 'unit': 'factory workers per lakh people', 'source': f'Sum of the {n} states and UTs with figures'})
    gsva = {(r['state'], r['column']): float(r['value']) for r in rows if r['table'] == '25' and r['value']}
    mfg = {(r['state'], r['column']): float(r['value']) for r in rows if r['table'] == '33' and r['value']}
    tm = {}
    for (st, y), v in mfg.items():
        if (st, y) in gsva and gsva[(st, y)] > 0 and st not in SKIP:
            out.append({'state': st, 'measure': 'mfg_share', 'year': y, 'value': round(100 * v / gsva[(st, y)], 1), 'unit': '% of gross value added',
                        'source': 'RBI Handbook of Statistics on Indian States 2025-26, Tables 33 and 25 (current prices, 2011-12 base)'})
            a = tm.setdefault(y, [0, 0, 0]); a[0] += v; a[1] += gsva[(st, y)]; a[2] += 1
    for y, (m, g, n) in tm.items():
        out.append({'state': 'India', 'measure': 'mfg_share', 'year': y, 'value': round(100 * m / g, 1), 'unit': '% of gross value added', 'source': f'Sum of the {n} states and UTs with figures'})
    # social (same handbook): health, jobs, poverty, school enrolment. Year = the column RBI prints.
    def add(t, m, unit, src, pick=lambda r: True, year=lambda r: r['column']):
        for r in rows:
            if r['table'] == t and r['value'] and r['state'] not in SKIP and pick(r):
                out.append({'state': r['state'], 'measure': m, 'year': year(r), 'value': float(r['value']), 'unit': unit,
                            'source': f'RBI Handbook of Statistics on Indian States 2025-26, Table {t} ({src})'})
    add('4', 'imr', 'infant deaths per 1,000 live births', 'Sample Registration System')
    add('5', 'mmr', 'maternal deaths per 1,00,000 live births', 'Sample Registration System')
    add('7', 'life_exp', 'years at birth', 'SRS Abridged Life Tables', lambda r: r['column'].split(' / ')[1:2] == ['Total'], lambda r: r['column'].split(' / ')[0])
    add('8', 'unemp_rural', 'per 1,000 in the labour force, rural', 'PLFS, usual status adjusted', lambda r: r['qualifier'].endswith('Rural Overall'))
    add('9', 'unemp_urban', 'per 1,000 in the labour force, urban', 'PLFS, usual status adjusted', lambda r: r['qualifier'].endswith('Urban Overall'))
    add('10', 'mpi_poor', '% of people multidimensionally poor', 'NITI Aayog, National Multidimensional Poverty Index', lambda r: 'Headcount' in r['column'],
        lambda r: r['column'].split('(')[1].split(')')[0])
    GER_YEAR = {'17': '2023-24', '18': '2024-25', '19': '2025-26'}  # one school year per page
    for lvl, m in (('Secondary', 'ger_sec'), ('Middle', 'ger_mid')):
        add('1', m, f'gross enrolment ratio, {lvl.lower()} classes, %', 'UDISE+', lambda r, lvl=lvl: r['column'].startswith(lvl) and r['column'].endswith('/ Total'),
            lambda r: GER_YEAR[r['page']])
    # state budgets, as % of GSDP (Table 21, current prices, Rs lakh -> Rs crore). Years: RBI marks the latest as (A) accounts,
    # (RE) revised and (BE) budget estimates; the suffix is dropped from the year and kept in 'unit'.
    gsdp = {(r['state'], r['column']): float(r['value']) / 100 for r in rows if r['table'] == '21' and r['value']}
    FIN = 'RBI Handbook of Statistics on Indian States 2025-26, Table {t} (state budgets); GSDP from Table 21'
    def fin(t, m, what):
        tot = {}
        for r in rows:
            if r['table'] != t or not r['value'] or r['state'] in SKIP:
                continue
            y, kind = (r['column'].split(' ') + [''])[:2]
            if (r['state'], y) in gsdp and gsdp[(r['state'], y)] > 0:
                v = float(r['value'])
                out.append({'state': r['state'], 'measure': m, 'year': y, 'value': round(100 * v / gsdp[(r['state'], y)], 2),
                            'unit': f'{what}, % of GSDP {kind}'.strip(), 'source': FIN.format(t=t)})
                a = tot.setdefault(y, [0, 0, 0, kind]); a[0] += v; a[1] += gsdp[(r['state'], y)]; a[2] += 1
                if m == 'social_gsdp' and people(r['state'], y):
                    out.append({'state': r['state'], 'measure': 'social_pc', 'year': y, 'value': round(v * 1e7 / people(r['state'], y)),
                                'unit': f'social sector spending, Rs per person {kind}'.strip(), 'source': FIN.format(t=t) + '; people from Tables 23 and 19'})
        for y, (v, g, n, kind) in tot.items():
            out.append({'state': 'India', 'measure': m, 'year': y, 'value': round(100 * v / g, 2), 'unit': f'{what}, % of GSDP {kind}'.strip(),
                        'source': f'Sum of the {n} states with figures'})
    fin('160', 'gfd_gsdp', 'gross fiscal deficit')
    fin('170', 'capex_gsdp', 'capital outlay')  # Table 169 'capital expenditure' also counts loans and debt repayment
    fin('171', 'social_gsdp', 'social sector expenditure')
    # India per person: total social spending of the states with a per-person figure over their people
    sp = {}
    for o in [o for o in out if o['measure'] == 'social_pc']:
        spend = next(float(r['value']) for r in rows if r['table'] == '171' and r['state'] == o['state'] and r['column'].split(' ')[0] == o['year'] and r['value'])
        a = sp.setdefault(o['year'], [0, 0, 0]); a[0] += spend * 1e7; a[1] += people(o['state'], o['year']); a[2] += 1
    for y, (v, ppl, n) in sp.items():
        out.append({'state': 'India', 'measure': 'social_pc', 'year': y, 'value': round(v / ppl), 'unit': 'social sector spending, Rs per person', 'source': f'Sum of the {n} states with figures'})
    # debt: Table 172 prints one year per two pages (end-March 2016 on pages 401-402 ... 2026 on 421-422); total outstanding liabilities
    dtot = {}
    for r in rows:
        if r['table'] == '172' and r['column'].startswith('Outstanding Liabilities') and r['value'] and r['state'] not in SKIP and r['state']:
            end = 2016 + (int(r['page']) - 401) // 2
            y = f'{end - 1}-{str(end)[2:]}'
            if (r['state'], y) in gsdp and gsdp[(r['state'], y)] > 0:
                v = float(r['value'])
                out.append({'state': r['state'], 'measure': 'debt_gsdp', 'year': y, 'value': round(100 * v / gsdp[(r['state'], y)], 1),
                            'unit': f'outstanding liabilities at end-March {end}, % of GSDP', 'source': FIN.format(t='172')})
                a = dtot.setdefault(y, [0, 0, 0]); a[0] += v; a[1] += gsdp[(r['state'], y)]; a[2] += 1
    for y, (v, g, n) in dtot.items():
        out.append({'state': 'India', 'measure': 'debt_gsdp', 'year': y, 'value': round(100 * v / g, 1), 'unit': 'outstanding liabilities, % of GSDP',
                    'source': f'Sum of the {n} states with figures'})
    # crime, from NCRB Crime in India 2024 (data/ncrb_2024.csv, made by 28_ncrb_crime.py). Rates are per lakh people (women, SC people).
    nc = list(csv.DictReader(open(R / 'data' / 'ncrb_2024.csv', encoding='utf-8')))
    NCRB = 'NCRB, Crime in India 2024, Table {t}'
    tot = {}
    for r in nc:
        if r['table'] in ('1A.1', '1A.2') and r['rate_2024']:
            tot.setdefault(r['state'], []).append(float(r['rate_2024']))
    for st, v in tot.items():
        if len(v) == 2:  # IPC/BNS + SLL: same population, so the rates add up
            out.append({'state': st, 'measure': 'crime_rate', 'year': '2024', 'value': round(sum(v), 1), 'unit': 'cognizable crimes per lakh people', 'source': NCRB.format(t='1A.1 and 1A.2')})
    for r in nc:
        if r['table'] == '3A.1' and r['rate_2024']:
            out.append({'state': r['state'], 'measure': 'crime_women', 'year': '2024', 'value': float(r['rate_2024']), 'unit': 'crimes against women per lakh women', 'source': NCRB.format(t='3A.1')})
        if r['table'] == '7A.1' and r['rate_2024'] and r['cases_2024'] and int(r['cases_2024']) >= 20:  # a handful of cases over a tiny SC population gives a meaningless rate
            out.append({'state': r['state'], 'measure': 'crime_sc', 'year': '2024', 'value': float(r['rate_2024']), 'unit': 'crimes against SCs per lakh SC population (Census 2011)', 'source': NCRB.format(t='7A.1')})
    with OUT.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, ['state', 'measure', 'year', 'value', 'unit', 'source'])
        w.writeheader(); w.writerows(out)
    by = {}
    for o in out:
        by.setdefault(o['measure'], set()).add(o['state'])
    print(f'{len(out)} rows -> {OUT.name}; states per measure:', {k: len(v) for k, v in by.items()})


if __name__ == '__main__':
    main()

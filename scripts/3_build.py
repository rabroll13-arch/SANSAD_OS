"""Parse downloaded ECI workbooks -> SQLite + CSV + Excel, then reconcile against ECI's own summary reports."""
import json, re, sqlite3, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openpyxl, pandas as pd
from lay import R, path

man = json.load(open(R / 'data/manifest.json', encoding='utf8'))
# Category 27 = West Bengal 2026 without AC-144; category 28 is the complete version and is used instead.


def rows(m):
    return [list(r) for r in openpyxl.load_workbook(path(m), data_only=True).worksheets[0].iter_rows(values_only=True)]


def find(cat, pat):
    return next(m for m in man if m['category_id'] == cat and re.search(pat, m['title'], re.I))


def num(v):
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str) and re.fullmatch(r'-?\d+(\.\d+)?', v.strip()):
        return float(v)
    return None


def iz(v):
    return int(num(v)) if num(v) is not None else None


def clean(s):
    return re.sub(r'\s+', ' ', str(s)).strip() if s is not None else None


def split_res(name):
    name = clean(name)
    m = re.search(r'\((SC|ST|BL|SANGHA)\)\s*$', name, re.I)
    return (clean(name[:m.start()]), m[1].upper()) if m else (name, 'GEN')


def tc(s):
    return re.sub(r"[A-Za-z]+('[A-Za-z]+)?", lambda m: m[0].capitalize(), s) if s.isupper() else s


def G(g):
    return {'M': 'Male', 'F': 'Female'}.get(g.strip().upper()[:1], 'Third gender') if g else None


def CATG(c):
    c = (c or '').strip().upper()
    return {'GENERAL': 'GEN', 'GEN.': 'GEN'}.get(c, c or None)


def pk(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())


# full party name -> abbreviation, from ECI's own party lists
P, PARTY_FULL = {}, {}
for m in man:
    if re.search(r'List of Political Parties', m['title'], re.I):
        for r in rows(m):
            if m['category_id'] == 1:
                if isinstance(r[0], (int, float)):
                    P.setdefault(pk(r[4]), clean(r[2]))
                    PARTY_FULL[clean(r[2])] = clean(r[4])
            elif num(r[0]) is not None and r[1] and r[2]:
                P.setdefault(pk(r[2]), clean(r[1]))
                PARTY_FULL.setdefault(clean(r[1]), clean(r[2]))
P['independent'] = 'IND'
P['noneoftheabove'] = P['nota'] = 'NOTA'
PARTY_FULL['IND'] = 'Independent'

E, C, K, issues = [], [], [], []


def add_el(eid, typ, name, state, year, cat):
    E.append(dict(election_id=eid, type=typ, name=name, state=state, year=year, source_category=cat))


# ---------- Lok Sabha 2024 ----------
eid = 'LS2024'
add_el(eid, 'Lok Sabha', 'Lok Sabha 2024', 'All India', 2024, 1)
key = {}
for r in rows(find(1, r'^13\.')):
    if isinstance(r[1], (int, float)) and r[2]:
        nm, res = split_res(r[2])
        st = clean(r[0])
        key[(st.lower(), pk(nm))] = (int(r[1]), tc(nm))
        C.append(dict(election_id=eid, state=st, no=int(r[1]), constituency=tc(nm), reservation=res, electors_m=r[4], electors_f=r[5],
                      electors_t=r[6], electors=r[7], voters_m=r[9], voters_f=r[10], voters_t=r[11], postal=r[14], voters=r[15],
                      polling_stations=r[3], uncontested=0))
for r in rows(find(1, r'^33\.')):
    if not r[2] or iz(r[12]) is None or clean(r[0]) == 'State Name':
        continue
    st = clean(r[0])
    nm, _ = split_res(r[1])
    if (st.lower(), pk(nm)) not in key:
        issues.append(f'LS: no match for {st}/{nm}')
        continue
    no, name = key[(st.lower(), pk(nm))]
    K.append(dict(election_id=eid, state=st, no=no, constituency=name, candidate=clean(r[2]), gender=G(r[3]), age=iz(r[4]), category=CATG(r[5]),
                  party=clean(r[6]), symbol=clean(r[7]), votes_general=iz(r[10]), votes_postal=iz(r[11]), votes=iz(r[12])))
C.append(dict(election_id=eid, state='Gujarat', no=24, constituency='Surat', reservation='GEN', electors_m=954646, electors_f=831563,
              electors_t=78, electors=1786287, polling_stations=1648, uncontested=1))
K.append(dict(election_id=eid, state='Gujarat', no=24, constituency='Surat', candidate='MUKESHKUMAR CHANDRAKAANT DALAL', gender='Male', party='BJP'))

# ---------- Lok Sabha 2019 and 2014: ECI's statistical reports, saved by hand (old.eci.gov.in disallows crawling) ----------
# The report zips are in raw/eci_archive; their spreadsheets were unpacked to raw/eci_archive/x/LS<year>. Read as data only:
# no macros run (xlrd and openpyxl do not execute anything). Checked against the reports' own totals further down.
ARCH = R / 'raw' / 'eci_archive' / 'x'


def xbook(p):
    p = str(p)
    if open(p, 'rb').read(2) == b'PK':   # some files named .xls are really .xlsx
        return [[list(r) for r in ws.iter_rows(values_only=True)] for ws in openpyxl.load_workbook(p, data_only=True, read_only=True).worksheets]
    import xlrd
    b = xlrd.open_workbook(p, ignore_workbook_corruption=True, logfile=open(os.devnull, 'w'))
    return [[[None if c.ctype in (0, 6) else c.value for c in s.row(i)] for i in range(s.nrows)] for s in b.sheets()]


def xone(yr, pat):
    f = [f for f in (ARCH / f'LS{yr}').iterdir() if f.suffix.lower() in ('.xls', '.xlsx') and re.match(pat, f.name, re.I)]
    assert len(f) == 1, (yr, pat, [x.name for x in f])
    return f[0]


STN = {'jammu & kashmir': 'Jammu and Kashmir', 'orissa': 'Odisha'}
LSA = {2019: dict(turn=r'13\. PC Wise Voters', res=r'33\. Constituency wise', win=r'4\. List Of Successful', summ=r'32\. Constituency Data',
                  hi=r'2\. Highlights', nat=r'20\. Performance of National', stp=r'21\. Performance of State', plist=r'3\. List Of Political'),
       2014: dict(names=r'Constituency\(PC\) wise summary', turn=r'PC wise Voters Turn', res=r'Constituency wise detailed', win=r'List of Successful', summ=r'Constituency data summary',
                  hi=r'HIGHLIGHTS', nat=r'Performance of National', stp=r'Performance of State', plist=r'List of Political Parties')}
LSARCH = {}
for yr, F in LSA.items():
    if not (ARCH / f'LS{yr}').is_dir():
        continue
    eid = f'LS{yr}'
    add_el(eid, 'Lok Sabha', f'Lok Sabha {yr}', 'All India', yr, -2)
    canon = {}   # one spelling per state: the turnout report's (other reports differ in case, e.g. 'Nct Of Delhi')
    sname = lambda s: canon.get(clean(s).lower()) or STN.get(clean(s).lower(), clean(s))
    ab, full = {}, {}   # this year's party list: full name <-> abbreviation
    # 2019's list gives 'CPIM' to two parties; the unrecognised one is told apart by its symbols
    SPLIT = {2019: {'CPIM': ('Hammer, Sickle and Star', 'CPI(ML)RS', 'Communist Party of India (Marxist-Leninist) Red Star')}}.get(yr, {})
    for r in xbook(xone(yr, F['plist']))[0]:
        if num(r[0]) is not None and r[2] and r[4]:
            a_ = clean(r[2])
            if a_ in SPLIT and clean(r[3]) != SPLIT[a_][0]:
                a_ = SPLIT[a_][1]
            ab[pk(r[4])] = a_; full[a_] = clean(r[4])
            PARTY_FULL.setdefault(a_, clean(r[4]))
    key, seats, nm_by = {}, {}, {}
    if 'names' in F:   # 2014's report 13 has 'na' replaced by '0' in seat names ('Pon0i'); take names from the seat summary
        for r in xbook(xone(yr, F['names']))[0]:
            if num(r[1]) is not None and r[2]:
                nm_by[(clean(r[0]).lower(), int(r[1]))] = clean(r[2])
    for r in xbook(xone(yr, F['turn']))[0]:   # report 13: seat number, electors, voters
        if num(r[1]) is not None and r[2] and num(r[3]) is not None:
            if nm_by and (clean(r[0]).lower(), int(r[1])) not in nm_by:
                issues.append(f'{eid}: no summary name for {r[0]} {r[1]}')
            st, (nm, _) = sname(r[0]), split_res(nm_by.get((clean(r[0]).lower(), int(r[1])), r[2]))
            canon.setdefault(clean(r[0]).lower(), st)
            key[(st.lower(), pk(nm))] = int(r[1])
            seats[(st, int(r[1]))] = dict(election_id=eid, state=st, no=int(r[1]), constituency=tc(nm), reservation=None, electors=iz(r[3]),
                                          voters_m=iz(r[4]), voters_f=iz(r[5]), voters_t=iz(r[6]), postal=iz(r[9]), voters=iz(r[10]), uncontested=0)
    def seat(st, nm, what):
        no = key.get((st.lower(), pk(split_res(nm)[0])))
        if no is None:
            issues.append(f'{eid} {what}: no seat for {st}/{nm}')
        return no
    for r in xbook(xone(yr, F['win']))[0]:   # report 4: reservation of each seat
        if num(r[0]) is not None and r[2] and clean(r[4]) in ('GEN', 'SC', 'ST'):
            no = seat(sname(r[1]), r[2], 'winners list')
            if no:
                seats[(sname(r[1]), no)]['reservation'] = clean(r[4])
    ediff = []
    for sh in xbook(xone(yr, F['summ'])):   # constituency data summary, one sheet a seat: electors by gender, polling stations
        t = {}
        st = nm = None
        sec = None
        for r in sh:
            v = [x for x in r if x not in (None, '')]
            if not v:
                continue
            lab = clean(v[0]) if isinstance(v[0], str) else ''
            if lab.startswith('State/UT'):
                st = sname(clean(v[1]).rsplit('-', 1)[0]); nm = clean(v[3]).rsplit('-', 1)[0].strip()
            elif lab.upper() in ('ELECTORS', 'VOTERS', 'VOTES', 'POLLING STATION'):
                sec = lab.upper()
            elif sec == 'ELECTORS' and lab == 'Total':
                n = [x for x in v[1:] if isinstance(x, (int, float))]
                if len(n) == 4:
                    t.update(electors_m=int(n[0]), electors_f=int(n[1]), electors_t=int(n[2]), _el=int(n[3]))
            elif sec == 'POLLING STATION' and lab == 'Number':
                t['polling_stations'] = iz(v[1])
        no = seat(st, nm, 'summary') if st else None
        if no:
            s = seats[(st, no)]
            if t.get('_el') is not None and t['_el'] != s['electors']:   # the seat summaries add up to ECI's Highlights total; use them
                ediff.append(t['_el'] - s['electors'])
                s['electors'] = t['_el']
            s.update({k: v for k, v in t.items() if k != '_el'})
    if ediff:
        issues.append(f'{eid}: electors differ between report 13 and the seat summaries in {len(ediff)} seats ({sum(ediff):+,}); used the seat summaries, which add up to the Highlights total')
    C.extend(seats.values())
    n0 = len(K)
    for r in xbook(xone(yr, F['res']))[0]:   # report 33: every candidate's votes
        if not r[2] or iz(r[10]) is None or clean(r[0]) == 'State Name':
            continue
        st = sname(r[0])
        no = seat(st, r[1], 'results')
        if not no:
            continue
        nota = clean(r[6]) == 'NOTA' or re.match(r'none of the above', clean(r[2]), re.I)
        K.append(dict(election_id=eid, state=st, no=no, constituency=seats[(st, no)]['constituency'], candidate='NOTA' if nota else clean(r[2]),
                      gender=None if nota else G(clean(r[3])), age=None if nota else iz(r[4]), category=None if nota else CATG(r[5]),
                      party='NOTA' if nota else clean(r[6]), symbol=None if nota else clean(r[7]), votes_general=iz(r[8]), votes_postal=iz(r[9]), votes=iz(r[10])))
        k_ = K[-1]
        if k_['party'] in SPLIT and k_['symbol'] != SPLIT[k_['party']][0]:
            k_['party'] = SPLIT[k_['party']][1]
    pdfrows = ARCH / f'ls{yr}_pdf_rows.csv'   # seats the spreadsheet leaves out, read from the report's PDF by 33_ls2014_pdf.py
    if pdfrows.exists():
        have = {(k['state'], k['no']) for k in K[n0:]}
        for r in pd.read_csv(pdfrows, dtype=str, keep_default_na=False).to_dict('records'):
            st = sname(r['state']); no = int(r['no'])
            if (st, no) in have:
                continue
            if seats.get((st, no)) is None or pk(seats[(st, no)]['constituency']) != pk(r['constituency']):
                issues.append(f'{eid} pdf: seat {st} {no} {r["constituency"]} does not match'); continue
            nota = r['party'] == 'NOTA'
            K.append(dict(election_id=eid, state=st, no=no, constituency=seats[(st, no)]['constituency'], candidate='NOTA' if nota else clean(r['candidate']),
                          gender=None if nota else G(r['sex']), age=None if nota else iz(r['age']), category=None if nota else CATG(r['category']),
                          party=r['party'], symbol=None if nota else clean(r['symbol']), votes_general=int(r['general']), votes_postal=int(r['postal']), votes=int(r['total'])))
    miss = set(seats) - {(k['state'], k['no']) for k in K[n0:]}
    if miss:
        issues.append(f'{eid}: no candidates for {len(miss)} seats, e.g. {sorted(miss)[:3]}')
    LSARCH[eid] = (yr, F, ab)
    print(eid, len(seats), 'seats', len(K) - n0, 'rows')

# ---------- State assemblies ----------
ST = {2: ('Andhra Pradesh', 2024), 3: ('Arunachal Pradesh', 2024), 4: ('Odisha', 2024), 5: ('Sikkim', 2024), 6: ('Haryana', 2024),
      7: ('Jammu and Kashmir', 2024), 8: ('Maharashtra', 2024), 9: ('Jharkhand', 2024), 10: ('NCT of Delhi', 2025), 16: ('Bihar', 2025),
      23: ('Assam', 2026), 24: ('Kerala', 2026), 25: ('Puducherry', 2026), 26: ('Tamil Nadu', 2026), 28: ('West Bengal', 2026),
      # 2023: ECI's full reports replace the hand-saved Detailed Results sheets; Rajasthan uses 34 (including AC-03), not 36
      32: ('Mizoram', 2023), 33: ('Madhya Pradesh', 2023), 34: ('Rajasthan', 2023), 35: ('Telangana', 2023)}
for cat, (st, yr) in ST.items():
    eid = f"AE{yr}-{st.replace(' ', '')}"
    add_el(eid, 'State Assembly', f'{st} {yr}', st, yr, cat)
    ps = {}
    for r in rows(find(cat, r'^11 -')):
        if len(r) > 17 and isinstance(r[0], (int, float)) and num(r[17]):
            ps[int(r[0])] = r[17]
    names = {}
    for r in rows(find(cat, r'^12 -')):
        if isinstance(r[0], (int, float)) and r[1]:
            nm, res = split_res(r[1])
            names[int(r[0])] = tc(nm)
            C.append(dict(election_id=eid, state=st, no=int(r[0]), constituency=tc(nm), reservation=res, electors_m=r[2], electors_f=r[3],
                          electors_t=r[4], electors=r[5], voters_m=r[8], voters_f=r[9], voters_t=r[10], postal=r[11], voters=r[13],
                          polling_stations=ps.get(int(r[0])), uncontested=0))
    if cat == 5:
        C[-1]['reservation'] = 'SANGHA'   # AC-32, per ECI footnote in report 5
    for r in rows(find(cat, r'^10-')):
        if isinstance(r[1], (int, float)) and r[3] and iz(r[11]) is not None:
            no = int(r[1])
            if no not in names:
                issues.append(f'{eid}: AC {no} {r[2]} missing from voters report')
                names[no] = split_res(r[2])[0]
            K.append(dict(election_id=eid, state=st, no=no, constituency=names[no], candidate=re.sub(r'^\d+\s+', '', clean(r[3])), gender=G(r[4]),
                          age=iz(r[5]), category=CATG(r[6]), party=clean(r[7]), symbol=clean(r[8]), votes_general=iz(r[9]),
                          votes_postal=iz(r[10]), votes=iz(r[11])))

# Arunachal 2024: 10 uncontested seats, from its reports 8, 16 and 16(a)
eid = 'AE2024-ArunachalPradesh'
el16, g16 = {}, {}
for r in rows(find(3, r'^16-AC')):
    mm = re.match(r'(.*?)\s*-\s*(\d+)$', clean(r[1]) or '')
    if mm:
        el16[int(mm[2])] = (mm[1], r[14], r[15], r[16], r[17], r[18])
for r in rows(find(3, r'^16\(a')):
    mm = re.match(r'(.*?)\s*-\s*(\d+)$', clean(r[1]) or '')
    if mm:
        g16[int(mm[2])] = 'Male' if r[6] else 'Female' if r[7] else 'Third gender'
win8, cur = [], None
for ws in openpyxl.load_workbook(path(find(3, r'^8-')), data_only=True).worksheets:
    for r in ws.iter_rows(values_only=True):
        t = [clean(x) for x in r if x is not None]
        if t and re.search(r'Constituency Name', ' '.join(t), re.I):
            cur = ' | '.join(t)
        if cur and t and t[0].lower() == 'winner':
            win8.append((cur, t))
for no in (3, 7, 13, 15, 17, 20, 23, 43, 45, 46):
    nm, a, b, c_, tot, p_ = el16[no]
    n2, _ = split_res(nm)
    w = next((x for x in win8 if pk(n2) in pk(x[0])), None)
    res = 'ST'
    if w and re.search(r'GEN', w[0]):
        res = 'GEN'
    C.append(dict(election_id=eid, state='Arunachal Pradesh', no=no, constituency=tc(n2), reservation=res, electors_m=a, electors_f=b,
                  electors_t=c_, electors=tot, polling_stations=p_, uncontested=1))
    if w:
        print('uncontested', no, w)
        K.append(dict(election_id=eid, state='Arunachal Pradesh', no=no, constituency=tc(n2), candidate=w[1][2], gender=g16.get(no),
                      party=P.get(pk(w[1][1]), w[1][1])))
    else:
        issues.append(f'Arunachal uncontested AC {no} {nm}: no winner found')

# ---------- State assemblies saved by hand: ECI report 10 (Detailed Results) only, in raw/assembly ----------
# These files have no voters/electors reports, so turnout comes from each seat's own "TURN OUT" row (valid votes + NOTA,
# over electors), and there is no Highlights sheet to reconcile against: the checks below are the file's own totals.
SIZE = {'Chhattisgarh': 90, 'Goa': 40, 'Gujarat': 182, 'Himachal Pradesh': 68, 'Karnataka': 224, 'Madhya Pradesh': 230,
        'Manipur': 60, 'Meghalaya': 60, 'Mizoram': 40, 'Nagaland': 60, 'Punjab': 117, 'Rajasthan': 200, 'Telangana': 119,
        'Tripura': 60, 'Uttar Pradesh': 403, 'Uttarakhand': 70}
HAND = []
for f in sorted((R / 'raw' / 'assembly').glob('*_Detailed_Results.xlsx')):
    mm = re.match(r'(.+?)_(\d{4})_', f.name)
    st, yr = mm[1].replace('_', ' '), int(mm[2])
    eid = f"AE{yr}-{st.replace(' ', '')}"
    if any(e['election_id'] == eid for e in E):   # ECI's full reports for this election were downloaded and used above
        continue
    add_el(eid, 'State Assembly', f'{st} {yr}', st, yr, -1)
    rr = [list(r) for r in openpyxl.load_workbook(f, data_only=True).worksheets[0].iter_rows(values_only=True)]
    seat, tot, grand = {}, {}, None
    for r in rr:
        if isinstance(r[1], int) and r[3]:
            if clean(r[0]) != st:
                issues.append(f'{eid}: row for {r[0]}')
            no = r[1]
            if no not in seat:
                nm, res = split_res(r[2])
                seat[no] = dict(election_id=eid, state=st, no=no, constituency=tc(nm), reservation=res, electors=iz(r[13]), uncontested=0)
            if str(r[7]).upper() == 'NOTA':
                K.append(dict(election_id=eid, state=st, no=no, constituency=seat[no]['constituency'], candidate='NOTA', party='NOTA',
                              votes_general=iz(r[9]), votes_postal=iz(r[10]), votes=iz(r[11])))
            else:
                K.append(dict(election_id=eid, state=st, no=no, constituency=seat[no]['constituency'], candidate=re.sub(r'^\d+\s+', '', clean(r[3])),
                              gender=G(r[4]), age=iz(r[5]), category=CATG(r[6]), party=clean(r[7]), symbol=clean(r[8]),
                              votes_general=iz(r[9]), votes_postal=iz(r[10]), votes=iz(r[11])))
        elif clean(r[0]) == 'TURN OUT':
            v = [x for x in r if isinstance(x, (int, float))]
            tot[no] = int(v[2])
        elif clean(r[0]) == 'GRAND TOTAL:':
            grand = int([x for x in r if isinstance(x, (int, float))][2])
    if not any(c['reservation'] != 'GEN' for c in seat.values()):   # this file does not mark SC/ST seats: leave blank, don't guess
        for c in seat.values():
            c['reservation'] = None
        issues.append(f'{eid}: file does not mark SC/ST seats; reservation left blank')
    for no, c in seat.items():
        n = [k for k in K if k['election_id'] == eid and k['no'] == no and k['party'] != 'NOTA']
        if len(n) == 1 and not n[0]['votes']:      # one candidate, no poll: elected unopposed (Nagaland AC-31 Akuluto, 2023)
            c['uncontested'] = 1
            n[0].update(votes=None, votes_general=None, votes_postal=None)
        else:
            c['voters'] = tot.get(no)
        C.append(c)
    HAND.append((eid, st, len(seat), tot, grand))

# ---------- Bye-elections ----------
for m in man:
    if m['category_id'] not in (12, 13, 14, 17, 29, 30, 31, 37, 38):
        continue
    rr = rows(m)
    head = ' '.join(clean(x) for r in rr[:8] for x in r if x)
    yr = int(re.search(r'election,?\s*(\d{4})', head, re.I)[1])
    h = re.search(r'(Assembly|Parliamentary) Constituency of (.+?)\s*,\s*District', head)
    st = clean(h[2])
    n = re.search(r'(\d+)\s*\((\w+)\)\s*(.+)$', next(clean(x) for r in rr[:8] for x in r if x and 'No. and Name' in str(x)))
    no, res, nm = int(n[1]), n[2].upper(), tc(clean(n[3]))
    if h[1] == 'Parliamentary':
        nm += ' (PC)'
    eid = f'BE{yr}'
    if not any(e['election_id'] == eid for e in E):
        add_el(eid, 'Bye-election', f'Bye-elections {yr}', 'Multiple', yr, 0)
    sec = None
    el, vo, tv, ps, postal, nota, n0 = {}, {}, None, None, 0, None, len(K)
    for r in rr:
        a, b = clean(r[0]), clean(r[1])
        if a and re.fullmatch(r'(I|II|III|IV|V|VI|VII|VIII)\.?', a):
            sec = a.strip('.')
            continue
        if a and (re.match(r'disclaimer', a, re.I) or (sec == 'VIII' and re.match('total', a, re.I))):
            break
        if sec in ('II', 'III') and b:
            vals = [x for x in r[2:] if isinstance(x, (int, float))]
            g = {'male': 'm', 'femal': 'f', 'third': 't', 'total': 'all'}.get(re.match(r'male|femal|third|total|', b.lower())[0])
            if g and vals:
                (el if sec == 'II' else vo)[g] = vals[-1]
        v = next((x for x in reversed(r[2:]) if x is not None), None)
        if sec == 'V' and b and b.lower().startswith('postal votes counted'):
            postal += iz(v) or 0
        if sec == 'VI' and b and re.match(r'total votes polled\s*\[', b, re.I):
            tv = iz(v)
        if sec == 'VI' and b and re.match(r"total votes polled for.*nota", b, re.I):
            nota = iz(v)
        if sec == 'VII' and b and re.match(r'total number of polling station', b, re.I):
            ps = iz(v)
        if sec == 'VIII' and num(r[0]) is not None and r[1]:
            vals = [x for x in r[7:] if isinstance(x, (int, float))]
            full = clean(r[5])
            K.append(dict(election_id=eid, state=st, no=no, constituency=nm, candidate=clean(r[1]), gender=G(r[2]), age=iz(r[3]), category=CATG(r[4]),
                          party=P.get(pk(full), full), symbol=clean(r[6]), votes_general=sum(vals[:-2]), votes_postal=vals[-2], votes=vals[-1]))
    if len(K) == n0 or tv is None or 'all' not in el:
        issues.append(f'bye {m["title"]}: cands {len(K)-n0} voters {tv} electors {el}')
    if nota is not None and not any(k['party'] == 'NOTA' for k in K[n0:]):
        K.append(dict(election_id=eid, state=st, no=no, constituency=nm, candidate='NOTA', party='NOTA', votes=nota))
    C.append(dict(election_id=eid, state=st, no=no, constituency=nm, reservation=res, electors_m=el.get('m'), electors_f=el.get('f'),
                  electors_t=el.get('t'), electors=el.get('all'), voters_m=vo.get('m'), voters_f=vo.get('f'), voters_t=vo.get('t'),
                  postal=postal, voters=tv, polling_stations=ps, uncontested=0))
    real_ = [k for k in K[n0:] if k['party'] != 'NOTA']
    if len(real_) == 1 and not real_[0]['votes'] and not tv:   # elected unopposed, no poll (Sikkim, Nov 2024)
        real_[0].update(votes=None, votes_general=None, votes_postal=None)
        C[-1].update(voters=None, postal=None, uncontested=1)

# ---------- derived ----------
con, ca, el = pd.DataFrame(C), pd.DataFrame(K), pd.DataFrame(E)
# list order: Lok Sabha, then assemblies by year (A-Z within a year), then bye-elections
el = el.assign(_k=el.type.map({'Lok Sabha': 0, 'State Assembly': 1, 'Bye-election': 2})).sort_values(['_k', 'year', 'state']).drop(columns='_k').reset_index(drop=True)
ca.loc[ca.party == 'NOTA', 'candidate'] = 'NOTA'
k3 = ['election_id', 'state', 'no']
ca = ca.sort_values(k3 + ['votes'], ascending=[True] * 3 + [False]).reset_index(drop=True)
real = ca[ca.party != 'NOTA']
ca['valid_votes'] = ca.set_index(k3).index.map(real.groupby(k3).votes.sum(min_count=1))
ca['position'] = real.groupby(k3).votes.rank(method='first', ascending=False).reindex(ca.index)
ca.loc[ca.votes.isna() & (ca.party != 'NOTA'), 'position'] = 1
ca['won'] = (ca.position == 1).astype(int)
ca['vote_share'] = (100 * ca.votes / ca.valid_votes).where(ca.party != 'NOTA').round(2)
ca['deposit_lost'] = ((ca.party != 'NOTA') & (ca.won == 0) & (ca.votes * 6 <= ca.valid_votes)).astype(int)
w, s = ca[ca.position == 1].set_index(k3), ca[ca.position == 2].set_index(k3)
ix = con.set_index(k3).index
con['candidates'] = ix.map(ca[ca.party != 'NOTA'].groupby(k3).size())
for c, src, f in [('winner', w, 'candidate'), ('winner_party', w, 'party'), ('winner_gender', w, 'gender'), ('winner_votes', w, 'votes'),
                  ('winner_share', w, 'vote_share'), ('runner_up', s, 'candidate'), ('runner_up_party', s, 'party'),
                  ('runner_up_votes', s, 'votes'), ('valid_votes', w, 'valid_votes')]:
    con[c] = ix.map(src[f])
con['nota_votes'] = ix.map(ca[ca.party == 'NOTA'].groupby(k3).votes.sum())
con['margin'] = con.winner_votes - con.runner_up_votes
con['margin_pct'] = (100 * con.margin / con.valid_votes).round(2)
con['turnout_pct'] = (100 * con.voters / con.electors).round(2)
con['turnout_m_pct'] = (100 * con.voters_m / con.electors_m).round(2)
con['turnout_f_pct'] = (100 * con.voters_f / con.electors_f).round(2)
con['nota_pct'] = (100 * con.nota_votes / (con.valid_votes + con.nota_votes)).round(2)
pa = real.assign(won=ca.won, deposit_lost=ca.deposit_lost).groupby(['election_id', 'party']).agg(
    contested=('candidate', 'size'), won=('won', 'sum'), votes=('votes', 'sum'), deposits_lost=('deposit_lost', 'sum'),
    women=('gender', lambda g: int((g == 'Female').sum()))).reset_index()
pa['vote_share'] = (100 * pa.votes / pa.groupby('election_id').votes.transform('sum')).round(2)
pa['party_name'] = pa.party.map(PARTY_FULL).fillna(pa.party)

# ---------- reconcile with ECI summaries ----------
ck = []


def chk(e, what, ours, eci):
    ck.append(dict(election_id=e, check=what, ours=str(ours), eci=str(eci), match=int(str(ours) == str(eci))))


for i, st, n, tot, grand in HAND:   # hand-saved assemblies: the file's own totals
    chk(i, 'seats in file', n, SIZE[st])
    cc = con[con.election_id == i]
    aa = ca[(ca.election_id == i) & ca.votes.notna()]
    seat_sum = aa.groupby('no').votes.sum()
    bad = [int(no) for no, t in tot.items() if no in seat_sum.index and int(seat_sum[no]) != t]
    has_nota = set(aa[aa.party == 'NOTA'].no)
    chk(i, 'seats where candidates + NOTA = TURN OUT total', len(tot) - len(bad), len(tot))
    if bad and set(bad) & has_nota:
        issues.append(f'{i}: votes do not add up in seats {sorted(set(bad) & has_nota)}')
    if len(has_nota) < len(cc) - int(cc.uncontested.sum()):
        issues.append(f'{i}: no NOTA row in {len(cc) - int(cc.uncontested.sum()) - len(has_nota)} seats; NOTA left blank there, and the '
                      f'GRAND TOTAL is {grand - int(aa.votes.sum()):,} votes more than the seats add up to (turnout there is valid votes only)')
    chk(i, 'GRAND TOTAL = sum of seats', int(aa.votes.sum()) if not bad else 'n/a', grand if not bad else 'n/a')
for i, (yr, F, ab) in LSARCH.items():   # Lok Sabha 2019 and 2014: against the same reports' own totals
    cc, aa = con[con.election_id == i], ca[(ca.election_id == i) & ca.votes.notna() & (ca.party != 'NOTA')]
    H = xbook(xone(yr, F['hi']))[0]
    def hv(pat, pick):
        for q in H:
            t = ' '.join(clean(x) for x in q if isinstance(x, str))
            if re.search(pat, t, re.I):
                v = [z for z in q if isinstance(z, (int, float)) and not isinstance(z, bool)]
                if v:
                    return int(v[pick])
        return None
    chk(i, 'seats', len(cc), hv(r'^(Number|NO\.?) Of Constituenc', -1))
    chk(i, 'seats with a reservation (SC/ST/GEN) found', int(cc.reservation.notna().sum()), len(cc))
    chk(i, 'candidates', len(aa), hv(r'Total Contestants in (a )?Fray', -1))
    chk(i, 'electors', int(cc.electors.sum()), hv(r'(Number|NO) of Electors(\s*\(INC|$)', -1))
    chk(i, 'electors by gender found', int(cc.electors_f.notna().sum()), len(cc))
    dl = []
    for pat, kind in ((F['nat'], 'nat'), (F['stp'], 'st')):
        for r in xbook(xone(yr, pat))[0]:
            if kind == 'nat':   # national parties: all-India rows
                if not (isinstance(r[0], str) and num(r[1]) is not None and num(r[4]) is not None) or re.match('grand', r[0], re.I):
                    continue
                p, where, c_, w_, df_, v_ = ab.get(pk(r[0])), None, r[1], r[2], r[3], r[4]
                if p is None:
                    issues.append(f'{i}: national party {r[0]} not in the party list'); continue
            else:   # state parties: one row per state where the party is recognised
                if num(r[4]) is None or not clean(r[3]) or clean(r[3]) in ('Party Total', 'Grand Total'):
                    continue
                p, where, c_, w_, df_, v_ = clean(r[1]), STN.get(clean(r[3]).lower(), clean(r[3])).lower(), r[4], r[5], r[6], r[7]
            q = aa[(aa.party == p) & ((aa.state.str.lower() == where) if where else True)]
            lbl = f'party {p}' + (f' in {clean(r[3])}' if where else ' (all India)')
            chk(i, f'{lbl}: contested, won, votes', (len(q), int(q.won.sum()), int(q.votes.sum())), (int(c_), int(w_), int(v_)))
            dl.append((int(q.deposit_lost.sum()), int(df_)))
    chk(i, 'deposits lost, parties above (ECI 2019 counts NOTA in the 1/6 test; this site does not)', sum(x for x, _ in dl), sum(y for _, y in dl))
    for r in xbook(xone(yr, F['win']))[0]:
        if num(r[0]) is not None and r[2] and num(r[8]) is not None:
            q = cc[(cc.state.str.lower() == STN.get(clean(r[1]).lower(), clean(r[1])).lower()) & (cc.constituency.map(pk) == pk(split_res(r[2])[0]))]
            p = clean(r[6]); p = ab.get(pk(p), p)
            chk(i, f'winner+margin {r[1]} {r[2]}', (q.winner_party.iloc[0], int(q.margin.iloc[0])) if len(q) else None, (p, int(r[8])))
for e in el[(el.type != 'Bye-election') & (el.source_category >= 0)].itertuples():
    i = e.election_id
    cc = con[(con.election_id == i) & (con.uncontested == 0)]
    aa = ca[(ca.election_id == i) & ca.votes.notna() & (ca.party != 'NOTA')]
    H = rows(find(e.source_category, r'^4-High|^2\.H'))

    def h(pat, pick, need=None):
        for q in H:
            if re.match(pat, clean(q[1]) or '', re.I):
                v = [z for z in q[2:] if isinstance(z, (int, float))]
                if len(v) > (need or 0):
                    return v[pick]
        return None
    chk(i, 'contested seats', len(cc), h(r'No\.? Of Constituencies|Number Of Constituency', -1, 2))
    chk(i, 'candidates', len(aa), h('Total Contestants', -1))
    chk(i, 'women candidates', int((aa.gender == 'Female').sum()), h(r'No\. of Contestants$', 1, 3))
    chk(i, 'women elected', int(((aa.gender == 'Female') & (aa.won == 1)).sum()), h('Elected', 1, 3))
    chk(i, 'electors', int(cc.electors.sum()), h(r'No\. of Electors\s*\(Inc', 3, 3))
    chk(i, 'voters at booths (male)', int(cc.voters_m.sum()), h(r'No\. of Electors Who Voted', 0, 2))
    chk(i, 'deposits lost', int(aa.deposit_lost.sum()), h('Forfeited', 3, 3))
    chk(i, 'valid votes', int(aa.votes.sum()), h(r'Total (number of )?valid votes', -1))
    chk(i, 'NOTA votes', int(cc.nota_votes.sum()), h(r'(Total )?NOTA Votes( \(EVM)?', -1))
    if e.source_category != 1:
        for r in rows(find(e.source_category, r'^5-Perf')):
            if isinstance(r[0], (int, float)) and r[1] and r[1] != 'NOTA':
                q = aa[aa.party == clean(r[1])]
                chk(i, f'party {r[1]} contested', len(q), r[2])
                chk(i, f'party {r[1]} won', int(q.won.sum()), r[3])
                chk(i, f'party {r[1]} votes', int(q.votes.sum()), r[5])
    for r in rows(find(e.source_category, r'^2-List|^4\.List')):
        if isinstance(r[0], (int, float)) and isinstance(r[2], (int, float)):
            ls = e.source_category == 1
            q = cc[(cc.no == r[2]) & ((cc.state == clean(r[1])) | (not ls))]
            chk(i, f'winner+margin {r[1]} {r[2]}', (q.winner_party.iloc[0], int(q.margin.iloc[0])), (clean(r[9 if ls else 6]), int(r[18 if ls else 15])))
for r in con[con.election_id.str.startswith('BE') & (con.uncontested == 0)].itertuples():   # bye: voters = valid + NOTA + rejected, so must be >=
    chk(r.election_id, f'{r.constituency}: valid+NOTA within voters', bool(r.valid_votes + (r.nota_votes or 0) <= r.voters and r.voters - r.valid_votes - (r.nota_votes or 0) < 0.03 * r.voters), True)
ck = pd.DataFrame(ck)

D = R / 'data'
T = dict(elections=el, constituencies=con, candidates=ca, party_summary=pa, checks=ck)
db = sqlite3.connect(D / 'eci_elections.sqlite')
for n, df in T.items():
    df.to_sql(n, db, index=False, if_exists='replace')
    df.to_csv(D / f'{n}.csv', index=False, encoding='utf-8-sig')
db.commit()
db.close()
with pd.ExcelWriter(D / 'ECI_elections_2024_2026.xlsx') as xw:
    for n, df in T.items():
        df.to_excel(xw, sheet_name=n, index=False)
        xw.sheets[n].freeze_panes = 'A2'
        xw.sheets[n].auto_filter.ref = xw.sheets[n].dimensions
print({n: len(d) for n, d in T.items()})
print('issues', issues)
print('checks', len(ck), 'matched', int(ck['match'].sum()))
pd.set_option('display.width', 200, 'display.max_rows', 300)
print(ck[ck['match'] == 0].to_string())
print(con.groupby('election_id').agg(n=('no', 'size'), sc=('reservation', lambda x: (x == 'SC').sum()), st=('reservation', lambda x: (x == 'ST').sum()),
                                     other=('reservation', lambda x: sorted(set(x) - {'SC', 'ST', 'GEN'})), win=('winner', 'count'), to=('turnout_pct', 'mean'), tmax=('turnout_pct', 'max')))

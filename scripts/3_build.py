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

# ---------- State assemblies ----------
ST = {2: ('Andhra Pradesh', 2024), 3: ('Arunachal Pradesh', 2024), 4: ('Odisha', 2024), 5: ('Sikkim', 2024), 6: ('Haryana', 2024),
      7: ('Jammu and Kashmir', 2024), 8: ('Maharashtra', 2024), 9: ('Jharkhand', 2024), 10: ('NCT of Delhi', 2025), 16: ('Bihar', 2025),
      23: ('Assam', 2026), 24: ('Kerala', 2026), 25: ('Puducherry', 2026), 26: ('Tamil Nadu', 2026), 28: ('West Bengal', 2026)}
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
    if m['category_id'] not in (12, 13, 14, 17, 37, 38):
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
for r in con[con.election_id.str.startswith('BE')].itertuples():   # bye: voters = valid + NOTA + rejected, so must be >=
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

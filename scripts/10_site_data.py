"""Booths and people files for the site."""
import json, re
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parent.parent
O = R / 'dashboard'
con = pd.read_csv(R / 'data/constituencies.csv')
ca = pd.read_csv(R / 'data/candidates.csv')
# ---- booths ----
d = con[con.election_id == 'AE2025-NCTofDelhi'].set_index('no')
dc = ca[(ca.election_id == 'AE2025-NCTofDelhi') & (ca.party != 'NOTA')]
rows = pd.DataFrame(json.load(open(R / 'form20/booths.json'))['rows'])
out, summ = [], []
for n in range(1, 71):
    top = dc[dc.no == n].sort_values('votes', ascending=False)
    g = rows[rows.no == n]
    ok = len(g) > 0
    if ok:
        for p in range(2):
            mine = sum(v.get(top.party.iloc[p], 0) for v in g.votes) / g.valid.sum()
            if abs(mine - top.votes_general.iloc[p] / top.votes_general.sum()) > 0.015:
                ok = False
    won = 0
    if ok:
        for r in g.itertuples():
            s = sorted(r.votes.items(), key=lambda t: -t[1])
            s2 = s[1] if len(s) > 1 else (None, 0)
            won += s[0][0] == d.winner_party[n]
            out.append(dict(id=f'{n}-{len(out)}', no=n, seat=d.constituency[n], booth=r.booth, order=sum(1 for o in out if o['no'] == n), valid=r.valid, total=r.total, lead=s[0][0], lead_votes=s[0][1],
                            second=s2[0], second_votes=s2[1], lead_share=round(100 * s[0][1] / r.valid, 1), AAAP=r.votes.get('AAAP'), BJP=r.votes.get('BJP'), INC=r.votes.get('INC'), source=r.src))
    summ.append(dict(no=n, seat=d.constituency[n], winner=d.winner_party[n], runner_up=d.runner_up_party[n], margin_pct=d.margin_pct[n], booths_read=len(g) if ok else 0,
                     coverage=round(100 * g.valid.sum() / top.votes_general.sum(), 1) if ok else None, booths_won=won if ok else None, included='yes' if ok else 'no'))
pd.DataFrame(out).to_csv(O / 'booths.csv', index=False)
s = pd.DataFrame(summ)
s['booths_won'] = s.booths_won.astype('Int64')
s.to_csv(O / 'boothseats.csv', index=False)
print('booths', len(out), 'seats', (s.included == 'yes').sum(), 'coverage', round(sum(x['valid'] for x in out) / dc.votes_general.sum(), 3))
# ---- people (LS 2024 winners and runners-up) ----
k = ca[(ca.election_id == 'LS2024') & ca.position.isin([1, 2])].copy()
k['seat'] = 'LS2024-' + k.state.str.replace(' ', '') + '-' + k.no.astype(str)
k['id'] = k.seat + '-' + k.position.astype(int).astype(str)
k['result'] = k.won.map({1: 'Won', 0: 'Runner-up'})
k = k[['id', 'seat', 'state', 'constituency', 'candidate', 'party', 'gender', 'age', 'votes', 'vote_share', 'result']]
for c in ('age', 'votes'):
    k[c] = k[c].astype('Int64')
f = R / 'affidavits/people.json'
P = {x['id']: x for x in json.load(open(f, encoding='utf8'))} if f.exists() else {}
for c in ('affidavit', 'movable', 'immovable', 'liabilities', 'assets', 'spouse_assets', 'contracts', 'cases_pending', 'cases_convicted'):
    k[c] = [P.get(i, {}).get(c) for i in k.id]
for c in ('movable', 'immovable', 'liabilities', 'assets', 'spouse_assets', 'cases_pending', 'cases_convicted'):
    k[c] = k[c].astype('Int64')
PG = json.load(open(R / 'affidavits/pages.json'))
fk = lambda r: re.sub(r'[^A-Za-z0-9]+', '', r.state) + f'_{int(r.seat.rsplit("-", 1)[1]):02d}_' + ('1' if r.result == 'Won' else '2')
LBL = {'figures read': 'Figures confirmed', 'table found, figures not confirmed': 'Read, figures not confirmed', 'summary table not found': 'Summary table not found'}
def status(r):
    if r.affidavit in LBL:
        return LBL[r.affidavit]
    if isinstance(r.affidavit, str):
        return 'Not machine-readable'
    g = PG.get(fk(r))
    if g is None:
        return 'Not downloaded'
    return 'Not machine-readable' if not g['english'] else 'Summary table not found'
k['affidavit'] = [status(r) for r in k.itertuples()]
S = json.load(open(R / 'sansad/profiles.json', encoding='utf8'))
S.pop('LS2024-Kerala-4', None)   # Wayanad: the profile on file is the later by-election winner's
REP = json.load(open(R / 'sansad/reports.json', encoding='utf8'))
UNSEARCHED = set('North Goa|Uttara Kannada|Sagar|Rajgarh|Jalgaon|Ramtek|Yavatmal- Washim|Mumbai North East|Bhilwara|Cuddalore|Bulandshahr|Aligarh|Hathras|Hardoi|Amethi|Etawah|Kaushambi|Phulpur|Baharaich|Bansgaon|Maldaha Dakshin|Barrackpur|Basirhat|Uluberia|Bishnupur|North-West Delhi|West Delhi|South Delhi|Jammu|Ladakh|Jamui|Chamarajanagar|Pollachi|Churu'.split('|'))
def cur(p):
    return bool(p and re.search(r'(onwards?|-|–)\s*$', p.strip(), re.I))
W = k.result == 'Won'
g = lambda i, f: f(S[i]) if i in S else None
k['profession'] = [g(s, lambda x: x['profession'].title() or None) if w else None for s, w in zip(k.seat, W)]
k['posts_now'] = [g(s, lambda x: sum(cur(p[0]) for p in x['positions'])) if w else None for s, w in zip(k.seat, W)]
k['posts_now'] = k.posts_now.astype('Int64')
k['posts_list'] = [g(s, lambda x: '; '.join(p[1] for p in x['positions'] if cur(p[0]))[:600] or None) if w else None for s, w in zip(k.seat, W)]
k['activities'] = [g(s, lambda x: (x['social'] or '')[:400] or None) if w else None for s, w in zip(k.seat, W)]
k['profile_url'] = [g(s, lambda x: x['url']) if w else None for s, w in zip(k.seat, W)]
k['status'] = [g(s, lambda x: x['status']) if w else None for s, w in zip(k.seat, W)]
for c in ('posts_now', 'posts_list'):
    k.loc[k.status.notna() & (k.status != 'Sitting'), c] = pd.NA
SC = k.state + '|' + k.constituency
assert set(REP) <= set(SC), set(REP) - set(SC)
k['reports'] = [REP[c]['text'] if w and c in REP else None for c, w in zip(SC, W)]
k['report_url'] = [REP[c]['url'] if w and c in REP else None for c, w in zip(SC, W)]
BIZ = {i for i, x in S.items() if re.search(r'business|industrial|contract|builder|entrepre|trader|real estate|developer|manag.*director', x['profession'] or '', re.I)}
assert len(UNSEARCHED & set(k.constituency)) == len(UNSEARCHED), UNSEARCHED - set(k.constituency)
def st(s, c, w, r):
    if not w: return None
    if r: return 'Report confirmed'
    return 'Searched, nothing confirmed' if (s in BIZ and c not in UNSEARCHED) or c == 'Eluru' else 'Not searched'
k['web_search'] = [st(s, c, w, r) for s, c, w, r in zip(k.seat, k.constituency, W, k.reports)]
print(k.web_search.value_counts().to_dict(), len(BIZ))
k.to_csv(O / 'people.csv', index=False)
print('people', len(k))
